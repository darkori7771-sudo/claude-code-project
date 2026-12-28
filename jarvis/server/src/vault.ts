import crypto from "node:crypto";
import fs from "node:fs";
import path from "node:path";
import type { Db } from "./db.ts";
import { now } from "./db.ts";

/** Every credential JARVIS can hold, and the environment variable that overrides it. */
export const SECRET_ENV = {
  anthropic: "ANTHROPIC_API_KEY",
  elevenlabs: "ELEVENLABS_API_KEY",
  youtube: "YOUTUBE_API_KEY",
  telegram: "TELEGRAM_BOT_TOKEN",
} as const;
export type SecretName = keyof typeof SECRET_ENV;
export const isSecretName = (s: string): s is SecretName => Object.hasOwn(SECRET_ENV, s);

/**
 * Credentials at rest: AES-256-GCM. The master key comes from JARVIS_MASTER_KEY, or from a
 * 0600 file next to the database. Values never leave the server; the UI only sees a hint.
 */
export class Vault {
  private key: Buffer;

  constructor(private db: Db, dataDir: string | null, masterKey: string | null, private env: NodeJS.ProcessEnv = process.env) {
    if (masterKey) {
      this.key = crypto.scryptSync(masterKey, "jarvis-vault-v1", 32);
    } else if (dataDir) {
      const file = path.join(dataDir, "master.key");
      if (!fs.existsSync(file)) {
        fs.mkdirSync(dataDir, { recursive: true, mode: 0o700 });
        fs.writeFileSync(file, crypto.randomBytes(32).toString("base64"), { mode: 0o600, flag: "wx" });
      }
      this.key = Buffer.from(fs.readFileSync(file, "utf8").trim(), "base64");
    } else {
      this.key = crypto.randomBytes(32);
    }
  }

  encrypt(plain: string): string {
    const iv = crypto.randomBytes(12);
    const c = crypto.createCipheriv("aes-256-gcm", this.key, iv);
    const body = Buffer.concat([c.update(plain, "utf8"), c.final()]);
    return Buffer.concat([iv, c.getAuthTag(), body]).toString("base64");
  }

  decrypt(blob: string): string {
    const b = Buffer.from(blob, "base64");
    const d = crypto.createDecipheriv("aes-256-gcm", this.key, b.subarray(0, 12));
    d.setAuthTag(b.subarray(12, 28));
    return Buffer.concat([d.update(b.subarray(28)), d.final()]).toString("utf8");
  }

  get(name: SecretName): string | null {
    const fromEnv = this.env[SECRET_ENV[name]];
    if (fromEnv) return fromEnv;
    const row = this.db.get<{ ciphertext: string }>("SELECT ciphertext FROM secrets WHERE name=?", name);
    if (!row) return null;
    try {
      return this.decrypt(row.ciphertext);
    } catch {
      return null; // master key changed: treat as not configured
    }
  }

  set(name: SecretName, value: string): void {
    this.db.run(
      "INSERT INTO secrets(name,ciphertext,updated_at) VALUES(?,?,?) ON CONFLICT(name) DO UPDATE SET ciphertext=excluded.ciphertext, updated_at=excluded.updated_at",
      name, this.encrypt(value), now(),
    );
  }

  delete(name: SecretName): void {
    this.db.run("DELETE FROM secrets WHERE name=?", name);
  }

  describe(name: SecretName): { configured: boolean; source: "env" | "vault" | null; hint: string | null } {
    const value = this.get(name);
    if (!value) return { configured: false, source: null, hint: null };
    return {
      configured: true,
      source: this.env[SECRET_ENV[name]] ? "env" : "vault",
      hint: value.length > 12 ? `…${value.slice(-4)}` : "…",
    };
  }
}
