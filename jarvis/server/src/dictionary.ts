import type { Db } from "./db.ts";
import { now } from "./db.ts";
import { glue } from "./speech/text.ts";

export interface Correction { id: number; heard: string; meant: string }

/**
 * What the owner says and how the recogniser mangles it, learned from the owner's own corrections.
 * Each entry works three ways: an exact repeat is replaced at once, the words are hinted to the
 * recogniser, and Claude sees the pairs as examples of the owner's speech.
 */
export class Dictionary {
  constructor(private db: Db) {}

  list(): Correction[] {
    return this.db.all<Correction>("SELECT id,heard,meant FROM corrections ORDER BY id DESC LIMIT 500");
  }
  /** `heard` may be empty: then the entry is just a word or name to listen for. */
  add(heard: string, meant: string): Correction {
    const h = heard.trim(), m = meant.trim();
    if (h) this.db.run("DELETE FROM corrections WHERE heard_key=?", glue(h));
    const { id } = this.db.run("INSERT INTO corrections(heard,heard_key,meant,created_at) VALUES(?,?,?,?)", h, h ? glue(h) : "", m, now());
    return { id, heard: h, meant: m };
  }
  remove(id: number): void { this.db.run("DELETE FROM corrections WHERE id=?", id); }

  apply(text: string): string {
    const key = glue(text);
    if (!key) return text;
    return this.db.get<{ meant: string }>("SELECT meant FROM corrections WHERE heard_key=?", key)?.meant ?? text;
  }

  /** Newest first. Whole short phrases plus their longer words. */
  terms(): string[] {
    const out = new Set<string>();
    for (const c of this.list()) {
      const words = c.meant.replace(/[.,!?…:;"«»]/g, " ").split(/\s+/).filter(Boolean);
      if (words.length <= 4) out.add(words.join(" "));
      for (const w of words) if (w.length >= 5) out.add(w);
    }
    return [...out];
  }
}
