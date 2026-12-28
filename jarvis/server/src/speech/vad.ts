/** Energy-based voice activity detection with an adaptive noise floor. 16 kHz, 16-bit mono. */
export const RATE = 16000;
const FRAME = 320; // 20 ms

export interface VadOptions { silenceMs: number; /** Offer the utterance after this much silence, before it is certain that it ended. */ earlyMs: number; prerollMs: number; minSpeechMs: number; maxSpeechMs: number }
const DEFAULTS: VadOptions = { silenceMs: 700, earlyMs: Infinity, prerollMs: 500, minSpeechMs: 240, maxSpeechMs: 25_000 };

export class Vad {
  private o: VadOptions;
  private rest: Buffer = Buffer.alloc(0);
  private pre: Buffer[] = [];
  private seg: Buffer[] = [];
  private noise = 120;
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

  private frame(f: Buffer): void {
    let sum = 0;
    for (let i = 0; i < f.length; i += 2) { const v = f.readInt16LE(i); sum += v * v; }
    const rms = Math.sqrt(sum / FRAME);
    const loud = rms > Math.max(220, this.noise * (this.speaking ? 2 : 3));
    if (!loud) this.noise = this.noise * 0.97 + rms * 0.03;

    if (!this.speaking) {
      this.pre.push(Buffer.from(f));
      if (this.pre.length > this.o.prerollMs / 20) this.pre.shift();
      this.hot = loud ? this.hot + 1 : Math.max(0, this.hot - 1);
      if (this.hot >= 4) {
        this.speaking = true;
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
