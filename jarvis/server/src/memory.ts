import type { Db } from "./db.ts";
import { now } from "./db.ts";

export const CATEGORIES = ["profile", "preference", "person", "project", "fact"] as const;
export type Category = (typeof CATEGORIES)[number];
export interface Memory { id: number; category: Category; content: string; created_at: string; updated_at: string }

const words = (s: string): string[] => s.toLowerCase().normalize("NFC").match(/[\p{L}\p{N}]{2,}/gu) ?? [];

/** Tajik inflects by suffix, so a shared 4+ letter stem counts as a (weaker) match. */
export function relevance(query: string, text: string): number {
  const have = words(text);
  let score = 0;
  for (const q of words(query)) {
    if (have.includes(q)) score += 1;
    else if (q.length >= 4 && have.some((h) => h.length >= 4 && (h.startsWith(q) || q.startsWith(h) || (q.length >= 6 && h.startsWith(q.slice(0, -2)))))) score += 0.6;
  }
  return score;
}

export class MemoryStore {
  constructor(private db: Db) {}

  list(): Memory[] {
    return this.db.all<Memory>("SELECT id,category,content,created_at,updated_at FROM memories ORDER BY category,id");
  }
  add(category: Category, content: string): Memory {
    const text = content.trim();
    const dup = this.list().find((m) => m.content.toLowerCase() === text.toLowerCase());
    if (dup) return dup;
    const { id } = this.db.run("INSERT INTO memories(category,content,created_at,updated_at) VALUES(?,?,?,?)", category, text, now(), now());
    return this.db.get<Memory>("SELECT id,category,content,created_at,updated_at FROM memories WHERE id=?", id)!;
  }
  update(id: number, content: string): boolean {
    return this.db.run("UPDATE memories SET content=?,updated_at=? WHERE id=?", content.trim(), now(), id).changes > 0;
  }
  /** Owner-facing delete removes the text itself, not just the listing. */
  remove(id: number): boolean {
    return this.db.run("DELETE FROM memories WHERE id=?", id).changes > 0;
  }
  clear(): number {
    return this.db.run("DELETE FROM memories").changes;
  }
  search(query: string, limit = 12): Memory[] {
    return this.list().map((m) => ({ m, s: relevance(query, m.content) })).filter((x) => x.s > 0)
      .sort((a, b) => b.s - a.s).slice(0, limit).map((x) => x.m);
  }
  searchConversations(query: string, limit = 8): { conversation: string; date: string; role: string; excerpt: string }[] {
    return this.db
      .all<{ title: string; created_at: string; role: string; display: string }>(
        "SELECT c.title,m.created_at,m.role,m.display FROM messages m JOIN conversations c ON c.id=m.conversation_id WHERE m.display IS NOT NULL ORDER BY m.id DESC LIMIT 5000",
      )
      .map((r) => ({ r, text: (JSON.parse(r.display).text as string) ?? "" }))
      .map((x) => ({ ...x, s: relevance(query, x.text) }))
      .filter((x) => x.s > 0)
      .sort((a, b) => b.s - a.s)
      .slice(0, limit)
      .map(({ r, text }) => ({ conversation: r.title, date: r.created_at.slice(0, 10), role: r.role, excerpt: text.slice(0, 400) }));
  }
}
