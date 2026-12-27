import { useEffect, useRef } from "react";
import type { Live, State } from "./live";

const N = 5200;
const VERT = `
attribute vec3 p; uniform float t, level, spin, spread, size, aspect; varying float glow;
float wave(vec3 q){ return sin(q.x*3.1+t*1.3)*sin(q.y*2.7-t*1.1)*sin(q.z*3.4+t*.9)+.5*sin(q.x*6.3-t*2.1+q.y*5.)*sin(q.z*7.1+t*1.7); }
void main(){
  float a=t*.12+spin; mat3 r=mat3(cos(a),0.,sin(a),0.,1.,0.,-sin(a),0.,cos(a));
  float w=wave(p); vec3 q=r*(p*(1.+w*(.05+level*.38)+spread));
  q.yz=mat2(.94,-.34,.34,.94)*q.yz;
  float z=q.z*.5+.5; float k=.62/(1.55-q.z*.35);
  gl_Position=vec4(q.x*k*1.5/aspect,q.y*k*1.5,0.,1.);
  gl_PointSize=size*(.7+z*1.7+level*1.4);
  glow=(.14+z*.86)*(.55+max(w,0.)*.9+level*.7);
}`;
const FRAG = `
precision mediump float; varying float glow; uniform vec3 tint; uniform float dim;
void main(){ float d=length(gl_PointCoord-.5); float a=smoothstep(.5,.05,d); gl_FragColor=vec4(mix(tint,vec3(.93,1.,1.),clamp(glow-.75,0.,.8)),1.)*a*glow*dim; }`;

/** Look of each state; the renderer eases between them. */
const LOOK: Record<State, { dim: number; spread: number; speed: number; spin: number }> = {
  idle: { dim: 0.86, spread: 0, speed: 0.55, spin: 0 },
  standby: { dim: 0.6, spread: -0.06, speed: 0.35, spin: 0 },
  listening: { dim: 0.95, spread: 0.04, speed: 0.8, spin: 0 },
  thinking: { dim: 0.85, spread: -0.12, speed: 2.1, spin: 1.7 },
  speaking: { dim: 1, spread: 0, speed: 1, spin: 0.15 },
};

function setupGl(canvas: HTMLCanvasElement) {
  const gl = canvas.getContext("webgl", { alpha: true, premultipliedAlpha: true, antialias: false });
  if (!gl) return null;
  const prog = gl.createProgram()!;
  for (const [type, src] of [[gl.VERTEX_SHADER, VERT], [gl.FRAGMENT_SHADER, FRAG]] as const) {
    const s = gl.createShader(type)!;
    gl.shaderSource(s, src);
    gl.compileShader(s);
    if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) { console.error(gl.getShaderInfoLog(s)); return null; }
    gl.attachShader(prog, s);
  }
  gl.linkProgram(prog);
  gl.useProgram(prog);
  const pts = new Float32Array(N * 3);
  for (let i = 0; i < N; i++) { // even points on a sphere
    const y = 1 - (2 * (i + 0.5)) / N, r = Math.sqrt(1 - y * y), a = i * 2.399963;
    pts.set([Math.cos(a) * r, y, Math.sin(a) * r], i * 3);
  }
  gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer());
  gl.bufferData(gl.ARRAY_BUFFER, pts, gl.STATIC_DRAW);
  const loc = gl.getAttribLocation(prog, "p");
  gl.enableVertexAttribArray(loc);
  gl.vertexAttribPointer(loc, 3, gl.FLOAT, false, 0, 0);
  gl.enable(gl.BLEND);
  gl.blendFunc(gl.ONE, gl.ONE);
  const u = (n: string) => gl.getUniformLocation(prog, n);
  return { gl, u: { t: u("t"), level: u("level"), spin: u("spin"), spread: u("spread"), size: u("size"), aspect: u("aspect"), tint: u("tint"), dim: u("dim") } };
}

export function Orb({ live, state, offline }: { live: Live; state: State; offline: boolean }) {
  const glRef = useRef<HTMLCanvasElement>(null), hudRef = useRef<HTMLCanvasElement>(null);
  const cur = useRef({ state, offline });
  cur.current = { state, offline };

  useEffect(() => {
    const cv = glRef.current!, hud = hudRef.current!, ctx = hud.getContext("2d")!;
    const g = setupGl(cv);
    const calm = matchMedia("(prefers-reduced-motion: reduce)");
    const v = { t: 0, level: 0, spin: 0, dim: 0, spread: 0, speed: 0.5, spinV: 0, ring: 0 };
    const bars = new Float32Array(72);
    let raf = 0, last = performance.now();

    const frame = (now: number) => {
      raf = requestAnimationFrame(frame);
      const dt = Math.min(0.05, (now - last) / 1000);
      last = now;
      const rect = hud.getBoundingClientRect();
      if (!rect.width) return;
      const dpr = Math.min(2, devicePixelRatio || 1), w = Math.round(rect.width * dpr), h = Math.round(rect.height * dpr);
      for (const c of [cv, hud]) if (c.width !== w || c.height !== h) { c.width = w; c.height = h; }

      const { state: st, offline: off } = cur.current;
      const look = LOOK[st], motion = calm.matches ? 0.15 : 1;
      const a = st === "listening" || st === "speaking" ? live.levels() : null;
      const ease = 1 - Math.exp(-dt * 5);
      v.level += ((a?.level ?? 0) - v.level) * (1 - Math.exp(-dt * 14));
      v.dim += ((off ? 0.22 : look.dim) - v.dim) * ease;
      v.spread += (look.spread - v.spread) * ease;
      v.speed += (look.speed - v.speed) * ease;
      v.spinV += (look.spin - v.spinV) * ease;
      v.t += dt * v.speed * motion;
      v.spin += dt * v.spinV * motion;
      v.ring += dt * (0.12 + v.spinV * 0.5) * motion;

      if (g) {
        const { gl, u } = g;
        gl.viewport(0, 0, w, h);
        gl.clearColor(0, 0, 0, 0);
        gl.clear(gl.COLOR_BUFFER_BIT);
        const m = Math.min(w, h);
        gl.uniform1f(u.t, v.t); gl.uniform1f(u.level, v.level); gl.uniform1f(u.spin, v.spin); gl.uniform1f(u.spread, v.spread);
        gl.uniform1f(u.size, m > 330 ? Math.max(1.5, m / 300) : Math.max(0.7, m / 260)); gl.uniform1f(u.aspect, w / h); gl.uniform1f(u.dim, v.dim * 0.62);
        gl.uniform3f(u.tint, 0.2, 0.72, 0.98);
        gl.drawArrays(gl.POINTS, 0, N);
      }

      // Instrument rings: a scale, two arcs and the live spectrum.
      ctx.clearRect(0, 0, w, h);
      const R = Math.min(w, h) / 2, cx = w / 2, cy = h / 2;
      const arc = (r: number, from: number, len: number, width: number, alpha: number) => {
        ctx.beginPath(); ctx.arc(cx, cy, r, from, from + len); ctx.lineWidth = width * dpr; ctx.strokeStyle = `rgba(110,214,255,${alpha * v.dim})`; ctx.stroke();
      };
      arc(R * 0.86, 0, Math.PI * 2, 0.7, 0.22);
      arc(R * 0.86, v.ring, 0.9, 2.2, 0.85);
      arc(R * 0.86, v.ring + 3.3, 0.45, 2.2, 0.55);
      arc(R * 0.965, -v.ring * 0.7, 1.7, 1, 0.45);
      arc(R * 0.965, -v.ring * 0.7 + 2.6, 0.7, 1, 0.3);
      ctx.lineWidth = dpr;
      for (let i = 0; i < 120; i++) {
        const an = (i / 120) * Math.PI * 2 + v.ring * 0.25, long = i % 10 === 0;
        ctx.strokeStyle = `rgba(110,214,255,${(long ? 0.6 : 0.24) * v.dim})`;
        ctx.beginPath();
        ctx.moveTo(cx + Math.cos(an) * R * 0.9, cy + Math.sin(an) * R * 0.9);
        ctx.lineTo(cx + Math.cos(an) * R * (long ? 0.935 : 0.915), cy + Math.sin(an) * R * (long ? 0.935 : 0.915));
        ctx.stroke();
      }
      ctx.lineCap = "round";
      ctx.lineWidth = Math.max(1.5 * dpr, R * 0.012);
      for (let i = 0; i < 72; i++) { // mirrored, so the ring is symmetrical
        const bin = 2 + Math.floor((i < 36 ? i : 71 - i) * 1.4);
        bars[i]! += ((a ? a.spectrum[bin]! / 255 : 0) - bars[i]!) * (1 - Math.exp(-dt * 18));
        if (bars[i]! < 0.03) continue;
        const an = (i / 72) * Math.PI * 2 - Math.PI / 2 + Math.PI / 72, r0 = R * 0.7, r1 = r0 + bars[i]! * R * 0.13;
        ctx.strokeStyle = `rgba(150,230,255,${0.25 + bars[i]! * 0.7})`;
        ctx.beginPath(); ctx.moveTo(cx + Math.cos(an) * r0, cy + Math.sin(an) * r0); ctx.lineTo(cx + Math.cos(an) * r1, cy + Math.sin(an) * r1); ctx.stroke();
      }
    };
    raf = requestAnimationFrame(frame);
    return () => cancelAnimationFrame(raf);
  }, [live]);

  return <><canvas ref={glRef} aria-hidden /><canvas ref={hudRef} aria-hidden /></>;
}
