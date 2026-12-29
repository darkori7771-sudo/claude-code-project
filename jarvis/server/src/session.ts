import crypto from "node:crypto";
import type { Agent } from "./agent.ts";
import { UserError } from "./agent.ts";
import type { Services } from "./tools.ts";
import type { Speech } from "./speech/index.ts";
import { type Lang, SentenceSplitter, TagStripper, guessLang, isEcho, isStopCommand, matchWake, parseConsent, speakable, wordCount } from "./speech/text.ts";
import type { SttStream, TtsStream } from "./speech/types.ts";
import { DONE, type Quick, matchQuick } from "./quick.ts";
import { runTool } from "./tools.ts";
import { toLocal } from "./time.ts";
import { NOISE, UNSURE } from "./prompt.ts";
import { Vad } from "./speech/vad.ts";

export type State = "idle" | "standby" | "listening" | "thinking" | "speaking";
export interface Wire { json(m: object): void; binary(b: Buffer): void }

const ACTIVE_MS = 25_000; // after the wake word: how long follow-ups need no wake word
const CONFIRM_MS = 120_000;
const GREETING = { tg: "Лаббай, гӯш мекунам.", ru: "Слушаю.", en: "I'm listening.", auto: "Лаббай, гӯш мекунам." };

const CONFIRM_Q = { tg: "Тасдиқ мекунед?", ru: "Подтверждаете?", en: "Do you confirm?", auto: "Тасдиқ мекунед?" };

/** `said`, `at`: the voice request, kept while nothing has been done about it yet. */
interface Turn { said?: string; at: number; onAudio?: () => void; id: number; abort: AbortController; tts: TtsStream | null; spoken: string; done: Promise<void>; finish(): void; speaking: boolean; onScreen: boolean }

/**
 * One connected client. Pipeline: microphone -> VAD / streaming STT -> Claude -> sentences -> TTS -> client.
 * Any new utterance from the owner cancels whatever JARVIS is doing.
 */
export class Session {
  conversationId: string | null = null;
  private turn: Turn | null = null;
  private turnSeq = 0;
  private mic = false;
  private stt: SttStream | null = null;
  private wakeVad: Vad | null = null;
  private wakeBusy = false;
  private activeUntil = 0;
  private wakeTimer: NodeJS.Timeout | null = null;
  /** The client is still playing audio of this turn. */
  private playing = false;
  /** A video started by JARVIS is playing: the room is full of other voices, so only «Джарвис …» counts. */
  private media = false;
  private mediaTimer: NodeJS.Timeout | null = null;
  private rejectedAt = 0;
  private lastSpoken = { text: "", until: 0 };
  private pending = new Map<string, { resolve(ok: boolean): void; timer: NodeJS.Timeout }>();
  private closed = false;

  constructor(private s: Services, private agent: Agent, private speech: Speech, private wire: Wire) {}

  // --- messages from the client --------------------------------------------
  async handle(m: any): Promise<void> {
    switch (m?.type) {
      case "text": return this.submit(String(m.text ?? "").slice(0, 100_000).trim(), "text", { attachments: Array.isArray(m.attachments) ? m.attachments.map(String).slice(0, 10) : [], speak: !!m.speak });
      case "open": this.interrupt(); this.conversationId = typeof m.conversationId === "string" ? m.conversationId : null; return;
      case "mic_on": this.media = false; return this.micOn(!!m.standby);
      case "mic_off": this.micOff(); return;
      case "interrupt": this.interrupt(); return;
      case "say_test": this.interrupt(); return this.announce("Салом! Ман Ҷарвис ҳастам. Ҳоло овози ман ҳамин тавр садо медиҳад.");
      case "confirm": this.settle(String(m.id), m.approve === true); return;
      case "playback":
        this.playing = !!m.active;
        if (!m.active) { this.lastSpoken.until = Date.now() + 1200; this.extendActive(); if (!this.turn) this.setIdle(); }
        return;
    }
  }

  audio(pcm: Buffer): void {
    if (!this.mic || pcm.length > 64_000 || pcm.length % 2) return;
    if (this.stt) this.stt.push(pcm);
    else this.wakeVad?.push(pcm);
  }

  close(): void {
    this.closed = true;
    if (this.mediaTimer) clearTimeout(this.mediaTimer);
    this.micOff();
    this.interrupt();
  }

  // --- microphone -----------------------------------------------------------
  private micOn(standby: boolean): void {
    this.micOff();
    try {
      this.speech.pick("stt");
    } catch (e) { this.wire.json({ type: "mic_stopped" }); return this.fail(e); }
    this.mic = true;
    if (standby) this.startStandby(); else this.startListening();
  }

  private micOff(): void {
    this.mic = false;
    this.stopStt();
    this.wakeVad = null;
    if (this.wakeTimer) clearTimeout(this.wakeTimer);
    this.wakeTimer = null;
    if (!this.turn && !this.playing) this.state("idle");
  }

  private stopStt(): void { this.stt?.close(); this.stt = null; }

  private startListening(): void {
    this.wakeVad = null;
    try {
      this.stt = this.speech.pick("stt").listen({
        partial: (t) => this.onPartial(t),
        pausing: () => this.agent.warm(),
        final: (t, spokenAt, confidence) => void this.onFinal(t, spokenAt, confidence),
        error: (e) => { this.stt = null; this.mic = false; this.wire.json({ type: "mic_stopped" }); this.fail(e); this.setIdle(); },
      });
      this.setIdle();
    } catch (e) { this.mic = false; this.wire.json({ type: "mic_stopped" }); this.fail(e); }
  }

  /**
   * Standby: only detected speech leaves this process, as short clips, to check for «Джарвис».
   * Clips without the wake word are dropped: not stored, not sent to Claude.
   */
  private startStandby(): void {
    this.stopStt();
    this.activeUntil = 0;
    this.state("standby");
    this.wakeVad = new Vad({ segment: (pcm) => void this.checkWake(pcm) }, { silenceMs: 600, maxSpeechMs: 12_000 });
  }

  /** While the video plays, its own voices would be taken for orders. Ordinary listening returns when it is over. */
  private watchVideo(): void {
    this.media = true;
    if (this.mic && this.stt) this.startStandby();
    if (this.mediaTimer) clearTimeout(this.mediaTimer);
    this.mediaTimer = setTimeout(() => {
      this.media = false;
      if (this.mic && this.wakeVad && !this.s.settings.get().wakeWord) this.startListening();
    }, Math.min(2 ** 31 - 1, Math.max(1000, this.s.computer.videoEnds - Date.now())));
  }

  private async checkWake(pcm: Buffer): Promise<void> {
    if (this.wakeBusy) return;
    this.wakeBusy = true;
    try {
      const text = this.s.dictionary.apply(await this.speech.transcribe(pcm));
      if (!this.mic || !this.wakeVad) return;
      const command = matchWake(text) ?? (this.media && isStopCommand(text) ? text : null);
      this.log(command === null ? "no wake word" : "woken", text);
      if (command === null) { if (wordCount(text) > 1) this.wire.json({ type: "need_wake" }); return; }
      this.wire.json({ type: "wake" });
      this.startListening();
      this.extendActive();
      if (command && isStopCommand(command)) { this.stopAll(); return; }
      if (command) { this.wire.json({ type: "stt_final", text: command }); await this.submit(command, "voice"); }
      else await this.sayOnly(GREETING[this.s.settings.get().replyLanguage]);
    } catch (e) {
      this.fail(e);
    } finally { this.wakeBusy = false; }
  }

  private extendActive(): void {
    if (!this.mic || !(this.media || this.s.settings.get().wakeWord)) return;
    this.activeUntil = Date.now() + ACTIVE_MS;
    if (this.wakeTimer) clearTimeout(this.wakeTimer);
    this.wakeTimer = setTimeout(() => {
      if (!this.mic || !this.stt) return;
      if (this.turn || this.playing || Date.now() < this.activeUntil) this.extendActive();
      else this.startStandby();
    }, ACTIVE_MS + 50);
  }

  // --- what the owner said ----------------------------------------------------
  private get audible(): boolean { return this.playing || !!this.turn?.speaking; }
  private echo(text: string): boolean {
    const spoken = this.turn?.spoken || this.lastSpoken.text;
    return (this.audible || Date.now() < this.lastSpoken.until) && !!spoken && isEcho(text, spoken);
  }

  private onPartial(text: string): void {
    if (this.echo(text)) return;
    this.extendActive();
    this.wire.json({ type: "stt_partial", text });
    // Barge-in on real words, not on a cough: two words, a stop command or the wake word.
    if (this.s.settings.get().bargeIn && this.audible && (wordCount(text) >= 2 || isStopCommand(text) || matchWake(text) !== null)) this.interrupt(true);
  }

  /** Why a phrase was or was not acted on. The words themselves stay out of the log. */
  private log(what: string, text: string, confidence?: number): void { console.log(`[mic] ${what}: ${wordCount(text)} words${confidence === undefined ? "" : `, confidence ${confidence.toFixed(2)}`}`); }

  /** «Бас»: silence JARVIS and the video it started. */
  private stopAll(): void {
    this.interrupt(true);
    if (!this.media) return;
    this.media = false;
    if (this.mic && this.wakeVad && !this.s.settings.get().wakeWord) this.startListening();
    void this.s.computer.stopVideos().catch((e) => this.fail(e));
  }

  private async onFinal(raw: string, spokenAt?: number, confidence = 0): Promise<void> {
    const text = this.s.dictionary.apply(raw);
    if (this.echo(text)) { this.log("echo", text, confidence); this.wire.json({ type: "stt_partial", text: "" }); return; }
    // The recogniser invents sentences from other people's talk. Such text is never a request, and a doubtful one
    // must not cancel work that is under way.
    const called = matchWake(text) !== null;
    // A short «ҳа» or «бас» scores low by nature and is always taken. Two rejections in a row would leave the owner
    // unheard, so the second phrase goes to Claude, who asks back.
    const short = isStopCommand(text) || (this.pending.size > 0 && parseConsent(text) !== null);
    const reject = !called && !short && confidence < NOISE && Date.now() - this.rejectedAt > 20_000;
    this.log(reject ? "rejected" : "taken", text, confidence);
    if (reject) { this.rejectedAt = Date.now(); this.wire.json({ type: "unclear" }); return; }
    this.rejectedAt = 0;
    if (this.audible && !this.s.settings.get().bargeIn && !isStopCommand(text)) return;
    // While JARVIS works on the screen, a song or a video may be talking. Only a clear order counts then.
    if (this.turn?.onScreen && !isStopCommand(text) && matchWake(text) === null && !(this.pending.size && parseConsent(text) !== null)) {
      this.wire.json({ type: "stt_partial", text: "" });
      return;
    }
    this.extendActive();
    this.wire.json({ type: "stt_final", text });
    if (this.pending.size) {
      const consent = parseConsent(text);
      const [id] = this.pending.keys();
      if (consent !== null) return this.settle(id!, consent);
      // Not a clear answer: treated as a refusal, then as a new request.
    }
    if (isStopCommand(text)) { this.stopAll(); return; }
    const command = matchWake(text);
    if (command === "") { this.interrupt(true); return this.sayOnly(GREETING[this.s.settings.get().replyLanguage]); }
    // A pause in the middle of a sentence splits it in two. While nothing has been answered or done, join the halves.
    const t = this.turn, first = t?.said && !t.speaking && Date.now() - t.at < 6000 ? t.said : "";
    if (first) this.wire.json({ type: "joined" });
    await this.submit(first ? `${first} ${command ?? text}` : command ?? text, "voice", { spokenAt, confidence });
  }

  // --- turns --------------------------------------------------------------------
  interrupt(keepMic = false): void {
    for (const id of [...this.pending.keys()]) this.settle(id, false);
    const t = this.turn;
    if (t) {
      t.abort.abort();
      t.tts?.cancel();
      t.speaking = false;
    }
    if (t || this.playing) {
      this.lastSpoken = { text: t?.spoken || this.lastSpoken.text, until: Date.now() + 1200 };
      this.playing = false;
      this.wire.json({ type: "stop_audio" });
    }
    if (keepMic && !t) this.setIdle();
  }

  private begin(): Turn {
    let finish!: () => void;
    const t: Turn = { id: ++this.turnSeq, abort: new AbortController(), tts: null, spoken: "", speaking: false, onScreen: false, at: Date.now(), done: new Promise((r) => { finish = r; }), finish: () => finish() };
    this.turn = t;
    return t;
  }
  private end(t: Turn): void {
    t.finish();
    if (this.turn !== t) return;
    this.lastSpoken = { text: t.spoken, until: Date.now() + 1200 };
    this.turn = null;
    this.setIdle();
  }

  private voiceFor(t: Turn): { say(sentence: string): void; finish(): Promise<void> } {
    const splitter = new SentenceSplitter();
    let opening: Promise<TtsStream | null> | null = null;
    let settled!: () => void;
    const finished = new Promise<void>((r) => { settled = r; });
    let provider: ReturnType<Speech["pick"]> | null = null;
    let heard = false;
    const speak = (raw: string): void => {
      if (t.abort.signal.aborted) return;
      opening ??= (async () => {
        try {
          provider = this.speech.pick("tts");
          const fallback = this.s.settings.get().replyLanguage;
          const lang: Lang = guessLang(raw, fallback === "auto" ? "tg" : fallback);
          const tts = await provider.speak(lang, {
            audio: (pcm, rate) => {
              if (t.abort.signal.aborted) return;
              heard = true;
              if (!t.speaking) { t.speaking = true; this.state("speaking"); t.onAudio?.(); t.onAudio = undefined; }
              const head = Buffer.alloc(8);
              head.writeUInt32LE(t.id, 0); head.writeUInt32LE(rate, 4);
              this.wire.binary(Buffer.concat([head, pcm]));
            },
            done: () => { settled(); if (!heard && t.spoken && !t.abort.signal.aborted) this.fail(new UserError("no_audio", "The speech service returned no audio")); },
            error: (e) => { settled(); if (!t.abort.signal.aborted) this.fail(e); },
          });
          if (t.abort.signal.aborted) { tts.cancel(); return null; }
          return (t.tts = tts);
        } catch (e) { settled(); this.fail(e); return null; }
      })();
      void opening.then((tts) => {
        if (!tts || t.abort.signal.aborted) return;
        const text = speakable(raw, guessLang(raw), provider!.supportsTags);
        if (!/[\p{L}\p{N}]/u.test(text)) return;
        t.spoken += ` ${text}`;
        tts.say(text);
      });
    };
    return {
      say: (delta) => splitter.push(delta).forEach(speak),
      finish: async () => {
        splitter.flush().forEach(speak);
        if (!opening) return;
        const tts = await opening;
        if (!tts || t.abort.signal.aborted) return;
        tts.end();
        await Promise.race([finished, new Promise((r) => t.abort.signal.addEventListener("abort", r, { once: true }))]);
        this.wire.json({ type: "audio_end", turn: t.id });
      },
    };
  }

  private async sayOnly(text: string): Promise<void> {
    const t = this.begin();
    const v = this.voiceFor(t);
    v.say(`${text}\n`);
    await v.finish();
    this.end(t);
  }

  /** Speak arbitrary text (voice preview, reminders) if nothing else is going on. */
  async announce(text: string): Promise<void> {
    await this.turn?.done;
    if (!this.closed && !this.playing) await this.sayOnly(text);
  }

  async submit(text: string, channel: "voice" | "text", o: { attachments?: string[]; speak?: boolean; spokenAt?: number; confidence?: number } = {}): Promise<void> {
    if (!text && !o.attachments?.length) return;
    this.interrupt();
    while (this.turn) { // the cancelled turn must finish writing its transcript first
      const { done } = this.turn;
      this.interrupt();
      await done;
    }
    if (this.closed) return;
    const t = this.begin();
    if (channel === "voice") t.said = text;
    let playing = false;
    this.state("thinking");
    // Real waiting times of this reply, so that "it is slow" can be traced to a stage.
    const asked = Date.now(), since = o.spokenAt ?? asked;
    let wrote = 0;
    const report = () => {
      const now = Date.now(), speed = { hear: asked - since, think: wrote - asked, voice: now - wrote, total: now - since };
      this.wire.json({ type: "speed", ...speed });
      console.log(`[speed] ${this.s.settings.get().model} hear=${speed.hear} think=${speed.think} voice=${speed.voice} total=${speed.total} ms`);
    };
    t.onAudio = report;
    const voice = channel === "voice" || o.speak ? this.voiceFor(t) : null;
    const quick = o.attachments?.length || !this.s.computer.enabled ? null : matchQuick(text);
    if (quick) {
      let done = true;
      try { done = await this.runQuick(quick, text, channel, t, voice, () => { wrote = Date.now(); if (!voice) report(); }); } catch (e) { this.fail(e); }
      if (done) return this.end(t);
    }
    const strip = new TagStripper();
    try {
      if (!this.conversationId) {
        this.agent.client(); // fail before storing anything if there is no key
        this.conversationId = this.agent.createConversation();
        this.wire.json({ type: "conversation", id: this.conversationId });
      }
      this.wire.json({ type: "turn_start", turn: t.id, text, channel });
      const r = await this.agent.run({
        conversationId: this.conversationId, text, channel: voice ? "voice" : "text", attachments: o.attachments, signal: t.abort.signal, confidence: o.confidence,
        emit: (e) => {
          if (e.type === "delta") {
            if (!wrote && e.text.trim()) { wrote = Date.now(); if (!voice) report(); }
            const shown = strip.push(e.text);
            if (shown) this.wire.json({ type: "delta", turn: t.id, text: shown });
            voice?.say(e.text);
          } else {
            if (e.type === "tool" && e.name === "operate_mac") t.onScreen = e.state === "start";
            if (e.type === "tool") {
              t.said = undefined;
              if (e.name === "play_youtube" && e.state === "done") playing = true;
              if (e.name === "stop_video" && e.state === "done") this.media = playing = false;
            }
            this.wire.json({ ...e, turn: t.id });
          }
        },
        confirm: (req) => {
          voice?.say(`${req.title}. ${CONFIRM_Q[this.s.settings.get().replyLanguage]}\n`);
          return this.askConfirm(req, t);
        },
      });
      const tail = strip.flush();
      if (tail) this.wire.json({ type: "delta", turn: t.id, text: tail });
      this.wire.json({ type: "turn_end", turn: t.id, interrupted: r.interrupted });
      if (!r.interrupted) await voice?.finish();
      if (playing) this.watchVideo();
    } catch (e) {
      t.tts?.cancel();
      this.wire.json({ type: "turn_end", turn: t.id, failed: true });
      if (!t.abort.signal.aborted) this.fail(e);
    } finally {
      this.end(t);
    }
  }

  /** Carries out an everyday order without Claude. False: it did not work, so Claude should take over. */
  private async runQuick(q: Quick, text: string, channel: "voice" | "text", t: Turn, voice: ReturnType<Session["voiceFor"]> | null, wrote: () => void): Promise<boolean> {
    const c = this.s.computer, set = this.s.settings.get();
    const lang = set.replyLanguage === "auto" ? guessLang(text) : set.replyLanguage;
    const other = q.do === "another" ? c.nextVideos[0] : undefined;
    if (q.do === "another" && !other) return false;
    const [tool, input]: [string, object] =
      q.do === "site" ? ["open_website", { url: q.url, summary: q.name }]
      : q.do === "app" ? ["open_app", { name: q.app }]
      : q.do === "play" ? ["play_youtube", { query: q.query, any: q.any }]
      : q.do === "another" ? ["play_youtube", { query: other!.title.slice(0, 200) || "video", video_id: other!.id }]
      : q.do === "stop" ? ["stop_video", {}]
      : q.do === "volume" ? ["set_volume", {}] : ["", {}];
    const fresh = !this.conversationId;
    if (fresh) this.conversationId = this.agent.createConversation();
    const conv = this.conversationId!;
    let reply = DONE[q.do][lang], title = "";
    try {
      if (q.do === "time") {
        const at = toLocal(new Date(), set.timezone).time;
        reply = lang === "tg" ? `Соати ${at}.` : `${reply} ${at}.`;
      } else if (q.do === "volume") {
        if (q.change === "mute") await c.volume(0); else await c.changeVolume(q.change);
      } else {
        const r = await runTool(tool, input, { conversationId: conv, signal: t.abort.signal, confirm: async () => false }, this.s);
        if (r.isError) throw new Error(r.content);
        if (q.do === "another") c.nextVideos.shift();
        if (q.do === "play") {
          const started = (JSON.parse(r.content) as { started: false | { title: string } }).started;
          if (started) title = started.title;
          else reply = { tg: "Натиҷаҳои ҷустуҷӯро кушодам, якеро интихоб кунед.", ru: "Открыл результаты поиска, выберите видео.", en: "I opened the search results, pick one." }[lang];
        } else if (other) title = other.title;
      }
    } catch (e) {
      if (t.abort.signal.aborted) return true;
      console.log(`[quick] ${q.do} failed, asking Claude: ${(e as Error).message.slice(0, 200)}`);
      if (fresh) { this.s.db.run("DELETE FROM conversations WHERE id=?", conv); this.conversationId = null; }
      return false;
    }
    if (fresh) this.wire.json({ type: "conversation", id: conv });
    const shown = title ? `${reply} «${title}»` : reply;
    this.agent.record(conv, text, shown, channel, tool);
    wrote();
    this.wire.json({ type: "turn_start", turn: t.id, text, channel });
    if (tool) { this.wire.json({ type: "tool", name: tool, state: "start", turn: t.id }); this.wire.json({ type: "tool", name: tool, state: "done", turn: t.id }); }
    this.wire.json({ type: "delta", turn: t.id, text: shown });
    this.wire.json({ type: "turn_end", turn: t.id, interrupted: false });
    voice?.say(`${reply}\n`);
    await voice?.finish();
    if (q.do === "play" || q.do === "another") this.watchVideo();
    if (q.do === "stop") this.media = false;
    return true;
  }

  // --- confirmations ---------------------------------------------------------
  private askConfirm(req: { tool: string; title: string; detail: string }, t: Turn): Promise<boolean> {
    if (this.closed || t.abort.signal.aborted) return Promise.resolve(false);
    const id = crypto.randomUUID();
    return new Promise((resolve) => {
      const timer = setTimeout(() => this.settle(id, false), CONFIRM_MS);
      this.pending.set(id, { resolve, timer });
      this.wire.json({ type: "confirm", id, ...req });
    });
  }
  private settle(id: string, ok: boolean): void {
    const p = this.pending.get(id);
    if (!p) return;
    this.pending.delete(id);
    clearTimeout(p.timer);
    this.wire.json({ type: "confirm_done", id, approved: ok });
    p.resolve(ok);
  }

  // --- output -----------------------------------------------------------------
  private setIdle(): void {
    if (this.turn || this.playing) return;
    this.state(this.stt ? "listening" : this.wakeVad ? "standby" : "idle");
  }
  private state(state: State): void { this.wire.json({ type: "state", state }); }
  private fail(e: unknown): void {
    const known = e instanceof UserError;
    if (!known) console.error("[session]", e);
    this.wire.json({ type: "error", code: known ? e.code : "internal", message: known ? e.message : "Internal error; see the server log" });
  }
}
