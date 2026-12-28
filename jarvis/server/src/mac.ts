import { execFile } from "node:child_process";
import crypto from "node:crypto";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { promisify } from "node:util";
import { ROOT } from "./config.ts";

const exec = promisify(execFile);
export type Run = (file: string, args: string[], timeoutMs?: number) => Promise<string>;
const run: Run = async (file, args, timeoutMs = 20_000) => (await exec(file, args, { timeout: timeoutMs, maxBuffer: 1 << 20 })).stdout;

export interface MacInfo { width: number; height: number; screenRecording: boolean; accessibility: boolean }
export interface Shot { data: string; width: number; height: number }

const LONG_EDGE = 1568;

/** Applications JARVIS never types or clicks in, whatever it is asked: secrets, shells and security settings. */
const FORBIDDEN = [
  /^com\.apple\.(terminal|keychainaccess|passwords|scripteditor2|systempreferences|systemsettings|automator)/i,
  /^com\.googlecode\.iterm2/i, /^dev\.warp\./i, /^net\.kovidgoyal\.kitty/i, /^com\.mitchellh\.ghostty/i, /^org\.alacritty/i,
  /1password/i, /bitwarden/i, /lastpass/i, /dashlane/i, /keepass/i,
];

/** Screen, mouse and keyboard of the Mac this server runs on. */
export class Mac {
  private helper: Promise<string> | null = null;
  private scale = 1;
  private size = { width: 0, height: 0 };

  constructor(readonly available: boolean, private dataDir: string, private exec: Run = run) {}

  /** Builds the helper once per version. Needs Apple's Command Line Tools. */
  private build(): Promise<string> {
    this.helper ??= (async () => {
      const src = path.join(ROOT, "server/native/mac-helper.swift");
      const hash = crypto.createHash("sha256").update(fs.readFileSync(src)).digest("hex").slice(0, 12);
      const bin = path.join(this.dataDir, `mac-helper-${hash}`);
      if (fs.existsSync(bin)) return bin;
      try {
        await this.exec("/usr/bin/xcrun", ["swiftc", "-swift-version", "5", "-O", src, "-o", bin], 180_000);
      } catch (e) {
        const msg = String((e as { stderr?: string }).stderr ?? (e as Error).message);
        throw new Error(/xcode-select|no developer tools|unable to find utility/i.test(msg) ? "Apple's Command Line Tools are missing. In Terminal run: xcode-select --install" : `Could not build the Mac helper: ${msg.slice(0, 1500)}`);
      }
      return bin;
    })().catch((e) => { this.helper = null; throw e; });
    return this.helper;
  }

  private async call(...args: (string | number)[]): Promise<string> {
    if (!this.available) throw new Error("Controlling the screen works only when JARVIS runs on the owner's Mac.");
    const bin = await this.build();
    try {
      return (await this.exec(bin, args.map(String), args[0] === "hold" ? 330_000 : 120_000)).trim();
    } catch (e) {
      throw new Error(String((e as { stderr?: string }).stderr || (e as Error).message).trim().slice(0, 300));
    }
  }

  async info(): Promise<MacInfo> { return JSON.parse(await this.call("info")) as MacInfo; }
  async requestPermissions(): Promise<void> { await this.call("request"); }
  async quit(app: string): Promise<void> { await this.call("quit", app); }

  /** Full main display, scaled to fit the model's image limits. Coordinates from Claude are in this image's pixels. */
  async screenshot(): Promise<Shot> {
    const info = await this.info();
    if (!info.screenRecording) throw new Error("macOS has not granted Screen Recording to the app that runs JARVIS (Terminal). System Settings → Privacy & Security → Screen Recording, then restart JARVIS.");
    this.scale = Math.min(1, LONG_EDGE / Math.max(info.width, info.height));
    this.size = { width: Math.round(info.width * this.scale), height: Math.round(info.height * this.scale) };
    return this.capture([], this.size);
  }

  async zoom(region: [number, number, number, number]): Promise<Shot> {
    const [a, b] = [this.point(region[0], region[1]), this.point(region[2], region[3])];
    const w = b.x - a.x, h = b.y - a.y;
    if (w < 4 || h < 4) throw new Error("the region is empty");
    const k = Math.min(this.size.width / w, this.size.height / h);
    return this.capture(["-R", `${a.x},${a.y},${w},${h}`], { width: Math.max(1, Math.round(w * k)), height: Math.max(1, Math.round(h * k)) });
  }

  private async capture(extra: string[], size: { width: number; height: number }): Promise<Shot> {
    const file = path.join(os.tmpdir(), `jarvis-${crypto.randomUUID()}.jpg`);
    try {
      await this.exec("/usr/sbin/screencapture", ["-x", ...(extra.length ? extra : ["-m"]), "-t", "jpg", file]);
      await this.exec("/usr/bin/sips", ["-z", String(size.height), String(size.width), "-s", "formatOptions", "70", file]);
      return { data: fs.readFileSync(file).toString("base64"), ...size };
    } finally { fs.rmSync(file, { force: true }); }
  }

  private point(x: number, y: number): { x: number; y: number } {
    if (!this.size.width) throw new Error("take a screenshot first");
    if (!(x >= 0 && y >= 0 && x <= this.size.width && y <= this.size.height)) throw new Error(`coordinate [${x}, ${y}] is outside the ${this.size.width}x${this.size.height} screenshot`);
    return { x: Math.round(x / this.scale), y: Math.round(y / this.scale) };
  }

  /** Checked before every click and keystroke. */
  private async guard(): Promise<void> {
    const front = JSON.parse(await this.call("front")) as { bundle: string; app: string; title: string };
    if (FORBIDDEN.some((f) => f.test(front.bundle))) throw new Error(`"${front.app}" is in front, and JARVIS is not allowed to act there. Bring another application to the front with open_app.`);
    if (/^TajJarvis\b/.test(front.title)) throw new Error("The TajJarvis window itself is in front, and it must not be operated: its buttons belong to the owner. Open the site or application you need with open_website or open_app.");
  }

  /** One member of computer_toolset_20260801. Returns text or an image. */
  async act(name: string, input: any): Promise<string | Shot> {
    const at = async (c: unknown): Promise<{ x: number; y: number }> => {
      if (c === undefined || c === null) return JSON.parse(await this.call("cursor"));
      if (!Array.isArray(c) || c.length !== 2 || !c.every((v) => typeof v === "number")) throw new Error("coordinate must be [x, y]");
      return this.point(c[0] as number, c[1] as number);
    };
    const str = (v: unknown, what: string, max = 20_000): string => { if (typeof v !== "string" || !v || v.length > max) throw new Error(`${what} is missing or too long`); return v; };
    const mods = input?.text === undefined ? "" : str(input.text, "modifier", 40);
    switch (name) {
      case "screenshot": return this.screenshot();
      case "zoom": {
        const r = input.region;
        if (!Array.isArray(r) || r.length !== 4 || !r.every((v: unknown) => typeof v === "number")) throw new Error("region must be [x0, y0, x1, y1]");
        return this.zoom(r as [number, number, number, number]);
      }
      case "wait": await new Promise((r) => setTimeout(r, Math.min(30, Math.max(0, Number(input.duration) || 1)) * 1000)); return "OK";
      case "cursor_position": { const p = JSON.parse(await this.call("cursor")); return `[${Math.round(p.x * this.scale)}, ${Math.round(p.y * this.scale)}]`; }
      case "mouse_move": { const p = await at(input.coordinate); await this.call("move", p.x, p.y); return "OK"; }
    }
    await this.guard();
    switch (name) {
      case "left_click": case "right_click": case "middle_click": case "double_click": case "triple_click": {
        const p = await at(input.coordinate);
        const button = name === "right_click" ? "right" : name === "middle_click" ? "middle" : "left";
        await this.call("click", p.x, p.y, button, name === "double_click" ? 2 : name === "triple_click" ? 3 : 1, mods);
        return "OK";
      }
      case "left_click_drag": { const a = await at(input.start_coordinate), b = await at(input.coordinate); await this.call("drag", a.x, a.y, b.x, b.y, mods); return "OK"; }
      case "left_mouse_down": await this.call("down"); return "OK";
      case "left_mouse_up": await this.call("up"); return "OK";
      case "scroll": {
        const p = await at(input.coordinate), n = Math.min(50, Math.max(1, Math.round(Number(input.scroll_amount) || 3)));
        const d = ({ up: [0, -n], down: [0, n], left: [-n, 0], right: [n, 0] } as Record<string, [number, number]>)[input.scroll_direction];
        if (!d) throw new Error("unknown scroll direction");
        await this.call("scroll", p.x, p.y, d[0], d[1], mods);
        return "OK";
      }
      case "type": await this.call("type", str(input.text, "text")); return "OK";
      case "key": await this.call("key", str(input.text, "key", 60), Math.min(100, Math.max(1, Math.round(Number(input.repeat) || 1)))); return "OK";
      case "hold_key": await this.call("hold", str(input.text, "key", 60), Math.min(30, Math.max(0.05, Number(input.duration) || 1)) * 1000); return "OK";
      default: throw new Error(`"${name}" is not supported`);
    }
  }
}
