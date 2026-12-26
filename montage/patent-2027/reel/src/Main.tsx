import React from "react";
import {AbsoluteFill, Img, staticFile, useCurrentFrame} from "remotion";
import subs from "./subs.json";
import {C, eo, lerp, p, pop, width, whip} from "./lib";
import {S1, S1Back, S2, S3, S3b, S4} from "./S1to4";
import {End, S5, S6, S7, S8, S9} from "./S5to9";

type W = {t: string; s: number; e: number; k: number; d: number}; type G = {w: W[]; s: number; e: number; x: number};
const SIZE = 66, MAXW = 836;
/** word-by-word highlighted subtitles: the whole phrase is on screen, the spoken word turns yellow */
const Subs: React.FC<{f: number}> = ({f}) => {
  const g = (subs as G[]).find((q) => f >= q.s && f < q.x); if (!g || (f >= 211 && g.s < 200)) return null;
  const fz = (w: W) => (w.d ? 1.2 : w.k ? 1.1 : 1); const ww = (w: W, s: number) => width(w.t, s * fz(w), w.k || w.d ? 900 : 800); const sp = 0.31;
  const wid = (a: W[], s: number) => a.reduce((k, w) => k + ww(w, s), 0) + (a.length - 1) * sp * s;
  let lines: W[][] = [g.w]; if (wid(g.w, SIZE) > MAXW && g.w.length > 1) {let best = 1e9; for (let i = 1; i < g.w.length; i++) {const a = wid(g.w.slice(0, i), SIZE), b = wid(g.w.slice(i), SIZE), m = Math.max(a, b); if (m < best) {best = m; lines = [g.w.slice(0, i), g.w.slice(i)];}}}
  const size = Math.max(54, Math.min(SIZE, (SIZE * MAXW) / Math.max(...lines.map((l) => wid(l, SIZE))))); const t = p(f, g.s, g.s + 4), o = 1 - p(f, g.x - 2, g.x); const wp = whip(f);
  return <div style={{position: "absolute", left: 0, right: 0, top: 1400, translate: `${wp.x * 0.25}px calc(-50% + ${(1 - eo(t)) * 20}px)`, opacity: Math.min(t + 0.15, 1) * (g.x - g.e > 3 ? o : 1), scale: String(lerp(0.96, 1, eo(t))), filter: t < 1 ? `blur(${(1 - t) * 5}px)` : undefined}}>
    {lines.map((l, i) => <div key={i} style={{display: "flex", justifyContent: "center", alignItems: "baseline", gap: sp * size, height: size * 1.24}}>{l.map((w, j) => {const nx = l[j + 1] ?? lines[i + 1]?.[0]; const end = nx ? nx.s : g.x; const on = f >= w.s && f < end; const past = f >= end; const y = on || (w.k && past); const b = on ? 1 + 0.055 * Math.sin(Math.PI * Math.min(1, (f - w.s) / 7)) : 1;
      return <span key={j} style={{fontFamily: "NS", fontWeight: w.k || w.d ? 900 : 800, fontSize: size * fz(w), lineHeight: 1, color: y ? C.gold : "#fff", whiteSpace: "nowrap", display: "inline-block", scale: String(b), textShadow: "0 4px 18px rgba(0,0,0,.78), 0 1px 5px rgba(0,0,0,.7), 0 0 34px rgba(0,0,0,.4)"}}>{w.t}</span>;})}</div>)}
  </div>;
};

export const Main: React.FC = () => {
  const f = useCurrentFrame(); const n = String(f).padStart(5, "0");
  return <AbsoluteFill style={{background: C.ink, overflow: "hidden"}}>
    <Img src={staticFile(`base/${n}.jpg`)} style={{position: "absolute", width: 1080, height: 1920}} />
    <S1Back f={f} />{f < 211 && <Img src={staticFile(`fg/${n}.webp`)} style={{position: "absolute", width: 1080, height: 1920}} />}
    <S1 f={f} /><S2 f={f} /><S3 f={f} /><S3b f={f} /><S4 f={f} /><S5 f={f} /><S6 f={f} /><S7 f={f} /><S8 f={f} /><S9 f={f} />
    <Subs f={f} /><End f={f} />
  </AbsoluteFill>;
};
