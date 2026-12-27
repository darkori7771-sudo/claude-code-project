/* Hands the microphone's sound to ear.js in pieces of 512 samples, without passing the page. */
registerProcessor('mic', class extends AudioWorkletProcessor {
  constructor() { super(); this.b = new Float32Array(512); this.n = 0; this.on = true; this.port.onmessage = ({ data }) => { if (data.to) this.to = data.to; if (data.off) this.on = false; }; }
  process([[x]]) {
    if (x) for (let i = 0; i < x.length; i++) { this.b[this.n++] = x[i]; if (this.n === 512) { this.to?.postMessage(this.b); this.n = 0; } }
    return this.on;
  }
});
