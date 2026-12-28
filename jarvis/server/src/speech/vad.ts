/** Energy-based voice activity detection with an adaptive noise floor. 16 kHz, 16-bit mono. */
export const RATE = 16000;
const FRAME = 320; // 20 ms
const WINDOW = 200; // 4 s
const QUIET = 40; // dB of 16-bit samples, about 100 RMS: a soft voice or a distant microphone

export interface VadOptions { silenceMs: number; /** Offer the utterance after this much silence, before it is certain that it ended. */ earlyMs: number; prerollMs: number; minSpeechMs: number; maxSpeechMs: number }
const DEFAULTS: VadOptions = { silenceMs: 700, earlyMs: Infinity, prerollMs: 500, minSpeechMs: 240, maxSpeechMs: 25_000 };

export class Vad {
  private o: VadOptions;
  private rest: Buffer = Buffer.alloc(0);
  private pre: Buffer[] = [];
  private seg: Buffer[] = [];
  /** Starts with a moment of quiet, so somebody who is already talking when the microphone opens is heard. */
  private recent = new Float64Array(WINDOW).fill(QUIET - 6);
  private seen = 12;
  private level = 0;
  private low = QUIET - 6;
  private usual = QUIET - 6;
  private peak = 0;
  private room = false;
  /** Follows the loudness slowly, so a sudden much louder voice stands out. */
  private opened = 0;
  private nearer = 0;
  private hot = 0;
  private voiced = 0;
  private silent = 0;
  private offered = false;
  speaking = false;

  constructor(private on: { start?(): void; early?(pcm: Buffer): void; resumed?(): void; segment(pcm: Buffer): void }, options: Partial<VadOptions> = {}) {
    this.o = { ...DEFAULTS, ...options };
  }

  push(pcm: Buffer): void {
    let buf = this.rest.length ? Buffer.concat([this.rest, pcm]) : pcm;
    const size = FRAME * 2;
    while (buf.length >= size) {
      this.frame(buf.subarray(0, size));
      buf = buf.subarray(size);
    }
    this.rest = Buffer.from(buf);
  }

  /**
   * Loudness is judged against the room, not against a fixed level. The floor is the usual loudness of the last
   * seconds, so a television or a fan becomes the floor; inside a phrase, only sound clearly nearer to the
   * speaker's own level than to the floor counts as speech. Otherwise a phrase never ends in a noisy room.
   */
  private loud(f: Buffer): boolean {
    let sum = 0;
    for (let i = 0; i < f.length; i += 2) { const v = f.readInt16LE(i); sum += v * v; }
    const db = 10 * Math.log10(sum / FRAME + 1);
    this.level += (db - this.level) * 0.5;
    this.recent[this.seen++ % WINDOW] = db;
    if (this.seen % 10 === 0) {
      const sorted = [...this.recent.subarray(0, Math.min(this.seen, WINDOW))].sort((a, b) => a - b), at = (q: number) => sorted[Math.floor(q * (sorted.length - 1))]!;
      this.low = at(0.15);
      if (!this.speaking) this.usual = at(0.6);
      // One near speaker leaves gaps: over 4 s the usual level was 12.5 dB or more above the low one in 50 recordings,
      // and below that for several people or music in the room. Such a phrase would never end by itself: close it, and
      // let the recogniser judge what was in it. Right after the microphone opens nothing is known about the room yet.
      else if (this.seg.length >= (this.seen - this.seg.length < 80 ? WINDOW - 30 : 2 * WINDOW) && at(0.6) - this.low < 12) { this.usual = at(0.6); this.room = true; }
    }
    if (!this.speaking) return this.level > Math.max(QUIET, this.low + 9, this.usual + 7);
    // Somebody much louder joins in: the owner speaks over a television that had opened this phrase.
    this.nearer = this.level > this.opened + 11 ? this.nearer + 1 : 0;
    if (this.nearer >= 6) {
      this.seg = this.seg.slice(-(this.o.prerollMs / 20));
      this.voiced = this.nearer; this.silent = this.nearer = 0; this.opened = this.level;
      if (this.offered) { this.offered = false; this.on.resumed?.(); }
    }
    this.opened = Math.max(this.opened, Math.min(this.opened + 0.15, this.level));
    this.peak = Math.max(this.peak - 0.02, this.level);
    const floor = Math.max(this.low, Math.min(this.usual, this.low + 10));
    return this.level > Math.max(QUIET - 3, floor + 5, floor + 0.42 * (this.peak - floor), this.peak - 14);
  }

  private frame(f: Buffer): void {
    const loud = this.loud(f);
    if (this.room) { this.room = false; return this.finish(); }
    if (!this.speaking) {
      this.pre.push(Buffer.from(f));
      if (this.pre.length > this.o.prerollMs / 20) this.pre.shift();
      this.hot = loud ? this.hot + 1 : Math.max(0, this.hot - 1);
      if (this.hot >= 4) {
        this.speaking = true;
        this.peak = this.opened = this.level;
        this.nearer = 0;
        this.seg = this.pre;
        this.pre = [];
        this.voiced = this.hot;
        this.silent = this.hot = 0;
        this.on.start?.();
      }
      return;
    }
    this.seg.push(Buffer.from(f));
    if (loud) {
      this.voiced++; this.silent = 0;
      if (this.offered) { this.offered = false; this.on.resumed?.(); }
    } else this.silent++;
    if (!this.offered && this.silent * 20 >= this.o.earlyMs && this.voiced * 20 >= this.o.minSpeechMs) { this.offered = true; this.on.early?.(Buffer.concat(this.seg)); }
    if (this.silent * 20 >= this.o.silenceMs || this.seg.length * 20 >= this.o.maxSpeechMs) this.finish();
  }

  /** Close the current segment now (end of file, microphone off). */
  finish(): void {
    if (!this.speaking) return;
    const seg = this.seg, ok = this.voiced * 20 >= this.o.minSpeechMs;
    this.speaking = this.offered = false;
    this.seg = [];
    this.voiced = this.silent = 0;
    if (ok) this.on.segment(Buffer.concat(seg));
  }
}
