import { useEffect, useRef } from "react";
import type { Live, State } from "./live";

/**
 * JARVIS's face: a living piece of adras, the Tajik ikat silk. In real ikat the warp threads are dyed before weaving,
 * so every edge feathers where the threads slip. Here the voice moves the threads: each one is pulled by its own band
 * of the spectrum of whoever is speaking.
 */
const VERT = "attribute vec2 p; void main(){ gl_Position=vec4(p,0.,1.); }";
const FRAG = `
precision highp float;
uniform vec2 res; uniform float unit,dpr,t,run,level,slip,rest,loom; uniform sampler2D spec; uniform vec3 ground;
const vec3 ivory=vec3(1.,.957,.878), saffron=vec3(1.,.714,.118), madder=vec3(.871,.173,.275), emerald=vec3(0.,.588,.463), nil=vec3(.106,.118,.384), sky=vec3(.478,.722,1.);
float h(float n){ return fract(sin(n*127.1+3.7)*43758.5453); }
float vn(float x){ float i=floor(x),f=fract(x); f=f*f*(3.-2.*f); return mix(h(i),h(i+1.),f); }
void main(){
  vec2 px=gl_FragCoord.xy/dpr; vec2 uv=px/res;
  float W=unit; float H=W*1.62; px.x-=res.x*.5; px.x+=W*.5;
  float th=px.x/2.4, i=floor(th);
  float s=texture2D(spec,vec2(abs(uv.x-.5)*1.5+.02,.5)).r;
  float side=sin(i*.047+t*.9);
  float off=(h(i)-.5)*slip+(vn(i*.13)-.5)*slip*1.5+(vn(i*.035+t*.22)-.5)*W*.16;
  off+=side*s*(.35+level)*W*.62+(h(i+9.)-.5)*s*W*.34;
  float bar=fract(t*.42)*1.3-.15, near=exp(-pow((uv.y-bar)*9.,2.))*loom;
  off+=near*W*.34*(h(i+floor(t*.42)*7.)-.5)*2.;
  float col=floor(px.x/W), odd=mod(col,2.);
  float y=(px.y+off+run)/H+odd*.5, row=floor(y);
  vec2 c=vec2(fract(px.x/W),fract(y))*2.-1.;
  float ax=abs(c.x), ay=abs(c.y);
  float lobes=.085*sin(ay*11.+.6)+.03*sin(ay*23.);
  float d=ax*.98+pow(ay,1.18)*.98+lobes;
  float e=(1.-ax)*1.05+(1.-ay)*1.5+.07*sin(ay*17.);
  float k=mod(row+col,3.);
  vec3 back=odd<.5?madder:nil, heart=odd<.5?nil:madder, mid=k<.5?emerald:(k<1.5?saffron:sky);
  vec3 q=back;
  if(d<.95) q=ivory;
  if(d<.87) q=heart;
  if(d<.62) q=ivory;
  if(d<.565) q=mid;
  if(d<.33) q=ivory;
  if(d<.275) q=back;
  if(d<.12) q=saffron;
  if(e<.52) q=ivory;
  if(e<.45) q=odd<.5?saffron:emerald;
  if(e<.2) q=heart;
  float round_=sin(fract(th)*3.14159);
  float sheen=.5+.5*sin(uv.x*2.6+uv.y*3.4-t*.32+(vn(i*.2)-.5)*.7);
  q*=.80+.17*round_+.13*pow(sheen,3.)+(h(i+31.)-.5)*.09;
  q*=.975+.025*sin(px.y*2.1+i*3.14159);
  q+=ivory*near*.16;
  float g=dot(q,vec3(.3,.59,.11));
  q=mix(q,mix(ground,vec3(g),.22),rest);
  gl_FragColor=vec4(q,1.);
}`;

/** How each state feels; the renderer eases between them. slip: thread looseness in px, rest: how far the dye fades. */
const FEEL: Record<State, { slip: number; rest: number; speed: number; loom: number }> = {
  idle: { slip: 26, rest: 0, speed: 5, loom: 0 },
  standby: { slip: 16, rest: 0.62, speed: 1.5, loom: 0 },
  listening: { slip: 40, rest: 0, speed: 7, loom: 0 },
  thinking: { slip: 30, rest: 0.06, speed: 34, loom: 1 },
  speaking: { slip: 34, rest: 0, speed: 12, loom: 0 },
};

function setup(canvas: HTMLCanvasElement) {
  const gl = canvas.getContext("webgl", { alpha: false, antialias: false, powerPreference: "low-power" });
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
  gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer());
  gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), gl.STATIC_DRAW);
  gl.enableVertexAttribArray(0);
  gl.bindAttribLocation(prog, 0, "p");
  gl.vertexAttribPointer(gl.getAttribLocation(prog, "p"), 2, gl.FLOAT, false, 0, 0);
  gl.bindTexture(gl.TEXTURE_2D, gl.createTexture());
  for (const [k, v] of [[gl.TEXTURE_MIN_FILTER, gl.LINEAR], [gl.TEXTURE_MAG_FILTER, gl.LINEAR], [gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE], [gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE]] as const) gl.texParameteri(gl.TEXTURE_2D, k, v);
  const u = (n: string) => gl.getUniformLocation(prog, n);
  return { gl, u: { res: u("res"), unit: u("unit"), dpr: u("dpr"), t: u("t"), run: u("run"), level: u("level"), slip: u("slip"), rest: u("rest"), loom: u("loom"), ground: u("ground") } };
}

const BANDS = 64;

export function Cloth({ live, state, offline, unit = 200 }: { live: Pick<Live, "levels">; state: State; offline: boolean; unit?: number }) {
  const ref = useRef<HTMLCanvasElement>(null);
  const cur = useRef({ state, offline });
  cur.current = { state, offline };

  useEffect(() => {
    const cv = ref.current!, g = setup(cv);
    if (!g) return; // the CSS background shows a still pattern instead
    const { gl, u } = g;
    const calm = matchMedia("(prefers-reduced-motion: reduce)");
    const now0 = performance.now();
    const v = { t: 40, run: 0, level: 0, slip: 60, rest: 1, speed: 4, loom: 0 };
    const bands = new Float32Array(BANDS), bytes = new Uint8Array(BANDS);
    let raf = 0, last = now0;
    const frame = (now: number) => {
      raf = requestAnimationFrame(frame);
      const dt = Math.min(0.05, (now - last) / 1000);
      last = now;
      const w = cv.clientWidth, hgt = cv.clientHeight;
      if (!w || !hgt) return;
      const dpr = Math.min(2, devicePixelRatio || 1), W = Math.round(w * dpr), H = Math.round(hgt * dpr);
      if (cv.width !== W || cv.height !== H) { cv.width = W; cv.height = H; }

      const feel = FEEL[cur.current.state], still = calm.matches ? 0.12 : 1, ease = 1 - Math.exp(-dt * 3.2);
      const heard = cur.current.state === "listening" || cur.current.state === "speaking" ? live.levels() : null;
      v.level += ((heard?.level ?? 0) - v.level) * (1 - Math.exp(-dt * 12));
      v.slip += (feel.slip - v.slip) * ease;
      v.rest += ((cur.current.offline ? 0.82 : feel.rest) - v.rest) * ease;
      v.speed += (feel.speed - v.speed) * ease;
      v.loom += (feel.loom * (calm.matches ? 0.3 : 1) - v.loom) * ease;
      v.t += dt * still;
      v.run += dt * v.speed * still;
      for (let i = 0; i < BANDS; i++) {
        const target = (heard ? heard.spectrum[2 + i]! / 255 : 0) * (calm.matches ? 0.35 : 1);
        bands[i]! += (target - bands[i]!) * (1 - Math.exp(-dt * (target > bands[i]! ? 22 : 7)));
        bytes[i] = bands[i]! * 255;
      }
      gl.texImage2D(gl.TEXTURE_2D, 0, gl.LUMINANCE, BANDS, 1, 0, gl.LUMINANCE, gl.UNSIGNED_BYTE, bytes);
      gl.viewport(0, 0, W, H);
      gl.uniform2f(u.res, w, hgt); gl.uniform1f(u.unit, unit); gl.uniform1f(u.dpr, dpr); gl.uniform1f(u.t, v.t); gl.uniform1f(u.run, v.run); gl.uniform1f(u.level, v.level);
      gl.uniform1f(u.slip, v.slip); gl.uniform1f(u.rest, v.rest); gl.uniform1f(u.loom, v.loom); gl.uniform3f(u.ground, 0.2, 0.21, 0.42);
      gl.drawArrays(gl.TRIANGLES, 0, 3);
    };
    raf = requestAnimationFrame(frame);
    return () => cancelAnimationFrame(raf);
  }, [live, unit]);

  return <canvas ref={ref} aria-hidden />;
}
