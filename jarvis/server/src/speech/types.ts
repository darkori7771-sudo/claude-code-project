import type { Lang } from "./text.ts";
import { Vad } from "./vad.ts";

/** Add a provider by implementing this interface and registering it in speech/index.ts. */
export interface SpeechProvider {
  readonly id: "elevenlabs" | "local";
  readonly supportsTags: boolean;
  /** Transcribe a finished 16 kHz mono PCM16 recording. */
  transcribe(pcm: Buffer, signal?: AbortSignal): Promise<string>;
  /** Opens the network connection ahead of time, so the next request does not wait for it. */
  warm?(): void;
  listen(on: SttEvents): SttStream;
  speak(lang: Lang, on: TtsEvents): Promise<TtsStream>;
}
/** `confidence`: mean log probability per word, 0 is certain. */
export interface Heard { text: string; confidence?: number }
export interface SttEvents { /** The owner seems to be finishing. */ pausing?(): void; partial(text: string): void; /** `spokenAt`: when the owner fell silent. */ final(text: string, spokenAt?: number, confidence?: number): void; error(e: Error): void }
export interface SttStream { push(pcm: Buffer): void; close(): void }
export interface TtsEvents { audio(pcm: Buffer, sampleRate: number): void; done(): void; error(e: Error): void }
export interface TtsStream { say(sentence: string): void; end(): void; cancel(): void }

const SILENCE_MS = 900, EARLY_MS = 400;
/**
 * Listening for providers without streaming: cut the audio at pauses and transcribe each utterance.
 * Recognition starts at a short pause already; if the owner goes on speaking, that attempt is dropped.
 */
export function listenBySegments(transcribe: (pcm: Buffer, signal?: AbortSignal) => Promise<string | Heard>, on: SttEvents, warm?: () => void): SttStream {
  let closed = false;
  let chain = Promise.resolve();
  let early: { text: Promise<string | Heard>; abort: AbortController } | null = null;
  const drop = () => { early?.abort.abort(); early = null; };
  // 0.9 s: people pause mid-sentence in ordinary speech, and a cut phrase is recognised much worse.
  const vad = new Vad({
    start: () => { warm?.(); on.partial("…"); },
    early: (pcm) => {
      const abort = new AbortController(), text = transcribe(pcm, abort.signal);
      text.catch(() => {}); // reported below if this attempt is used
      early = { text, abort };
      on.pausing?.();
    },
    resumed: drop,
    segment: (pcm) => {
      const spokenAt = Date.now() - SILENCE_MS, text = early?.text ?? transcribe(pcm);
      text.catch(() => {});
      early = null;
      chain = chain.then(async () => {
        if (closed) return;
        try {
          const r = await text, said: Heard = typeof r === "string" ? { text: r } : r;
          if (closed) return;
          if (said.text) on.final(said.text, spokenAt, said.confidence); else on.partial("");
        } catch (e) {
          if (!closed) on.error(e as Error);
        }
      });
    },
  }, { silenceMs: SILENCE_MS, earlyMs: EARLY_MS });
  return { push: (pcm) => vad.push(pcm), close: () => { closed = true; drop(); } };
}
