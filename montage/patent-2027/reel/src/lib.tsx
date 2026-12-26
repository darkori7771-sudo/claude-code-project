import React from "react";
import {Img, staticFile, delayRender, continueRender} from "remotion";
import meta from "./meta.json";

export const C = {ink: "#111318", white: "#FFFFFF", gold: "#FFC928", green: "#22C782", red: "#FF4141"};
export const cl = (t: number) => Math.max(0, Math.min(1, t));
export const lerp = (a: number, b: number, t: number) => a + (b - a) * t;
export const p = (f: number, a: number, b: number) => cl((f - a) / (b - a));
export const eo = (t: number) => 1 - Math.pow(1 - cl(t), 3);
export const eo5 = (t: number) => 1 - Math.pow(1 - cl(t), 5);
export const ei = (t: number) => Math.pow(cl(t), 3);
export const sm = (t: number) => {const x = cl(t); return x * x * (3 - 2 * x);};
/** spring-like scale 85% -> 105% -> 100% */
export const pop = (f: number, s: number, d = 13) => {const t = cl((f - s) / d); return t < 0.48 ? lerp(0.85, 1.05, eo(t / 0.48)) : lerp(1.05, 1, sm((t - 0.48) / 0.52));};
/** opacity window with fast in / fast out */
export const vis = (f: number, a: number, b: number, i = 5, o = 6) => cl((f - a) / i) * cl((b - f) / o);
export const rnd = (n: number) => {const x = Math.sin(n * 127.1 + 311.7) * 43758.5453; return x - Math.floor(x);};

/** travelling transitions: the graphics move together with the camera whip */
const W: [number, "x" | "y", number, number, number][] = [[211, "x", 980, 5, 8], [859, "y", -1200, 5, 8], [1280, "x", -980, 5, 8], [2068, "x", 760, 4, 7]];
export const whip = (f: number): {x: number; y: number; b: number} => {
  for (const [c, ax, d, no, ni] of W) {
    let v: number | null = null;
    if (f >= c - no && f < c) v = d * ei((f - (c - no)) / no);
    else if (f >= c && f < c + ni) v = -d * (1 - eo5((f - c) / ni));
    if (v !== null) return ax === "x" ? {x: -v, y: 0, b: Math.min(18, Math.abs(v) / 22)} : {x: 0, y: -v, b: Math.min(18, Math.abs(v) / 22)};
  }
  return {x: 0, y: 0, b: 0};
};

const FONTS: [string, number][] = [["Medium", 500], ["SemiBold", 600], ["Bold", 700], ["ExtraBold", 800], ["Black", 900]];
if (typeof document !== "undefined") {
  const h = delayRender("fonts");
  Promise.all(FONTS.map(([n, w]) => {const f = new FontFace("NS", `url(${staticFile(`fonts/NotoSans-${n}.ttf`)})`, {weight: String(w)}); return f.load().then((x) => {(document.fonts as unknown as {add: (q: FontFace) => void}).add(x);});})).then(() => continueRender(h));
}
let ctx: CanvasRenderingContext2D | null = null;
export const width = (t: string, size: number, w: number, ls = 0) => {
  if (!ctx) ctx = document.createElement("canvas").getContext("2d");
  ctx!.font = `${w} 100px NS`; return (ctx!.measureText(t).width * size) / 100 + ls * t.length;
};
export const fit = (t: string, w: number, max: number, maxW: number, ls = 0) => {const k = width(t, max, w, ls); return k > maxW ? (max * maxW) / k : max;};

export const Txt: React.FC<{x: number; y: number; size: number; w?: number; c?: string; a?: "l" | "c" | "r"; ls?: number; sh?: boolean; style?: React.CSSProperties; children: React.ReactNode}> = ({x, y, size, w = 900, c = C.white, a = "c", ls = -0.01, sh = true, style, children}) => (
  <div style={{position: "absolute", left: x, top: y, fontFamily: "NS", fontWeight: w, fontSize: size, color: c, lineHeight: 1.06, letterSpacing: `${ls}em`, whiteSpace: "nowrap", translate: `${a === "c" ? "-50%" : a === "r" ? "-100%" : "0"} -50%`, textShadow: sh ? "0 6px 26px rgba(0,0,0,.45), 0 2px 6px rgba(0,0,0,.35)" : "none", ...style}}>{children}</div>
);
export const goldText: React.CSSProperties = {background: "linear-gradient(180deg,#FFF0B5 4%,#FFD24A 38%,#FFC01A 58%,#D98E00 98%)", WebkitBackgroundClip: "text", backgroundClip: "text", color: "transparent", textShadow: "none", filter: "drop-shadow(0 10px 22px rgba(0,0,0,.5))"};
export const greenText: React.CSSProperties = {background: "linear-gradient(180deg,#9DFFD6 6%,#35E09A 48%,#12A267 98%)", WebkitBackgroundClip: "text", backgroundClip: "text", color: "transparent", textShadow: "none", filter: "drop-shadow(0 10px 22px rgba(0,0,0,.5))"};

export const Glass: React.FC<{x: number; y: number; w: number; h: number; r?: number; t?: number; edge?: string; blur?: number; flat?: boolean; style?: React.CSSProperties; children?: React.ReactNode}> = ({x, y, w, h, r = 40, t = 0.56, edge = "rgba(255,255,255,.16)", blur = 24, flat = false, style, children}) => (
  <div style={{position: "absolute", left: x, top: y, width: w, height: h, borderRadius: r, background: `linear-gradient(150deg, rgba(58,64,80,${t}) 0%, rgba(24,27,35,${Math.min(1, t + 0.14)}) 46%, rgba(17,19,24,${Math.min(1, t + 0.2)}) 100%)`, backdropFilter: flat ? undefined : `blur(${blur}px) saturate(1.3)`, boxShadow: `0 34px 80px rgba(0,0,0,.48), 0 8px 22px rgba(0,0,0,.28), inset 0 2px 0 rgba(255,255,255,.26), inset 0 0 0 2px ${edge}`, ...style}}>{children}</div>
);

type M = {n: number; w: number; h: number; box: number[]};
const META = meta as Record<string, M>;
/** pre-rendered 3D sequence; (cx,cy) and `h` refer to the object in its final pose */
export const Seq: React.FC<{name: string; i?: number; cx: number; cy: number; h: number; sh?: number; style?: React.CSSProperties}> = ({name, i = 0, cx, cy, h, sh = 1, style}) => {
  const m = META[name]; if (!m) return null; const [x0, y0, x1, y1] = m.box; const k = h / ((y1 - y0) * m.h); const n = Math.max(0, Math.min(m.n - 1, Math.round(i)));
  const ox = ((x0 + x1) / 2) * 100, oy = ((y0 + y1) / 2) * 100;
  return <Img src={staticFile(`r/${name}/${n}.webp`)} style={{position: "absolute", left: cx - ((x0 + x1) / 2) * m.w * k, top: cy - ((y0 + y1) / 2) * m.h * k, width: m.w * k, height: m.h * k, transformOrigin: `${ox}% ${oy}%`, filter: sh ? `drop-shadow(0 ${26 * sh}px ${30 * sh}px rgba(0,0,0,${0.46 * Math.min(1, sh)}))` : undefined, ...style}} />;
};
export const Check: React.FC<{x: number; y: number; s: number; f: number; at: number}> = ({x, y, s, f, at}) => f < at ? null : <Seq name="check" cx={x} cy={y} h={s} sh={0.5} style={{scale: String(pop(f, at, 12) * lerp(0.4, 1, eo(p(f, at, at + 5)))), opacity: p(f, at, at + 3), rotate: `${lerp(-28, 0, eo(p(f, at, at + 9)))}deg`}} />;
/** diagonal light sweep over a rounded card */
export const Shine: React.FC<{f: number; at: number; d?: number; r?: number; o?: number}> = ({f, at, d = 20, r = 40, o = 0.5}) => {
  const t = (f - at) / d; if (t <= 0 || t >= 1) return null;
  return <div style={{position: "absolute", inset: 0, borderRadius: r, overflow: "hidden"}}><div style={{position: "absolute", top: "-40%", height: "180%", width: "26%", left: `${lerp(-45, 130, sm(t))}%`, rotate: "18deg", background: `linear-gradient(90deg, transparent, rgba(255,255,255,${o}), transparent)`, filter: "blur(6px)"}} /></div>;
};
export const Dots: React.FC<{f: number; at: number; cx: number; cy: number; n?: number; r?: number; d?: number; c?: string[]; seed?: number}> = ({f, at, cx, cy, n = 34, r = 480, d = 34, c = [C.gold, "#FFE9A6", "#FFFFFF"], seed = 1}) => {
  const t = (f - at) / d; if (t < 0 || t > 1) return null;
  return <>{Array.from({length: n}, (_, i) => {const a = rnd(i + seed * 91) * Math.PI * 2, q = (0.35 + 0.65 * rnd(i * 3 + seed)) * r * eo(t), s = 4 + 9 * rnd(i * 7 + seed); return <div key={i} style={{position: "absolute", left: cx + Math.cos(a) * q * 1.15, top: cy + Math.sin(a) * q * 0.62 + 46 * t * t, width: s, height: s, borderRadius: "50%", background: c[i % c.length], opacity: Math.pow(1 - t, 1.3) * 0.95, boxShadow: `0 0 ${s * 1.8}px ${c[0]}`}} />;})}</>;
};
export const Marker: React.FC<{t: number; children: React.ReactNode}> = ({t, children}) => <span style={{backgroundImage: "linear-gradient(100deg, rgba(255,201,40,.0) 0%, rgba(255,201,40,.92) 2%, rgba(255,201,40,.78) 98%, rgba(255,201,40,.0) 100%)", backgroundRepeat: "no-repeat", backgroundSize: `${cl(t) * 100}% 82%`, backgroundPosition: "0 62%", borderRadius: 8, padding: "0 6px", margin: "0 -6px"}}>{children}</span>;
export const type = (s: string, f: number, a: number, d: number) => s.slice(0, Math.round(cl((f - a) / d) * s.length));
