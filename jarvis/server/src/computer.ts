import { execFile } from "node:child_process";
import fs from "node:fs";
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

  /** Videos opened by JARVIS, so that stopping one never closes a page the owner opened. */
  private videos = new Set<string>();

  /** When the last video should be over; unknown lengths count as ten minutes. */
  videoEnds = 0;
  /** Other results of the last search, for «дигарашро мон». */
  nextVideos: { id: string; title: string; seconds: number | null }[] = [];

  async playVideo(id: string, seconds: number | null = null): Promise<void> {
    if (!/^[\w-]{11}$/.test(id)) throw new Error("not a YouTube video id");
    await this.openUrl(`https://www.youtube.com/watch?v=${id}&autoplay=1`);
    this.videos.add(id);
    this.videoEnds = Date.now() + (seconds ?? 600) * 1000;
  }

  /** Closes the tabs of videos JARVIS opened, in whichever browser is running. macOS asks the owner once. */
  async stopVideos(): Promise<number> {
    this.guard();
    const ids = [...this.videos];
    if (!ids.length) return 0;
    const match = ids.map((id) => `u contains "watch?v=${id}"`).join(" or ");
    let closed = 0;
    for (const app of ["Safari", "Google Chrome"]) {
      if (app !== "Safari" && !fs.existsSync(`/Applications/${app}.app`)) continue; // naming a missing application makes macOS ask where it is
      const lines = [`set n to 0`, `if application "${app}" is running then`, `tell application "${app}"`, `repeat with w in windows`, `repeat with i from (count tabs of w) to 1 by -1`, `set u to (URL of tab i of w) as text`,
        `if ${match} then`, `close tab i of w`, `set n to n + 1`, `end if`, `end repeat`, `end repeat`, `end tell`, `end if`, `return n`];
      try { closed += Number(await this.exec("/usr/bin/osascript", lines.flatMap((l) => ["-e", l])).then((r) => (r as { stdout?: string } | undefined)?.stdout ?? "0")) || 0; } catch { /* the browser is not installed or the owner said no */ }
    }
    if (closed) this.videos.clear();
    return closed;
  }

  /** The macOS lists in which the owner allows TajJarvis to see the screen and to click. */
  async openPrivacy(pane: "screen" | "accessibility" | "automation"): Promise<void> {
    this.guard();
    const name = { screen: "Privacy_ScreenCapture", accessibility: "Privacy_Accessibility", automation: "Privacy_Automation" }[pane];
    await this.exec("/usr/bin/open", [`x-apple.systempreferences:com.apple.preference.security?${name}`]);
  }

  async openApp(name: string): Promise<void> {
    this.guard();
    if (!/^[\p{L}\p{N}][\p{L}\p{N} .+&-]{0,59}$/u.test(name)) throw new Error("not an application name");
    try { await this.exec("/usr/bin/open", ["-a", name]); } catch { throw new Error(`No application called "${name}" was found on this Mac.`); }
  }

  async openFolder(folder: keyof typeof FOLDERS): Promise<void> { this.guard(); await this.exec("/usr/bin/open", [path.join(os.homedir(), FOLDERS[folder])]); }

  async changeVolume(by: number): Promise<number> {
    this.guard();
    const r = await this.exec("/usr/bin/osascript", ["-e", "output volume of (get volume settings)"]) as { stdout?: string } | undefined;
    const now = Number(r?.stdout), to = Math.min(100, Math.max(0, (Number.isFinite(now) ? now : 50) + by));
    await this.volume(to);
    return to;
  }

  async volume(percent: number): Promise<void> { this.guard(); await this.exec("/usr/bin/osascript", ["-e", `set volume output volume ${Math.round(percent)}`, "-e", `set volume output muted ${percent < 1}`]); }
}
