import { UserError } from "../agent.ts";
import type { Services } from "../tools.ts";
import { ElevenLabs } from "./elevenlabs.ts";
import { LocalSpeech } from "./local.ts";
import type { SpeechProvider } from "./types.ts";

/** Chooses a provider per direction. "auto" prefers ElevenLabs and falls back to the local service. */
export class Speech {
  constructor(private s: Services) {}

  eleven(): ElevenLabs | null {
    const key = this.s.vault.get("elevenlabs"), st = this.s.settings.get();
    return key ? new ElevenLabs(key, this.s.config.elevenBase, { voiceId: st.voiceId, stability: st.voiceStability, webSocket: this.s.config.elevenWebSocket, terms: this.s.dictionary.terms() }) : null;
  }
  local(): LocalSpeech | null {
    return this.s.config.speechUrl ? new LocalSpeech(this.s.config.speechUrl) : null;
  }
  pick(direction: "stt" | "tts"): SpeechProvider {
    const st = this.s.settings.get();
    const want = direction === "stt" ? st.sttProvider : st.ttsProvider;
    const p = want === "elevenlabs" ? this.eleven() : want === "local" ? this.local() : (this.eleven() ?? this.local());
    if (!p) throw new UserError(want === "local" ? "no_local_speech" : "no_eleven_key", "No speech provider is configured");
    return p;
  }
  transcribe = (pcm: Buffer): Promise<string> => this.pick("stt").transcribe(pcm);
}
