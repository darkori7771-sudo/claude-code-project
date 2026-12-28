import { execFile } from "node:child_process";
import os from "node:os";
import path from "node:path";
import { promisify } from "node:util";

export type Exec = (file: string, args: string[]) => Promise<unknown>;
const run: Exec = (file, args) => promisify(execFile)(file, args, { timeout: 15_000 });

/** Sites that open without asking. Anything else is confirmed first, since a page or file could have suggested it. */
const KNOWN = ["youtube.com", "youtu.be", "google.com", "google.ru", "gmail.com", "instagram.com", "facebook.com", "tiktok.com", "telegram.org", "t.me", "whatsapp.com", "x.com", "linkedin.com", "wikipedia.org",
  "yandex.ru", "ya.ru", "vk.com", "ok.ru", "mail.ru", "avito.ru", "ozon.ru", "wildberries.ru", "2gis.ru", "gosuslugi.ru", "github.com", "claude.ai", "claude.com", "chatgpt.com", "elevenlabs.io", "canva.com", "apple.com", "spotify.com", "netflix.com",
  "khovar.tj", "mmk.tj", "president.tj", "somon.tj"];
export const FOLDERS = { downloads: "Downloads", documents: "Documents", desktop: "Desktop", pictures: "Pictures", movies: "Movies", music: "Music", home: "" } as const;

/** Acts on the Mac this server runs on. Arguments go to programs directly, never through a shell. */
export class Computer {
  constructor(readonly enabled: boolean, private exec: Exec = run) {}

  private guard(): void {
    if (!this.enabled) throw new Error("Controlling the computer works only when JARVIS itself runs on the owner's Mac.");
  }

  static parse(raw: string): { url: string; known: boolean } {
    const u = new URL(/^[a-z][a-z0-9+.-]*:/i.test(raw) ? raw : `https://${raw}`);
    if (u.protocol !== "https:" && u.protocol !== "http:") throw new Error("only http and https addresses can be opened");
    if (u.username || u.password) throw new Error("addresses with embedded credentials are refused");
    const host = u.hostname.toLowerCase();
    return { url: u.href, known: u.protocol === "https:" && KNOWN.some((k) => host === k || host.endsWith(`.${k}`)) };
  }

  async openUrl(url: string): Promise<void> { this.guard(); await this.exec("/usr/bin/open", [Computer.parse(url).url]); }

  async openApp(name: string): Promise<void> {
    this.guard();
    if (!/^[\p{L}\p{N}][\p{L}\p{N} .+&-]{0,59}$/u.test(name)) throw new Error("not an application name");
    try { await this.exec("/usr/bin/open", ["-a", name]); } catch { throw new Error(`No application called "${name}" was found on this Mac.`); }
  }

  async openFolder(folder: keyof typeof FOLDERS): Promise<void> { this.guard(); await this.exec("/usr/bin/open", [path.join(os.homedir(), FOLDERS[folder])]); }

  async volume(percent: number): Promise<void> { this.guard(); await this.exec("/usr/bin/osascript", ["-e", `set volume output volume ${Math.round(percent)}`, "-e", `set volume output muted ${percent < 1}`]); }
}
