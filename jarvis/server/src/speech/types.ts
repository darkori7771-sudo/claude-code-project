import type { Lang } from "./text.ts";
import { Vad } from "./vad.ts";

/** Add a provider by implementing this interface and registering it in speech/index.ts. */
export interface SpeechProvider {
  readonly id: "elevenlabs" | "local";
  readonly supportsTags: boolean;
  /** Transcribe a finished 16 kHz mono PCM16 recording. */
  transcribe(pcm: Buffer): Promise<string>;
  listen(on: SttEvents): SttStream;
  speak(lang: Lang, on: TtsEvents): Promise<TtsStream>;
}
export interface SttEvents { partial(text: string): void; final(text: string): void; error(e: Error): void }
export interface SttStream { push(pcm: Buffer): void; close(): void }
export interface TtsEvents { audio(pcm: Buffer, sampleRate: number): void; done(): void; error(e: Error): void }
export interface TtsStream { say(sentence: string): void; end(): void; cancel(): void }

/** Listening for providers without streaming: cut the audio at pauses and transcribe each utterance. */
export function listenBySegments(transcribe: (pcm: Buffer) => Promise<string>, on: SttEvents): SttStream {
  let closed = false;
  let chain = Promise.resolve();
  // 0.9 s: people pause mid-sentence in ordinary speech, and a cut phrase is recognised much worse.
  const vad = new Vad({
    start: () => on.partial("…"),
    segment: (pcm) => {
      chain = chain.then(async () => {
        if (closed) return;
        try {
          const text = await transcribe(pcm);
          if (closed) return;
          if (text) on.final(text); else on.partial("");
        } catch (e) {
          if (!closed) on.error(e as Error);
        }
      });
    },
  }, { silenceMs: 900 });
  return { push: (pcm) => vad.push(pcm), close: () => { closed = true; } };
}
