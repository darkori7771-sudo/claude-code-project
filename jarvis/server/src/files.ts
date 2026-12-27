import { execFile } from "node:child_process";
import crypto from "node:crypto";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { promisify } from "node:util";
import type Anthropic from "@anthropic-ai/sdk";
import mammoth from "mammoth";
import { UserError } from "./agent.ts";
import type { Db } from "./db.ts";
import { now } from "./db.ts";

const run = promisify(execFile);
type Block = Anthropic.Beta.BetaContentBlockParam;
type Part = { t: "text"; text: string } | { t: "image" | "pdf"; file: string; mime: string };
export type Transcriber = (pcm16k: Buffer) => Promise<string>;

const MB = 1 << 20;
const MAX_TEXT = 300_000;
const FRAMES = 12;
const TEXT_EXT = /\.(txt|md|csv|tsv|json|srt|vtt|html?|xml|ya?ml|log)$/i;

/** Detect images by content: the browser-supplied type is not trusted. */
function sniffImage(b: Buffer): string | null {
  if (b.subarray(0, 3).equals(Buffer.from([0xff, 0xd8, 0xff]))) return "image/jpeg";
  if (b.subarray(0, 8).equals(Buffer.from("89504e470d0a1a0a", "hex"))) return "image/png";
  if (b.toString("latin1", 0, 4) === "GIF8") return "image/gif";
  if (b.toString("latin1", 0, 4) === "RIFF" && b.toString("latin1", 8, 12) === "WEBP") return "image/webp";
  return null;
}

export class AttachmentStore {
  private dir: string;

  constructor(private db: Db, dataDir: string, private transcribe: Transcriber) {
    this.dir = path.join(dataDir, "files");
    fs.mkdirSync(this.dir, { recursive: true, mode: 0o700 });
  }

  info(id: string): { id: string; name: string; kind: string } {
    const a = this.db.get<{ id: string; name: string; kind: string }>("SELECT id,name,kind FROM attachments WHERE id=?", id);
    if (!a) throw new UserError("no_file", "attachment not found");
    return { id: a.id, name: a.name, kind: a.kind };
  }

  /** Content blocks for Claude. Deterministic: files are immutable once stored. */
  blocks(id: string): Block[] {
    const a = this.db.get<{ name: string; parts: string }>("SELECT name,parts FROM attachments WHERE id=?", id);
    if (!a) return [{ type: "text", text: "[attachment was deleted by the owner]" }];
    return (JSON.parse(a.parts) as Part[]).map((p): Block => {
      if (p.t === "text") return { type: "text", text: p.text };
      const data = fs.readFileSync(path.join(this.dir, p.file)).toString("base64");
      return p.t === "pdf"
        ? { type: "document", title: a.name, source: { type: "base64", media_type: "application/pdf", data } }
        : { type: "image", source: { type: "base64", media_type: p.mime as "image/jpeg", data } };
    });
  }

  preview(id: string): { file: string; mime: string } | null {
    const a = this.db.get<{ parts: string }>("SELECT parts FROM attachments WHERE id=?", id);
    const p = a && (JSON.parse(a.parts) as Part[]).find((x) => x.t !== "text");
    return p ? { file: path.join(this.dir, p.file), mime: p.mime } : null;
  }

  private store(data: Buffer, ext: string): string {
    const file = `${crypto.randomUUID()}.${ext}`;
    fs.writeFileSync(path.join(this.dir, file), data, { mode: 0o600 });
    return file;
  }

  async add(name: string, mime: string, data: Buffer): Promise<{ id: string; name: string; kind: string }> {
    const safe = path.basename(name).replace(/[\p{C}<>]/gu, "").slice(0, 150) || "file";
    const image = sniffImage(data);
    let kind: string, parts: Part[];
    if (image) {
      if (data.length > 7 * MB) throw new UserError("file_too_large", "Images can be up to 7 MB");
      kind = "image";
      parts = [{ t: "text", text: `[Image: ${safe}]` }, { t: "image", file: this.store(data, image.slice(6)), mime: image }];
    } else if (data.toString("latin1", 0, 5) === "%PDF-") {
      if (data.length > 20 * MB) throw new UserError("file_too_large", "PDF files can be up to 20 MB");
      kind = "pdf";
      parts = [{ t: "pdf", file: this.store(data, "pdf"), mime: "application/pdf" }];
    } else if (/\.docx$/i.test(safe)) {
      const { value } = await mammoth.extractRawText({ buffer: data }).catch(() => { throw new UserError("bad_file", "This .docx file cannot be read"); });
      kind = "document";
      parts = [this.text(safe, value)];
    } else if (/^(video|audio)\//.test(mime)) {
      kind = mime.startsWith("video/") ? "video" : "audio";
      parts = await this.media(safe, data);
    } else if (TEXT_EXT.test(safe) || mime.startsWith("text/")) {
      kind = "document";
      parts = [this.text(safe, data.toString("utf8"))];
    } else {
      throw new UserError("unsupported_file", `Unsupported file type: ${safe}. Supported: images, PDF, DOCX, text, CSV, audio, video`);
    }
    const id = crypto.randomUUID();
    this.db.run("INSERT INTO attachments(id,name,mime,size,kind,parts,created_at) VALUES(?,?,?,?,?,?,?)", id, safe, image ?? mime, data.length, kind, JSON.stringify(parts), now());
    return { id, name: safe, kind };
  }

  private text(name: string, body: string): Part {
    const cut = body.length > MAX_TEXT;
    return { t: "text", text: `[File: ${name}${cut ? `; only the first ${MAX_TEXT} of ${body.length} characters are included` : ""}]\n${body.slice(0, MAX_TEXT)}` };
  }

  /** Video and audio: evenly spaced frames plus a transcript. */
  private async media(name: string, data: Buffer): Promise<Part[]> {
    const tmp = fs.mkdtempSync(path.join(os.tmpdir(), "jarvis-"));
    try {
      const src = path.join(tmp, "in");
      fs.writeFileSync(src, data);
      let probe: any;
      try {
        // `file:` + whitelist: a crafted playlist must not make ffmpeg open other files or URLs.
        const { stdout } = await run("ffprobe", ["-v", "error", "-protocol_whitelist", "file", "-show_entries", "format=duration:stream=codec_type", "-of", "json", `file:${src}`], { timeout: 30_000 });
        probe = JSON.parse(stdout);
      } catch (e: any) {
        if (e?.code === "ENOENT") throw new UserError("no_ffmpeg", "ffmpeg is not installed on the server; audio and video cannot be analysed");
        throw new UserError("bad_file", `${name} cannot be read as audio or video`);
      }
      const seconds = Number(probe.format?.duration ?? 0);
      if (seconds > 30 * 60) throw new UserError("file_too_large", "Audio and video can be up to 30 minutes long");
      const has = (t: string) => (probe.streams ?? []).some((s: any) => s.codec_type === t);
      const parts: Part[] = [];
      if (has("video") && seconds > 0) {
        const count = Math.min(FRAMES, Math.max(1, Math.ceil(seconds)));
        const step = seconds / count;
        await run("ffmpeg", ["-v", "error", "-protocol_whitelist", "file", "-i", `file:${src}`, "-vf", `fps=${count / seconds},scale='min(960,iw)':-2`, "-frames:v", String(count), "-q:v", "4", path.join(tmp, "f%03d.jpg")], { timeout: 300_000 });
        for (const [i, f] of fs.readdirSync(tmp).filter((x) => /^f\d+\.jpg$/.test(x)).sort().entries()) {
          parts.push({ t: "text", text: `[Frame at about ${Math.round((i + 0.5) * step)} s]` });
          parts.push({ t: "image", file: this.store(fs.readFileSync(path.join(tmp, f)), "jpg"), mime: "image/jpeg" });
        }
      }
      let transcript = "(no audio track)";
      if (has("audio")) {
        const pcm = path.join(tmp, "a.pcm");
        await run("ffmpeg", ["-v", "error", "-protocol_whitelist", "file", "-i", `file:${src}`, "-vn", "-ac", "1", "-ar", "16000", "-f", "s16le", pcm], { timeout: 300_000 });
        try {
          transcript = (await this.transcribe(fs.readFileSync(pcm))) || "(no speech recognised)";
        } catch (e) {
          transcript = `(transcription failed: ${(e as Error).message})`;
        }
      }
      parts.unshift({ t: "text", text: `[${has("video") ? "Video" : "Audio"}: ${name}, ${Math.round(seconds)} s]\nMachine transcript, may contain errors:\n${transcript}` });
      return parts;
    } finally {
      fs.rmSync(tmp, { recursive: true, force: true });
    }
  }
}
