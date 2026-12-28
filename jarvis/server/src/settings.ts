import { z } from "zod";
import type { Db } from "./db.ts";

export const MODELS = ["claude-opus-5-6", "claude-sonnet-5-6", "claude-haiku-5-5"] as const;
const effort = z.enum(["low", "medium", "high"]);
const provider = z.enum(["auto", "elevenlabs", "local"]);

function validZone(tz: string): boolean {
  try {
    new Intl.DateTimeFormat("en", { timeZone: tz });
    return true;
  } catch {
    return false;
  }
}

export const Settings = z.object({
  ownerName: z.string().max(80).default(""),
  /** How JARVIS addresses the owner, e.g. "ҷаноб". */
  address: z.string().max(40).default("ҷаноб"),
  city: z.string().max(80).default(""),
  timezone: z.string().refine(validZone, "unknown time zone").default("Asia/Dushanbe"),
  /** Follow the zone of the device the owner opens the app on. Turned off by choosing a zone by hand. */
  autoTimezone: z.boolean().default(true),
  uiLanguage: z.enum(["tg", "ru", "en"]).default("tg"),
  replyLanguage: z.enum(["tg", "ru", "en", "auto"]).default("tg"),
  model: z.enum(MODELS).default("claude-opus-5-6"),
  voiceEffort: effort.default("low"),
  textEffort: effort.default("medium"),
  sttProvider: provider.default("auto"),
  ttsProvider: provider.default("auto"),
  voiceId: z.string().max(64).regex(/^[A-Za-z0-9]*$/).default(""),
  voiceStability: z.number().min(0).max(1).default(0.45),
  humor: z.enum(["none", "light", "witty"]).default("light"),
  wakeWord: z.boolean().default(false),
  bargeIn: z.boolean().default(true),
  /** Lets Claude see the screen and use mouse and keyboard. Off until the owner turns it on. */
  screenControl: z.boolean().default(false),
  autoMemory: z.boolean().default(true),
});
export type Settings = z.infer<typeof Settings>;

export class SettingsStore {
  constructor(private db: Db) {}
  get(): Settings {
    const raw = this.db.meta("settings");
    const stored = (raw ? JSON.parse(raw) : {}) as Record<string, unknown>;
    const parsed = Settings.safeParse(stored);
    if (parsed.success) return parsed.data;
    for (const issue of parsed.error.issues) delete stored[String(issue.path[0])]; // keep everything that is still valid
    return Settings.parse(stored);
  }
  update(patch: unknown): Settings {
    const next = Settings.parse({ ...this.get(), ...z.record(z.string(), z.unknown()).parse(patch) });
    this.db.setMeta("settings", JSON.stringify(next));
    return next;
  }
}
