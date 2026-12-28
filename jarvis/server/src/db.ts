import fs from "node:fs";
import path from "node:path";
import { DatabaseSync, type SQLInputValue } from "node:sqlite";

const MIGRATIONS: string[] = [
  `
  CREATE TABLE meta (key TEXT PRIMARY KEY, value TEXT NOT NULL);
  CREATE TABLE secrets (name TEXT PRIMARY KEY, ciphertext TEXT NOT NULL, updated_at TEXT NOT NULL);
  CREATE TABLE sessions (token_hash TEXT PRIMARY KEY, created_at TEXT NOT NULL, expires_at TEXT NOT NULL, user_agent TEXT);

  CREATE TABLE conversations (
    id TEXT PRIMARY KEY, title TEXT NOT NULL DEFAULT '', system TEXT NOT NULL, tools TEXT NOT NULL,
    container_id TEXT, compaction INTEGER NOT NULL DEFAULT 0, last_input_tokens INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL, updated_at TEXT NOT NULL
  );
  -- content: API blocks, replayed verbatim. display: what the UI shows (NULL = hidden plumbing).
  CREATE TABLE messages (
    id INTEGER PRIMARY KEY AUTOINCREMENT, conversation_id TEXT NOT NULL REFERENCES conversations(id) ON DELETE CASCADE,
    role TEXT NOT NULL, content TEXT NOT NULL, display TEXT, created_at TEXT NOT NULL
  );
  CREATE INDEX messages_conv ON messages(conversation_id, id);

  CREATE TABLE memories (
    id INTEGER PRIMARY KEY AUTOINCREMENT, category TEXT NOT NULL, content TEXT NOT NULL,
    created_at TEXT NOT NULL, updated_at TEXT NOT NULL
  );
  CREATE TABLE reminders (
    id INTEGER PRIMARY KEY AUTOINCREMENT, text TEXT NOT NULL, due_at TEXT NOT NULL, repeat TEXT NOT NULL DEFAULT 'none',
    status TEXT NOT NULL DEFAULT 'pending', last_fired_at TEXT, delivery TEXT, created_at TEXT NOT NULL
  );
  CREATE INDEX reminders_due ON reminders(status, due_at);
  CREATE TABLE tasks (
    id INTEGER PRIMARY KEY AUTOINCREMENT, title TEXT NOT NULL, notes TEXT NOT NULL DEFAULT '', day TEXT, time TEXT,
    priority TEXT NOT NULL DEFAULT 'normal', status TEXT NOT NULL DEFAULT 'open', created_at TEXT NOT NULL, updated_at TEXT NOT NULL
  );
  CREATE TABLE documents (
    id INTEGER PRIMARY KEY AUTOINCREMENT, title TEXT NOT NULL, kind TEXT NOT NULL, content TEXT NOT NULL,
    created_at TEXT NOT NULL, updated_at TEXT NOT NULL
  );
  CREATE TABLE attachments (
    id TEXT PRIMARY KEY, name TEXT NOT NULL, mime TEXT NOT NULL, size INTEGER NOT NULL, kind TEXT NOT NULL,
    parts TEXT NOT NULL, created_at TEXT NOT NULL
  );
  CREATE TABLE automations (
    id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL UNIQUE, description TEXT NOT NULL, url TEXT NOT NULL,
    auth_header TEXT, needs_confirm INTEGER NOT NULL DEFAULT 1, enabled INTEGER NOT NULL DEFAULT 1, created_at TEXT NOT NULL
  );
  CREATE TABLE push_subscriptions (endpoint TEXT PRIMARY KEY, subscription TEXT NOT NULL, created_at TEXT NOT NULL);
  -- Audit trail of every tool the assistant ran.
  CREATE TABLE actions (
    id INTEGER PRIMARY KEY AUTOINCREMENT, conversation_id TEXT, tool TEXT NOT NULL, input TEXT NOT NULL,
    outcome TEXT NOT NULL, detail TEXT, created_at TEXT NOT NULL
  );
  `,
  `CREATE TABLE corrections (id INTEGER PRIMARY KEY AUTOINCREMENT, heard TEXT NOT NULL, heard_key TEXT NOT NULL, meant TEXT NOT NULL, created_at TEXT NOT NULL);
   CREATE INDEX corrections_key ON corrections(heard_key);`,
  "CREATE TABLE telegram_chats (id TEXT PRIMARY KEY, title TEXT NOT NULL, username TEXT, kind TEXT NOT NULL);",
];

export type Row = Record<string, any>;

export class Db {
  readonly raw: DatabaseSync;

  constructor(file: string) {
    if (file !== ":memory:") fs.mkdirSync(path.dirname(file), { recursive: true, mode: 0o700 });
    this.raw = new DatabaseSync(file);
    this.raw.exec("PRAGMA journal_mode=WAL; PRAGMA foreign_keys=ON; PRAGMA busy_timeout=5000;");
    const version = (this.raw.prepare("PRAGMA user_version").get() as Row).user_version as number;
    for (let v = version; v < MIGRATIONS.length; v++) {
      this.raw.exec("BEGIN");
      try {
        this.raw.exec(MIGRATIONS[v]!);
        this.raw.exec(`PRAGMA user_version=${v + 1}`);
        this.raw.exec("COMMIT");
      } catch (e) {
        this.raw.exec("ROLLBACK");
        throw e;
      }
    }
    if (file !== ":memory:") fs.chmodSync(file, 0o600);
  }

  all<T = Row>(sql: string, ...args: SQLInputValue[]): T[] {
    return this.raw.prepare(sql).all(...args) as T[];
  }
  get<T = Row>(sql: string, ...args: SQLInputValue[]): T | undefined {
    return this.raw.prepare(sql).get(...args) as T | undefined;
  }
  run(sql: string, ...args: SQLInputValue[]): { changes: number; id: number } {
    const r = this.raw.prepare(sql).run(...args);
    return { changes: Number(r.changes), id: Number(r.lastInsertRowid) };
  }
  meta(key: string): string | null {
    return this.get<{ value: string }>("SELECT value FROM meta WHERE key=?", key)?.value ?? null;
  }
  setMeta(key: string, value: string): void {
    this.run("INSERT INTO meta(key,value) VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value", key, value);
  }
  close(): void {
    this.raw.close();
  }
}

export const now = (): string => new Date().toISOString();
