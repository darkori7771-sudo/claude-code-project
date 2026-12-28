import { HttpsProxyAgent } from "https-proxy-agent";
import WebSocket from "ws";
import { UserError } from "../agent.ts";
import type { Lang } from "./text.ts";
import { type Heard, type SpeechProvider, type SttEvents, type SttStream, type TtsEvents, type TtsStream, listenBySegments } from "./types.ts";
import { RATE } from "./vad.ts";

/** Tajik is listed for all of these: https://elevenlabs.io/docs/overview/models (checked 2026-12-27). */
export const TTS_MODEL = "eleven_v4_turbo";
export const STT_LIVE = "scribe_v3_live";
export const STT_BATCH = "scribe_v3";
/** "George": the clearest Tajik of the male voices measured (README). Used when the owner has not chosen one. */
const PREFERRED_VOICE = "JBFqnCBsd6RMkjVDRZzb";
/**
 * Hints for the recogniser. On 44 short clips of human Tajik speech they raised correct words from 73% to 78% and cut
 * transcripts in Persian or Latin script from 11 to 1; ten of ten spoken commands became exact (README).
 */
const KEYTERMS = ["Ҷарвис", "кушо", "Ютубро кушо", "Инстаграмро кушо", "Телеграмро кушо", "Гуглро кушо", "Ютуб", "Инстаграм", "Телеграм", "Ватсап", "ёбед", "нишон деҳ", "ёдовар шав", "бас кун", "тасдиқ мекунам",
  "хабарҳо", "обу ҳаво", "пагоҳ", "имрӯз", "соат чанд", "нақша", "фирист", "навис", "гӯй", "хомӯш кун", "баланд кун", "паст кун",
  // Everyday spoken forms. Measured to do no harm to literary speech.
  "ягон суруд мон", "Ютуба кушо", "чӣ кадӣ", "кадам", "мекнам", "мегум", "мехум", "метонем", "мара", "тура", "чихел", "ҳамту", "ҳамин хел", "кати", "барои ман", "дига", "канӣ", "рафсодам", "карсодам", "шудагӣ", "омадагӣ", "рафтагӣ",
  "ҳеҷ чӣ", "нағз", "майлаш", "чӣ гап", "равон кун", "занг зан", "намефаҳмам", "ҳозир", "патент", "Госуслуги", "муҳоҷир"];
const TTS_RATE = 24000;

export interface Voice { id: string; name: string; gender: string; description: string; preview: string | null }

export function wav(pcm: Buffer, rate = RATE): Buffer {
  const h = Buffer.alloc(44);
  h.write("RIFF", 0); h.writeUInt32LE(36 + pcm.length, 4); h.write("WAVEfmt ", 8);
  h.writeUInt32LE(16, 16); h.writeUInt16LE(1, 20); h.writeUInt16LE(1, 22); h.writeUInt32LE(rate, 24);
  h.writeUInt32LE(rate * 2, 28); h.writeUInt16LE(2, 32); h.writeUInt16LE(16, 34); h.write("data", 36); h.writeUInt32LE(pcm.length, 40);
  return Buffer.concat([h, pcm]);
}

/**
 * Some proxies and corporate networks drop WebSocket upgrades. After the first refused upgrade this process
 * uses plain HTTPS: speech is still streamed sentence by sentence, and recognition works per utterance.
 */
let webSocketsBlocked = false;
export const transport = (): "websocket" | "https" => (webSocketsBlocked ? "https" : "websocket");

/** Tells "this network has no WebSockets" apart from "ElevenLabs refused us". */
function onRefused(ws: WebSocket, blocked: () => void, failed: (e: Error) => void): void {
  let opened = false;
  ws.once("open", () => { opened = true; });
  ws.once("unexpected-response", (_req, res) => {
    res.resume();
    if (res.statusCode === 401 || res.statusCode === 403) failed(new UserError("bad_eleven_key", `ElevenLabs refused the connection (HTTP ${res.statusCode})`));
    else { webSocketsBlocked = true; blocked(); }
    ws.terminate();
  });
  ws.on("error", (e) => { if (opened) failed(new UserError("eleven_offline", `ElevenLabs connection: ${e.message}`)); else blocked(); });
}

/** The default voice per account. */
const chosen = new Map<string, string>();

export class ElevenLabs implements SpeechProvider {
  readonly id = "elevenlabs";
  readonly supportsTags = true;

  constructor(private key: string, private base: string, private opts: { voiceId: string; stability: number; webSocket: boolean; terms?: string[] }) {}

  private async http(path: string, init: RequestInit = {}, ms = 60_000): Promise<Response> {
    let res!: Response;
    try {
      // Small plans allow two parallel requests; a short wait is better than a lost sentence.
      for (let i = 0; i < 4; i++) {
        res = await fetch(this.base + path, { ...init, headers: { "xi-api-key": this.key, ...init.headers }, signal: init.signal ? AbortSignal.any([init.signal, AbortSignal.timeout(ms)]) : AbortSignal.timeout(ms) });
        if (res.status !== 429 || i === 3) break;
        await res.body?.cancel();
        await new Promise((r) => setTimeout(r, 400 * (i + 1)));
      }
    } catch (e) {
      if (init.signal?.aborted) throw e;
      throw new UserError("eleven_offline", `Cannot reach ElevenLabs: ${(e as Error).message}`);
    }
    if (!res.ok) {
      const body = (await res.text()).slice(0, 400);
      if (/missing_permissions/.test(body)) throw new UserError("eleven_permission", `ElevenLabs: ${/missing the permission (\w+)/.exec(body)?.[1] ?? "permission missing"}`);
      if (/quota|credits/i.test(body)) throw new UserError("eleven_quota", `ElevenLabs: ${body}`);
      throw new UserError(res.status === 401 ? "bad_eleven_key" : "eleven_error", `ElevenLabs HTTP ${res.status}: ${body}`);
    }
    return res;
  }

  warm(): void { void fetch(this.base, { method: "HEAD", signal: AbortSignal.timeout(5000) }).then((r) => r.body?.cancel(), () => {}); }

  private ws(path: string, params: URLSearchParams): WebSocket {
    const proxy = process.env.HTTPS_PROXY ?? process.env.https_proxy;
    const url = `${this.base.replace(/^http/, "ws")}${path}?${params}`;
    return new WebSocket(url, { headers: { "xi-api-key": this.key }, handshakeTimeout: 10_000, ...(proxy && url.startsWith("wss:") ? { agent: new HttpsProxyAgent(proxy) } : {}) });
  }

  async voices(): Promise<Voice[]> {
    const body = (await (await this.http("/v2/voices?page_size=100")).json()) as { voices?: any[] };
    return (body.voices ?? []).map((v) => ({
      id: v.voice_id, name: v.name, gender: v.labels?.gender ?? "", description: v.description ?? v.labels?.description ?? "", preview: v.preview_url ?? null,
    }));
  }

  /** The configured voice, else the measured best, else the first male voice in the account. */
  async resolveVoice(): Promise<string> {
    if (this.opts.voiceId) return this.opts.voiceId;
    const known = chosen.get(this.key); // asking on every reply delayed each one by a whole request
    if (known) return known;
    const all = await this.voices();
    const pick = all.find((v) => v.id === PREFERRED_VOICE) ?? all.find((v) => v.gender === "male") ?? all[0];
    if (!pick) throw new UserError("no_voice", "The ElevenLabs account has no voices. Add one from the Voice Library");
    chosen.set(this.key, pick.id);
    return pick.id;
  }

  /** The owner's own words come first. The API takes up to 100 short terms at this price. */
  private keyterms(): string[] {
    const own = (this.opts.terms ?? []).map((k) => k.replace(/[<>{}\[\]\\]/g, "").trim()).filter((k) => k.length > 1 && k.length < 50);
    return [...new Set([...own.slice(0, 60), ...KEYTERMS])].slice(0, 100);
  }

  async transcribe(pcm: Buffer, signal?: AbortSignal): Promise<string> { return (await this.hear(pcm, signal)).text; }

  async hear(pcm: Buffer, signal?: AbortSignal): Promise<Heard> {
    const form = new FormData();
    form.set("model_id", STT_BATCH);
    // Tajik alone: listing Russian and English made short Tajik phrases worse, and Russian speech is still recognised.
    form.set("language_code", "tg");
    form.set("tag_audio_events", "false");
    // Measured on utterances only; long recordings are left alone.
    if (pcm.length < RATE * 2 * 30) for (const k of this.keyterms()) form.append("keyterms", k);
    form.set("file", new Blob([new Uint8Array(wav(pcm))], { type: "audio/wav" }), "audio.wav");
    const body = (await (await this.http("/v1/speech-to-text", { method: "POST", body: form, signal }, 300_000)).json()) as { text?: string; words?: { type: string; logprob?: number }[] };
    const sure = (body.words ?? []).flatMap((w) => (w.type === "word" && typeof w.logprob === "number" ? [w.logprob] : []));
    return { text: (body.text ?? "").trim(), ...(sure.length ? { confidence: sure.reduce((a, b) => a + b, 0) / sure.length } : {}) };
  }

  listen(on: SttEvents): SttStream {
    if (!this.opts.webSocket || webSocketsBlocked) return listenBySegments((pcm, signal) => this.hear(pcm, signal), on, () => this.warm());
    let fallback: SttStream | null = null;
    const q = new URLSearchParams({
      model_id: STT_LIVE, audio_format: "pcm_16000", language_code: "tg",
      commit_strategy: "turn_prediction", end_of_turn_threshold: "0.85", end_of_turn_silence_ms: "600", vad_silence_threshold_secs: "1.5",
    });
    const ws = this.ws("/v1/speech-to-text/realtime", q);
    let ready = false, closed = false, failed = false;
    let queue: Buffer[] = [];
    const fail = (e: Error) => { if (!closed && !failed) { failed = true; on.error(e); ws.terminate(); } };
    const send = (pcm: Buffer) => ws.send(JSON.stringify({ message_type: "input_audio_chunk", audio_base_64: pcm.toString("base64"), commit: false, sample_rate: RATE }));

    ws.on("message", (raw) => {
      const m = JSON.parse(raw.toString()) as { message_type: string; text?: string; error?: string };
      switch (m.message_type) {
        case "session_started":
          ready = true;
          if (queue.length) send(Buffer.concat(queue));
          queue = [];
          break;
        case "partial_transcript": if (m.text?.trim()) on.partial(m.text.trim()); break;
        case "committed_transcript": if (m.text?.trim()) on.final(m.text.trim()); break;
        case "auth_error": fail(new UserError("bad_eleven_key", `ElevenLabs: ${m.error}`)); break;
        default: if (m.error) fail(new UserError("eleven_error", `ElevenLabs ${m.message_type}: ${m.error}`));
      }
    });
    onRefused(ws, () => {
      if (closed || fallback) return;
      fallback = listenBySegments((pcm, signal) => this.hear(pcm, signal), on, () => this.warm());
      for (const c of queue.splice(0)) fallback.push(c);
    }, fail);
    ws.on("close", (code) => fallback || fail(new UserError("eleven_offline", `ElevenLabs closed the recognition session (${code})`)));

    let batch: Buffer[] = [], size = 0;
    return {
      push(pcm) {
        if (failed || closed) return;
        if (fallback) return fallback.push(pcm);
        batch.push(pcm);
        size += pcm.length;
        if (size < RATE * 2 * 0.1) return; // about 100 ms per message
        const chunk = Buffer.concat(batch);
        batch = []; size = 0;
        if (ready) send(chunk);
        else { queue.push(chunk); if (queue.length > 100) queue.shift(); }
      },
      close() { closed = true; fallback?.close(); ws.close(); },
    };
  }

  async speak(lang: Lang, on: TtsEvents): Promise<TtsStream> {
    const voice = await this.resolveVoice();
    if (!this.opts.webSocket || webSocketsBlocked) return this.speakHttp(voice, lang, on);
    let fallback: TtsStream | null = null;
    const said: string[] = [];
    let ended = false;
    const ws = this.ws("/v1/text-to-dialogue/stream-input", new URLSearchParams({ model_id: TTS_MODEL, output_format: `pcm_${TTS_RATE}`, language_code: lang }));
    let over = false;
    const queue: object[] = [{ voices: [voice], voice_settings: { stability: this.opts.stability } }];
    const send = (m: object) => { if (ws.readyState === WebSocket.OPEN) ws.send(JSON.stringify(m)); else if (ws.readyState === WebSocket.CONNECTING) queue.push(m); };
    // The server drops the session after 20 s without a message, e.g. while a tool runs.
    const alive = setInterval(() => send({ keep_alive: true }), 10_000);
    const finish = (e?: Error) => {
      if (over) return;
      over = true;
      clearInterval(alive);
      if (e) { on.error(e); ws.terminate(); } else on.done();
    };
    ws.on("open", () => { for (const m of queue.splice(0)) ws.send(JSON.stringify(m)); });
    ws.on("message", (raw) => {
      const m = JSON.parse(raw.toString()) as { audio?: string | null; is_final?: boolean; error?: string; message?: string };
      if (over) return;
      if (m.error) return finish(new UserError(/auth|api_key/i.test(m.error) ? "bad_eleven_key" : "eleven_error", `ElevenLabs: ${m.message ?? m.error}`));
      if (m.audio) on.audio(Buffer.from(m.audio, "base64"), TTS_RATE);
      if (m.is_final) finish();
    });
    onRefused(ws, () => {
      if (over || fallback) return;
      over = true;
      clearInterval(alive);
      fallback = this.speakHttp(voice, lang, on);
      for (const x of said) fallback.say(x);
      if (ended) fallback.end();
    }, finish);
    ws.on("close", (code) => finish(code === 1000 ? undefined : new UserError("eleven_error", `ElevenLabs closed the speech session (${code})`)));
    return {
      say(sentence) {
        if (fallback) return fallback.say(sentence);
        said.push(sentence);
        // Whole sentences only, so flushing each one costs no quality and nothing waits in the server's buffer.
        send({ inputs: [{ text: `${sentence} `, voice_id: voice }], flush: true });
      },
      end() { if (fallback) return fallback.end(); ended = true; send({ close_socket: true }); },
      cancel() { fallback?.cancel(); if (!over) { over = true; clearInterval(alive); ws.terminate(); } },
    };
  }

  private speakHttp(voice: string, lang: Lang, on: TtsEvents): TtsStream {
    const abort = new AbortController();
    let chain = Promise.resolve(), failed = false;
    const step = (fn: () => Promise<void> | void) => {
      chain = chain.then(async () => {
        if (abort.signal.aborted || failed) return;
        try { await fn(); } catch (e) { if (!abort.signal.aborted) { failed = true; on.error(e as Error); } }
      });
    };
    return {
      say: (text) => step(async () => {
        const res = await this.http(`/v1/text-to-dialogue/stream?output_format=pcm_${TTS_RATE}`, {
          method: "POST", headers: { "content-type": "application/json" }, signal: abort.signal,
          body: JSON.stringify({ model_id: TTS_MODEL, language_code: lang, settings: { stability: this.opts.stability }, inputs: [{ text, voice_id: voice }] }),
        });
        let odd: Buffer = Buffer.alloc(0); // chunks may split a 16-bit sample
        for await (const chunk of res.body!) {
          if (abort.signal.aborted) return;
          const b = Buffer.concat([odd, chunk]);
          const even = b.length & ~1;
          odd = b.subarray(even);
          if (even) on.audio(b.subarray(0, even), TTS_RATE);
        }
      }),
      end: () => step(() => on.done()),
      cancel: () => abort.abort(),
    };
  }
}
