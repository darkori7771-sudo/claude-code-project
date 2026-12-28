// Microphone -> 16 kHz mono PCM16, about 40 ms per message.
const TAPS = 64;
class Capture extends AudioWorkletProcessor {
  constructor() {
    super();
    this.ratio = sampleRate / 16000;
    this.pos = 0;
    this.hist = new Float32Array(TAPS); this.w = 0;
    this.out = new Int16Array(640); this.n = 0;
    // Low-pass below 8 kHz before decimation: without it, sibilants (ш, с, ҷ) fold back as noise.
    const fc = Math.min(0.5, 7400 / sampleRate);
    let sum = 0;
    this.h = Float32Array.from({ length: TAPS }, (_, i) => {
      const x = i - (TAPS - 1) / 2, a = (2 * Math.PI * i) / (TAPS - 1);
      const v = (Math.sin(2 * Math.PI * fc * x) / (Math.PI * x)) * (0.42 - 0.5 * Math.cos(a) + 0.08 * Math.cos(2 * a));
      sum += v;
      return v;
    });
    this.h = this.h.map((v) => v / sum);
  }
  process(inputs) {
    const ch = inputs[0][0];
    if (!ch) return true;
    for (let i = 0; i < ch.length; i++) {
      this.hist[this.w] = ch[i];
      this.w = (this.w + 1) & (TAPS - 1);
      if (++this.pos < this.ratio) continue;
      this.pos -= this.ratio;
      // The wanted moment lies between two input samples when the ratio is not whole (44.1 kHz microphones).
      const back = this.pos;
      let a = 0, b = 0;
      for (let k = 0; k < TAPS - 1; k++) { a += this.h[k] * this.hist[(this.w - 1 - k) & (TAPS - 1)]; b += this.h[k] * this.hist[(this.w - 2 - k) & (TAPS - 1)]; }
      const y = a + (b - a) * back;
      this.out[this.n++] = Math.max(-1, Math.min(1, y)) * 32767;
      if (this.n === this.out.length) { this.port.postMessage(this.out.buffer.slice(0)); this.n = 0; }
    }
    return true;
  }
}
registerProcessor("capture", Capture);
