'use strict';
/* Tajik speech to text inside the page: the sound never leaves this computer.
   Models: Vosk Tajik 0.63 (Alpha Cephei, Apache-2.0) and Silero VAD (MIT), see LICENSES.txt.
   In:  {load} | {port, rate}: a port that brings Float32Array pieces of 512 samples | {talk: agents are speaking} | {off} | {id, pcm}: one recording, 16 kHz
   Out: {progress} {ready} {fail} | {level, p} | {start} {part} {final, sec, ms} {none} | {id, text, ms} */
importScripts('core.js');
let enc, dec, joi, vad, tok, loading;
const T64 = (a, d) => new ort.Tensor('int64', BigInt64Array.from(a, BigInt), d), F32 = (a, d) => new ort.Tensor('float32', a, d);
async function load() {
  const [M, S] = await open('ear', [['ear-1.txt', 'ear-2.txt'], ['ear-dec.txt'], ['ear-join.txt'], ['vad.txt']]); [enc, dec, joi, vad] = S; tok = M.tokens;
  await hear(new Float32Array(8000)); await voiced(new Float32Array(512));             // the first run prepares the machine code
}

/* 80 log-mel bands: the same numbers the model was trained on (Kaldi fbank, edges not cut) */
const N = 512, W = 400, H = 160, B = 80;
const win = Float64Array.from({ length: W }, (_, i) => Math.pow(.5 - .5 * Math.cos(2 * Math.PI * i / (W - 1)), .85)), mel = f => 1127 * Math.log(1 + f / 700);
const bank = (() => { const lo = mel(20), d = (mel(7600) - lo) / (B + 1), out = []; for (let b = 0; b < B; b++) { const l = lo + b * d, c = l + d, r = c + d, w = []; let s = -1; for (let i = 0; i < N / 2; i++) { const m = mel(i * 16000 / N); if (m > l && m < r) { if (s < 0) s = i; w.push(m <= c ? (m - l) / d : (r - m) / d); } } out.push([s, w]); } return out; })();
const cos = Float64Array.from({ length: N / 2 }, (_, i) => Math.cos(2 * Math.PI * i / N)), sin = Float64Array.from({ length: N / 2 }, (_, i) => Math.sin(2 * Math.PI * i / N)), rev = Uint16Array.from({ length: N }, (_, i) => { let r = 0; for (let b = 0; b < 9; b++) r |= (i >> b & 1) << 8 - b; return r; });
function fbank(x) {
  const n = x.length, T = Math.floor((n + H / 2) / H), out = new Float32Array(T * B), f = new Float64Array(W), re = new Float64Array(N), im = new Float64Array(N);
  for (let t = 0; t < T; t++) {
    const s0 = H * t + H / 2 - W / 2; let mean = 0;
    for (let i = 0; i < W; i++) { let s = s0 + i; while (s < 0 || s >= n) s = s < 0 ? -s - 1 : 2 * n - 1 - s; mean += f[i] = x[s]; }
    mean /= W; for (let i = 0; i < W; i++) f[i] -= mean; for (let i = W - 1; i > 0; i--) f[i] -= .97 * f[i - 1]; f[0] -= .97 * f[0];
    re.fill(0); im.fill(0); for (let i = 0; i < W; i++) re[rev[i]] = f[i] * win[i];
    for (let L = 2; L <= N; L <<= 1) { const h = L >> 1, st = N / L; for (let i = 0; i < N; i += L) for (let j = 0, k = 0; j < h; j++, k += st) { const a = i + j, b = a + h, tr = re[b] * cos[k] + im[b] * sin[k], ti = im[b] * cos[k] - re[b] * sin[k]; re[b] = re[a] - tr; im[b] = im[a] - ti; re[a] += tr; im[a] += ti; } }
    for (let b = 0; b < B; b++) { const [s, w] = bank[b]; let e = 0; for (let i = 0; i < w.length; i++) { const k = s + i; e += w[i] * (re[k] * re[k] + im[k] * im[k]); } out[t * B + b] = Math.log(Math.max(e, 1.1920929e-7)); }
  }
  return [out, T];
}
async function hear(pcm) {
  const [f, T] = fbank(pcm); if (T < 9) return ''; const r = await enc.run({ x: F32(f, [1, T, B]), x_lens: T64([T], [1]) }), E = r.encoder_out.data, D = r.encoder_out.dims[2], L = Number(r.encoder_out_lens.data[0]), y = [0, 0];
  let d = (await dec.run({ y: T64(y, [1, 2]) })).decoder_out;
  for (let t = 0; t < L; t++) {
    const l = (await joi.run({ encoder_out: F32(E.slice(t * D, t * D + D), [1, D]), decoder_out: d })).logit.data; let k = 0; for (let i = 1; i < l.length; i++) if (l[i] > l[k]) k = i;
    if (k > 0 && k !== 4) { y.push(k); d = (await dec.run({ y: T64(y.slice(-2), [1, 2]) })).decoder_out; }
  }
  return y.slice(2).filter(k => k > 4).map(k => tok[k]).join('').replace(/▁/g, ' ').trim();
}

/* is this piece of 32 ms speech? */
let st = new Float32Array(256), tail = new Float32Array(64);
async function voiced(x) { const u = new Float32Array(576); u.set(tail); u.set(x, 64); tail = x.slice(-64); const r = await vad.run({ input: F32(u, [1, 576]), state: F32(st, [2, 1, 128]), sr: new ort.Tensor('int64', BigInt64Array.of(16000n), []) }); st = r.stateN.data.slice(); return r.output.data[0]; }

/* browsers that cannot open the microphone at 16 kHz bring another rate */
function resampler(rate) {
  if (rate === 16000) return x => [x]; const q = rate / 16000, h = Math.ceil(12 * q); let buf = new Float32Array(h), pos = h, left = [];
  return x => {
    const b = new Float32Array(buf.length + x.length); b.set(buf); b.set(x, buf.length); const out = left;
    for (; pos + h < b.length; pos += q) { const c = Math.floor(pos); let s = 0; for (let i = c - h + 1; i <= c + h; i++) { const d = i - pos, z = d / q, w = .5 + .5 * Math.cos(Math.PI * d / (h + 1)); s += b[i] * w * (Math.abs(z) < 1e-9 ? 1 : Math.sin(Math.PI * z) / (Math.PI * z)); } out.push(s / q); }
    const cut = Math.max(0, Math.floor(pos) - h); buf = b.slice(cut); pos -= cut; const P = []; while (out.length >= 512) P.push(Float32Array.from(out.splice(0, 512))); left = out; return P;
  };
}

/* the stream: silence → speech → 0.7 s of silence → words */
const PRE = 12, END = 22, HALF = 10, MOST = 28 * 31;                   // in pieces of 32 ms
let feed = null, box = [], busy = false, talk = false, s = null, pre = [], hits = 0, lv = 0, lvN = 0;
const join = L => { const u = new Float32Array(L.length * 512); L.forEach((x, i) => u.set(x, i * 512)); return u; };
async function words(L) { const t = performance.now(), text = await hear(join(L)); return [text, Math.round(performance.now() - t)]; }
async function piece(x) {
  let e = 0; for (const v of x) e += v * v; const p = await voiced(x); lv = Math.max(lv, Math.sqrt(e / 512)); if (++lvN === 3) { postMessage({ level: lv, p }); lv = lvN = 0; }
  if (!s) {
    pre.push(x); if (pre.length > PRE) pre.shift(); hits = p > (talk ? .8 : .5) ? hits + 1 : 0;
    if (hits >= (talk ? 6 : 3)) { s = { L: pre, voice: hits, quiet: 0, done: 0, text: '', ms: 0 }; pre = []; hits = 0; postMessage({ start: true }); }
    return;
  }
  s.L.push(x); if (p > .35) { s.quiet = 0; s.voice++; } else s.quiet++;
  if (s.quiet >= END || s.L.length >= MOST) {
    const c = s; s = null; if (c.voice < 6) { postMessage({ none: true }); return; }
    if (c.doneAt !== c.L.length - (END - HALF) || c.L.length >= MOST) [c.text, c.ms] = await words(c.L.slice(0, c.L.length - c.quiet + Math.min(c.quiet, HALF)));
    postMessage(c.text ? { final: c.text, sec: +(c.L.length * .032).toFixed(1), ms: c.ms } : { none: true });
  } else if (s.quiet === HALF || !s.quiet && box.length < 8 && s.L.length - s.done > Math.max(34, s.ms / 32 * 4)) {        // what has been said so far; after a short pause it is usually already the answer
    const c = s; c.done = c.L.length; [c.text, c.ms] = await words(c.L); c.doneAt = c.done; if (c.text) postMessage({ part: c.text });
  }
}
async function pump() { if (busy) return; busy = true; while (box.length) { const x = box.shift(); try { if (feed) await piece(x); } catch (e) { s = null; postMessage({ slip: why(e) }); } } busy = false; }

let line = Promise.resolve();
onmessage = ({ data: m }) => {
  if (m.load) (loading ||= load()).then(() => postMessage({ ready: true }), e => { loading = null; postMessage({ fail: why(e) }); });
  else if (m.port) { feed?.port.close(); const f = feed = { port: m.port, to: resampler(m.rate) }; box = []; s = null; pre = []; hits = 0; st.fill(0); m.port.onmessage = ({ data }) => { if (feed !== f || !vad) return; box.push(...f.to(data)); pump(); }; }
  else if ('talk' in m) talk = m.talk;
  else if (m.off) { feed?.port.close(); feed = null; box = []; s = null; }
  else if (m.pcm) line = line.then(async () => { try { await loading; const t = performance.now(), text = await hear(m.pcm); postMessage({ id: m.id, text, ms: Math.round(performance.now() - t) }); } catch (e) { postMessage({ id: m.id, text: '', slip: why(e) }); } });
};
