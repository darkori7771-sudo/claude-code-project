// Microphone -> 16 kHz mono PCM16, about 40 ms per message.
class Capture extends AudioWorkletProcessor {
  constructor() {
    super();
    this.ratio = sampleRate / 16000;
    this.pos = 0; this.sum = 0; this.count = 0;
    this.out = new Int16Array(640); this.n = 0;
  }
  process(inputs) {
    const ch = inputs[0][0];
    if (!ch) return true;
    for (let i = 0; i < ch.length; i++) {
      this.sum += ch[i]; this.count++; this.pos++;
      if (this.pos >= this.ratio) { // averaging is a cheap low-pass before decimation
        const v = Math.max(-1, Math.min(1, this.sum / this.count));
        this.out[this.n++] = v * 32767;
        this.pos -= this.ratio; this.sum = 0; this.count = 0;
        if (this.n === this.out.length) { this.port.postMessage(this.out.buffer.slice(0)); this.n = 0; }
      }
    }
    return true;
  }
}
registerProcessor("capture", Capture);
