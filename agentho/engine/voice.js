'use strict';
/* Tajik text to speech inside the page: free, no service is asked.
   Model: Silero TTS v5_cis_base_nostress (Silero Team, MIT), see LICENSES.txt.
   In:  {load} | {id, text: plain Tajik words, who: speaker's name, rate, pitch} | {drop}: forget what is waiting
   Out: {progress} {ready} {fail} | {id, pcm: Float32Array at 48 kHz, ms} | {id, slip} */
importScripts('core.js');
let ac, vo, M, loading;
async function load() { const [m, S] = await open('voice', [['voice-1.txt'], ['voice-2.txt']]); M = m; [ac, vo] = S; await say('салом.', 'tgk_onaoy', 1, 1); }

/* inverse Fourier transform of 2400 points: two real frames at a time */
const N = 2400, HOP = 600, BINS = 1201, RADIX = [4, 4, 2, 3, 5, 5];
const stages = (() => { let l = 1, r = N; return RADIX.map(p => { r /= p; const c = new Float64Array(l * p * p), s = new Float64Array(l * p * p); for (let a = 0; a < l * p; a++) for (let q = 0; q < p; q++) { const w = 2 * Math.PI * (a * q % (l * p)) / (l * p); c[a * p + q] = Math.cos(w); s[a * p + q] = Math.sin(w); } const o = { p, l, r, c, s }; l *= p; return o; }); })();
function inverse(re, im) {
  let a = re, b = im, c = new Float64Array(N), d = new Float64Array(N);
  for (const { p, l, r, c: C, s: S } of stages) {
    for (let j = 0; j < l; j++) for (let k = 0; k < p; k++) { const t = j + k * l, o = t * r; for (let i = 0; i < r; i++) { let x = 0, y = 0; for (let q = 0; q < p; q++) { const u = (j * p + q) * r + i, w = t * p + q; x += a[u] * C[w] - b[u] * S[w]; y += a[u] * S[w] + b[u] * C[w]; } c[o + i] = x; d[o + i] = y; } }
    [a, c] = [c, a]; [b, d] = [d, b];
  }
  return [a, b];
}
const hann = Float64Array.from({ length: N }, (_, i) => .5 - .5 * Math.cos(2 * Math.PI * i / N));
function sound(mag, x, y, T) {                                         // spectra → samples, windows overlapped and evened out
  const L = (T - 1) * HOP + N, out = new Float64Array(L), w = new Float64Array(L);
  for (let t = 0; t < T; t += 2) {
    const re = new Float64Array(N), im = new Float64Array(N), two = t + 1 < T;
    for (let k = 0; k < BINS; k++) {
      const i = k * T + t, ar = mag[i] * x[i], ai = k && k < N / 2 ? mag[i] * y[i] : 0, br = two ? mag[i + 1] * x[i + 1] : 0, bi = two && k && k < N / 2 ? mag[i + 1] * y[i + 1] : 0;
      re[k] = ar - bi; im[k] = ai + br; if (k && k < N / 2) { re[N - k] = ar + bi; im[N - k] = br - ai; }
    }
    const [p, q] = inverse(re, im), o = t * HOP; for (let i = 0; i < N; i++) { out[o + i] += p[i] / N * hann[i]; w[o + i] += hann[i] ** 2; if (two) { out[o + HOP + i] += q[i] / N * hann[i]; w[o + HOP + i] += hann[i] ** 2; } }
  }
  const e = (N - HOP) / 2, pcm = new Float32Array(L - 2 * e); for (let i = 0; i < pcm.length; i++) pcm[i] = out[e + i] / Math.max(w[e + i], 1e-8); return pcm;
}
async function say(text, who, rate, pitch) {
  let t = [...text.toLowerCase()].filter(c => c in M.symbols && !'_~|'.includes(c)).join('').replace(/\s+/g, ' ').trim(); if (!t) return new Float32Array(4800); if (!/[.!?…]$/.test(t)) t += '.';
  const q = BigInt64Array.from([M.symbols['|'], ...[...t].map(c => M.symbols[c]), M.symbols['~']], BigInt), d = [1, q.length], F = v => new ort.Tensor('float32', new Float32Array(q.length).fill(v), d);
  const { mel } = await ac.run({ sequence: new ort.Tensor('int64', q, d), speaker_ids: new ort.Tensor('int64', BigInt64Array.of(BigInt(M.speakers[who] ?? 38)), [1]), durs_rate: F(rate), pitch_coefs: F(pitch) });
  const r = await vo.run({ mel }); return sound(r.mag.data, r.x.data, r.y.data, mel.dims[2]);
}
function even(p) {                                                     // cut the silence at both ends, bring all speakers to one loudness
  let a = 0, b = p.length, e = 0, n = 0; while (a < b && Math.abs(p[a]) < .006) a++; while (b > a && Math.abs(p[b - 1]) < .006) b--; a = Math.max(0, a - 1400); b = Math.min(p.length, b + 3400);
  const u = p.slice(a, b); let top = 0; for (const v of u) { const m = Math.abs(v); if (m > top) top = m; if (m > .02) { e += v * v; n++; } } const g = Math.min(.15 / Math.sqrt(e / (n || 1) || 1), .94 / (top || 1)); for (let i = 0; i < u.length; i++) u[i] *= g; return u;
}
let queue = [], busy = false;
async function pump() {
  if (busy) return; busy = true;
  while (queue.length) { const m = queue.shift(); try { await loading; const t = performance.now(), pcm = even(await say(m.text, m.who, m.rate || 1, m.pitch || 1)); postMessage({ id: m.id, pcm, ms: Math.round(performance.now() - t) }, [pcm.buffer]); } catch (e) { postMessage({ id: m.id, slip: why(e) }); } await new Promise(r => setTimeout(r)); }
  busy = false;
}
onmessage = ({ data: m }) => {
  if (m.load) (loading ||= load()).then(() => postMessage({ ready: true }), e => { loading = null; postMessage({ fail: why(e) }); });
  else if (m.drop) queue = [];
  else if (m.text) { queue.push(m); pump(); }
};
