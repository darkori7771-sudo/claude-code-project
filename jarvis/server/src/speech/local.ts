import { UserError } from "../agent.ts";
import type { Lang } from "./text.ts";
import { guessLang } from "./text.ts";
import { type SpeechProvider, type SttEvents, type SttStream, type TtsEvents, type TtsStream, listenBySegments } from "./types.ts";
import { Vad } from "./vad.ts";

/** Client for the self-hosted speech service in /speech (Meta MMS or Whisper). No cloud, no key. */
export class LocalSpeech implements SpeechProvider {
  readonly id = "local";
  readonly supportsTags = false;

  constructor(private url: string) {}

  private async post(path: string, body: Buffer | string, type: string, signal?: AbortSignal): Promise<Response> {
    let res: Response;
    try {
      res = await fetch(this.url + path, {
        method: "POST", body: typeof body === "string" ? body : new Uint8Array(body), headers: { "content-type": type },
        signal: signal ? AbortSignal.any([signal, AbortSignal.timeout(120_000)]) : AbortSignal.timeout(120_000),
      });
    } catch (e) {
      if (signal?.aborted) throw e;
      throw new UserError("local_speech_offline", `The local speech service does not answer at ${this.url}`);
    }
    if (!res.ok) throw new UserError("local_speech_error", `Local speech service: HTTP ${res.status} ${(await res.text()).slice(0, 200)}`);
    return res;
  }

  async health(): Promise<{ stt: string; tts: string }> {
    const res = await fetch(`${this.url}/health`, { signal: AbortSignal.timeout(5000) });
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    return (await res.json()) as { stt: string; tts: string };
  }

  private async recognise(pcm: Buffer): Promise<string> {
    return ((await (await this.post("/stt?language=tg", pcm, "application/octet-stream")).json()) as { text: string }).text.trim();
  }

  /** Long recordings are cut at pauses: the models are trained on short utterances. */
  async transcribe(pcm: Buffer): Promise<string> {
    const segments: Buffer[] = [];
    const vad = new Vad({ segment: (s) => segments.push(s) });
    vad.push(pcm);
    vad.finish();
    const out: string[] = [];
    for (const s of segments) out.push(await this.recognise(s));
    return out.filter(Boolean).join("\n");
  }

  listen(on: SttEvents): SttStream {
    return listenBySegments((pcm) => this.recognise(pcm), on);
  }

  async speak(lang: Lang, on: TtsEvents): Promise<TtsStream> {
    const abort = new AbortController();
    let chain = Promise.resolve(), failed = false;
    const guard = (fn: () => Promise<void> | void) => {
      chain = chain.then(async () => {
        if (abort.signal.aborted || failed) return;
        try { await fn(); } catch (e) { if (!abort.signal.aborted) { failed = true; on.error(e as Error); } }
      });
    };
    return {
      say: (sentence) => guard(async () => {
        const res = await this.post("/tts", JSON.stringify({ text: sentence, language: guessLang(sentence, lang) }), "application/json", abort.signal);
        const pcm = Buffer.from(await res.arrayBuffer());
        if (pcm.length && !abort.signal.aborted) on.audio(pcm, Number(res.headers.get("x-sample-rate")));
      }),
      end: () => guard(() => on.done()),
      cancel: () => abort.abort(),
    };
  }
}
