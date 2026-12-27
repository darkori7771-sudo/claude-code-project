'use strict';
/* Shared by ear.js and voice.js: loads the models of this folder once, keeps them in the browser, and opens them. */
importScripts('ort.js');
const DB = 'majlis-engine';
const store = (mode, fn) => new Promise((ok, no) => {
  const o = indexedDB.open(DB, 1); o.onupgradeneeded = () => o.result.createObjectStore('f'); o.onerror = o.onblocked = () => no(o.error || Error('blocked'));
  o.onsuccess = () => { const d = o.result, t = d.transaction('f', mode), q = fn(t.objectStore('f')); t.oncomplete = () => { d.close(); ok(q.result); }; t.onerror = t.onabort = () => { d.close(); no(t.error); }; };
});
const CODE = new Uint8Array(256).fill(255); [...'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/'].forEach((c, i) => CODE[c.charCodeAt(0)] = i);
// one file: from the browser's own store, else from the page's folder (models are base64 text and are decoded as they arrive)
async function file(name, size, v, tell) {
  const key = v + '/' + name;
  try { const u = await store('readonly', s => s.get(key)); if (u?.length === size) { tell(size); return u; } } catch {}
  for (let turn = 0; ; turn++) try {
    const r = await fetch(name); if (!r.ok) throw Error(name + ': ' + r.status);
    const out = new Uint8Array(size), rd = r.body.getReader(), raw = !/\.txt$/.test(name); let o = 0, acc = 0, bits = 0;
    for (;;) {
      const { done, value: u } = await rd.read(); if (done) break;
      if (raw) { out.set(u, o); o += u.length; }
      else for (let i = 0; i < u.length; i++) { const c = CODE[u[i]]; if (c === 255) continue; acc = (acc << 6 | c) & 0xffffff; bits += 6; if (bits >= 8) { bits -= 8; out[o++] = acc >> bits & 255; } }
      tell(o);
    }
    if (o !== size) throw Error(name + ': ' + o + ' of ' + size);
    store('readwrite', s => s.put(out, key)).catch(() => {}); return out;
  } catch (e) { if (turn === 2) throw e; tell(0); await new Promise(r => setTimeout(r, 1500 * (turn + 1))); }
}
// opens one part of the engine ('ear' or 'voice'); neighbours in a list of files with the same stem are parts of one model
async function open(part, groups) {
  const M = await (await fetch('engine.json')).json(), L = [M.wasm, ...M[part]], got = L.map(() => 0), all = L.reduce((n, x) => n + x[1], 0); let last = -1;
  const F = await Promise.all(L.map(([n, s], i) => file(n, s, M.v, x => { got[i] = x; const p = Math.floor(got.reduce((a, b) => a + b, 0) / all * 100); if (p !== last) postMessage({ progress: last = p }); })));
  ort.env.wasm.numThreads = 1; ort.env.logLevel = 'error'; ort.env.wasm.wasmPaths = { 'ort-wasm-simd.wasm': URL.createObjectURL(new Blob([F[0]], { type: 'application/wasm' })) };
  const S = [];
  for (const g of groups) {
    const P = g.map(n => F[L.findIndex(x => x[0] === n)]); let b = P[0]; if (P.length > 1) { b = new Uint8Array(P.reduce((n, x) => n + x.length, 0)); let o = 0; for (const x of P) { b.set(x, o); o += x.length; } }
    S.push(await ort.InferenceSession.create(b, { executionProviders: ['wasm'], graphOptimizationLevel: 'all' }));
  }
  return [M, S];
}
const why = e => String(e?.message || e).slice(0, 200);
