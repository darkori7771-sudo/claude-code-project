import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const here = path.dirname(fileURLToPath(import.meta.url));
export const ROOT = path.resolve(here, "../..");

/** Minimal .env loader: real environment variables always win. */
function loadDotEnv(file: string): void {
  if (!fs.existsSync(file)) return;
  for (const line of fs.readFileSync(file, "utf8").split(/\r?\n/)) {
    const m = /^\s*([A-Z][A-Z0-9_]*)\s*=\s*(.*?)\s*$/.exec(line);
    if (!m || line.trimStart().startsWith("#")) continue;
    const value = m[2]!.replace(/^(["'])(.*)\1$/, "$2");
    if (value && process.env[m[1]!] === undefined) process.env[m[1]!] = value;
  }
}

export interface Config {
  host: string;
  port: number;
  dataDir: string;
  webDir: string;
  /** Public origin, e.g. https://jarvis.example.com. Used for cookie flags and Origin checks. */
  publicUrl: string | null;
  masterKey: string | null;
  setupToken: string | null;
  speechUrl: string | null;
  elevenBase: string;
  /** Streaming over WebSocket. Off by default: the live recogniser wrote short Tajik phrases as Russian in real use. */
  elevenWebSocket: boolean;
  anthropicBase: string | undefined;
  youtubeBase: string;
  telegramBase: string;
  youtubeSite: string;
  /** Lets JARVIS open sites, apps and folders on the Mac it runs on. */
  computerControl: boolean;
}

export function loadConfig(env: NodeJS.ProcessEnv = process.env): Config {
  if (env === process.env) loadDotEnv(path.join(ROOT, ".env"));
  return {
    host: env.JARVIS_HOST ?? "127.0.0.1",
    port: Number(env.JARVIS_PORT ?? 8787),
    dataDir: path.resolve(env.JARVIS_DATA_DIR ?? path.join(ROOT, "data")),
    webDir: path.resolve(env.JARVIS_WEB_DIR ?? path.join(ROOT, "web/dist")),
    publicUrl: env.JARVIS_PUBLIC_URL?.replace(/\/$/, "") || null,
    masterKey: env.JARVIS_MASTER_KEY || null,
    setupToken: env.JARVIS_SETUP_TOKEN || null,
    speechUrl: env.JARVIS_SPEECH_URL?.replace(/\/$/, "") || null,
    elevenBase: (env.JARVIS_ELEVEN_BASE ?? "https://api.elevenlabs.io").replace(/\/$/, ""),
    elevenWebSocket: env.JARVIS_ELEVEN_WEBSOCKET === "1",
    anthropicBase: env.JARVIS_ANTHROPIC_BASE || undefined,
    computerControl: process.platform === "darwin" && env.JARVIS_COMPUTER_CONTROL !== "0",
    youtubeSite: (env.JARVIS_YOUTUBE_SITE ?? "https://www.youtube.com").replace(/\/$/, ""),
    telegramBase: (env.JARVIS_TELEGRAM_BASE ?? "https://api.telegram.org").replace(/\/$/, ""),
    youtubeBase: (env.JARVIS_YOUTUBE_BASE ?? "https://www.googleapis.com/youtube/v3").replace(/\/$/, ""),
  };
}
