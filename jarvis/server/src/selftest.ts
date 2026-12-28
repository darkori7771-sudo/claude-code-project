/**
 * Live check against the real services, using the same code paths as the product. Spends a little credit.
 *   npm run selftest                      Claude + speech round trip
 *   npm run selftest -- --out /tmp/wav    also keep the synthesized audio
 *   npm run selftest -- --voice <id>      try a specific ElevenLabs voice
 */
import fs from "node:fs";
import path from "node:path";
import Anthropic from "@anthropic-ai/sdk";
import { Computer } from "./computer.ts";
import { loadConfig } from "./config.ts";
import { Db } from "./db.ts";
import { Dictionary } from "./dictionary.ts";
import { Mac } from "./mac.ts";
import { MemoryStore } from "./memory.ts";
import { SettingsStore } from "./settings.ts";
import { wav } from "./speech/elevenlabs.ts";
import { Speech } from "./speech/index.ts";
import { isPersianScript, matchWake, normalizeTajik, speakable } from "./speech/text.ts";
import type { SpeechProvider } from "./speech/types.ts";
import type { Services } from "./tools.ts";
import { Telegram } from "./telegram.ts";
import { Vault } from "./vault.ts";

export const SENTENCES = [
  "Салом, ҷаноб! Имрӯз ҳаво хуб аст, пагоҳ бошад борон меборад.",
  "Ҷарвис, вохӯрии маро ба соати даҳуми рӯзи ҷумъа гузор.",
  "Ғайр аз ин, қарзи шумо то охири моҳ бояд пардохта шавад.",
  "Ӯ дар шаҳри Хуҷанд зиндагӣ мекунад ва забони тоҷикиро нағз медонад.",
];

const norm = (s: string) => normalizeTajik(s).toLowerCase().normalize("NFC").replace(/[^\p{L}\p{N}\s]/gu, " ").split(/\s+/).filter(Boolean);
export function wer(ref: string, hyp: string): { errors: number; words: number } {
  const r = norm(ref), h = norm(hyp);
  let row = h.map((_, i) => i + 1);
  row.unshift(0);
  for (let i = 1; i <= r.length; i++) {
    const next = [i];
    for (let j = 1; j <= h.length; j++) next[j] = Math.min(row[j]! + 1, next[j - 1]! + 1, row[j - 1]! + (r[i - 1] === h[j - 1] ? 0 : 1));
    row = next;
  }
  return { errors: row[h.length]!, words: r.length };
}

export function resample(pcm: Buffer, from: number, to = 16000): Buffer {
  const n = Math.floor((pcm.length / 2) * (to / from)), out = Buffer.alloc(n * 2), step = from / to, last = pcm.length / 2 - 1;
  for (let i = 0; i < n; i++) {
    // Average the source samples that fall into this output sample.
    const a = Math.floor(i * step), b = Math.min(last, Math.max(a, Math.floor((i + 1) * step) - 1));
    let s = 0;
    for (let k = a; k <= b; k++) s += pcm.readInt16LE(k * 2);
    out.writeInt16LE(Math.round(s / (b - a + 1)), i * 2);
  }
  return out;
}

export async function synthesize(p: SpeechProvider, text: string): Promise<{ pcm: Buffer; rate: number; firstMs: number }> {
  const chunks: Buffer[] = [];
  const t0 = performance.now();
  let rate = 0, firstMs = 0;
  await new Promise<void>((resolve, reject) => {
    void p.speak("tg", { audio: (b, r) => { firstMs ||= performance.now() - t0; rate = r; chunks.push(b); }, done: resolve, error: reject })
      .then((s) => { s.say(speakable(text, "tg", p.supportsTags)); s.end(); }, reject);
  });
  return { pcm: Buffer.concat(chunks), rate, firstMs };
}

/** Feeds audio at microphone speed, followed by silence, and waits for the committed text. */
export async function recogniseLive(p: SpeechProvider, pcm16k: Buffer): Promise<{ text: string; lagMs: number; partials: number }> {
  let text = "", partials = 0, last = 0;
  let fail: Error | null = null;
  const s = p.listen({ partial: () => { partials++; }, final: (t) => { text = `${text} ${t}`.trim(); last = performance.now(); }, error: (e) => { fail = e; } });
  const step = 3200;
  for (let i = 0; i < pcm16k.length; i += step) { s.push(pcm16k.subarray(i, i + step)); await new Promise((r) => setTimeout(r, 97)); }
  const ended = performance.now();
  for (let i = 0; i < 100 && !fail; i++) {
    s.push(Buffer.alloc(step));
    await new Promise((r) => setTimeout(r, 97));
    if (last > ended && performance.now() - last > 1500) break;
  }
  s.close();
  if (fail) throw fail;
  return { text, lagMs: last - ended, partials };
}

if (import.meta.url === `file://${process.argv[1]}`) {
  const arg = (n: string) => { const i = process.argv.indexOf(`--${n}`); return i > 0 ? process.argv[i + 1] : undefined; };
  const config = loadConfig();
  const file = path.join(config.dataDir, "jarvis.db");
  const db = new Db(fs.existsSync(file) ? file : ":memory:");
  const settings = new SettingsStore(db);
  const vault = new Vault(db, fs.existsSync(file) ? config.dataDir : null, config.masterKey);
  const s: Services = { db, config, settings, memory: new MemoryStore(db), computer: new Computer(false), dictionary: new Dictionary(db), mac: new Mac(false, config.dataDir), claude: () => { throw new Error("not used"); }, vault, telegram: new Telegram(db, vault, config) };
  if (arg("voice")) settings.get = ((g) => () => ({ ...g(), voiceId: arg("voice")! }))(settings.get.bind(settings));
  const speech = new Speech(s);
  const out = arg("out");
  let failed = 0;

  const key = s.vault.get("anthropic");
  if (key) {
    try {
      const t0 = performance.now();
      const m = await new Anthropic({ apiKey: key, authToken: null, baseURL: config.anthropicBase ?? "https://api.anthropic.com" }).messages.create({
        model: settings.get().model, max_tokens: 2000, output_config: { effort: "low" }, messages: [{ role: "user", content: "Бо як ҷумлаи кӯтоҳи тоҷикӣ салом гӯй." }],
      });
      console.log(`Claude  OK  ${Math.round(performance.now() - t0)} ms  ${m.model}: ${m.content.flatMap((b) => (b.type === "text" ? [b.text] : [])).join("")}`);
    } catch (e) { failed++; console.log(`Claude  FAILED  ${(e as Error).message}`); }
  } else console.log("Claude  skipped: no API key");

  for (const p of [speech.eleven(), speech.local()]) {
    if (!p) continue;
    console.log(`\n${p.id}`);
    const live = { errors: 0, words: 0 }, batch = { errors: 0, words: 0 };
    let persian = 0;
    try {
      for (const [i, ref] of SENTENCES.entries()) {
        const a = await synthesize(p, ref);
        const pcm = resample(a.pcm, a.rate);
        if (out) { fs.mkdirSync(out, { recursive: true }); fs.writeFileSync(path.join(out, `${p.id}-${i + 1}.wav`), wav(a.pcm, a.rate)); }
        const [l, b] = await Promise.all([recogniseLive(p, pcm), p.transcribe(pcm)]);
        for (const [sum, hyp] of [[live, l.text], [batch, b]] as const) { if (isPersianScript(hyp)) { persian++; continue; } const w = wer(ref, hyp); sum.errors += w.errors; sum.words += w.words; }
        console.log(`  said   ${ref}\n  live   ${l.text}\n  batch  ${b}\n         first audio ${Math.round(a.firstMs)} ms, ${(a.pcm.length / 2 / a.rate).toFixed(1)} s of speech, text ${Math.round(l.lagMs)} ms after the last word, ${l.partials} partials${ref.startsWith("Ҷарвис") ? `, wake word ${matchWake(l.text) !== null ? "found" : "MISSED"}` : ""}`);
      }
      const pct = (x: typeof live) => (x.words ? `${((100 * x.errors) / x.words).toFixed(1)}%` : "n/a");
      console.log(`  word error rate on synthetic speech: live ${pct(live)}, batch ${pct(batch)}`);
      if (persian) console.log(`  ${persian} of ${SENTENCES.length * 2} transcripts came in Persian script: JARVIS understands them, but they are not scored`);
    } catch (e) { failed++; console.log(`  FAILED  ${(e as Error).message}`); }
  }
  if (!speech.eleven() && !speech.local()) console.log("Speech  skipped: neither an ElevenLabs key nor JARVIS_SPEECH_URL");
  db.close();
  process.exit(failed ? 1 : 0);
}
