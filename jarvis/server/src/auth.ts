import crypto from "node:crypto";
import type { FastifyReply, FastifyRequest } from "fastify";
import type { Db } from "./db.ts";
import { now } from "./db.ts";

export const COOKIE = "jarvis_session";
const DAYS = 60;
const sha = (s: string) => crypto.createHash("sha256").update(s).digest("hex");

/** One owner, one password. The first password can only be set with the setup token printed on the server console. */
export class Auth {
  readonly setupToken: string;

  constructor(private db: Db, setupToken: string | null, private secureCookie: boolean) {
    this.setupToken = setupToken ?? crypto.randomBytes(9).toString("base64url");
  }

  get initialized(): boolean {
    return this.db.meta("password") !== null;
  }

  private static hash(password: string, salt = crypto.randomBytes(16)): string {
    return `${salt.toString("base64")}:${crypto.scryptSync(password, salt, 64, { N: 32768, maxmem: 64 << 20 }).toString("base64")}`;
  }

  setup(token: string, password: string): boolean {
    if (this.initialized || !safeEqual(sha(token), sha(this.setupToken))) return false;
    this.db.setMeta("password", Auth.hash(password));
    return true;
  }

  verify(password: string): boolean {
    const stored = this.db.meta("password");
    if (!stored) return false;
    return safeEqual(Auth.hash(password, Buffer.from(stored.split(":")[0]!, "base64")), stored);
  }

  changePassword(current: string, next: string): boolean {
    if (!this.verify(current)) return false;
    this.db.setMeta("password", Auth.hash(next));
    this.db.run("DELETE FROM sessions");
    return true;
  }

  login(reply: FastifyReply, userAgent: string | undefined): void {
    const token = crypto.randomBytes(32).toString("base64url");
    const expires = new Date(Date.now() + DAYS * 86400_000);
    this.db.run("DELETE FROM sessions WHERE expires_at < ?", now());
    this.db.run("INSERT INTO sessions VALUES(?,?,?,?)", sha(token), now(), expires.toISOString(), userAgent?.slice(0, 200) ?? null);
    reply.setCookie(COOKIE, token, { path: "/", httpOnly: true, sameSite: "strict", secure: this.secureCookie, expires });
  }

  logout(req: FastifyRequest, reply: FastifyReply): void {
    const token = req.cookies[COOKIE];
    if (token) this.db.run("DELETE FROM sessions WHERE token_hash=?", sha(token));
    reply.clearCookie(COOKIE, { path: "/" });
  }

  check(req: FastifyRequest): boolean {
    const token = req.cookies[COOKIE];
    return !!token && !!this.db.get("SELECT 1 FROM sessions WHERE token_hash=? AND expires_at>?", sha(token), now());
  }
}

function safeEqual(a: string, b: string): boolean {
  const x = Buffer.from(a), y = Buffer.from(b);
  return x.length === y.length && crypto.timingSafeEqual(x, y);
}
