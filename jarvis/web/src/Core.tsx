import { useEffect, useRef } from "react";
import * as THREE from "three";
import { EffectComposer } from "three/examples/jsm/postprocessing/EffectComposer.js";
import { OutputPass } from "three/examples/jsm/postprocessing/OutputPass.js";
import { RenderPass } from "three/examples/jsm/postprocessing/RenderPass.js";
import { UnrealBloomPass } from "three/examples/jsm/postprocessing/UnrealBloomPass.js";
import type { Live, State } from "./live";

/**
 * JARVIS as a hologram in the room: a golden mind built from hundreds of moving arcs, inside ice-blue instruments.
 * Gold is JARVIS. When the owner speaks the core turns to ice and follows their voice; when JARVIS speaks it burns gold.
 */
export interface Place { cx: number; cy: number; size: number }

const BANDS = 16;
const NOISE = `float h1(float n){ return fract(sin(n*127.1)*43758.5453); }`;

const ARC_VERT = `
attribute float aT, aSide; attribute vec3 aAxis, aRef; attribute vec4 aShape; attribute vec4 aMisc; attribute float aTint;
uniform float uTime, uSpin, uBoot, uLevel, uTight, uSpec[${BANDS}];
varying float vT, vGlow, vDepth, vTint, vDash, vEdge;
void main(){
  float radius=aShape.x, span=aShape.y*mix(.05,1.,smoothstep(aMisc.x*.5,aMisc.x*.5+.5,uBoot)), width=aShape.z, speed=aShape.w;
  float ang=aT*span+uSpin*speed+aMisc.x*6.2831;
  vec3 dir=aRef*cos(ang)+cross(aAxis,aRef)*sin(ang);
  float s=uSpec[int(aMisc.y)];
  float wave=.5+.5*sin(ang*3.+aMisc.x*40.+uTime*2.);
  float r=radius*(1.-uTight*.16*(.6+.4*sin(uTime*7.+aMisc.x*30.)))*(1.+s*wave*.42+uLevel*.07);
  r*=mix(1.9,1.,smoothstep(0.,.9,uBoot));
  vec3 pos=dir*r*cos(aMisc.w)+aAxis*r*sin(aMisc.w)+aAxis*aSide*width*(1.+s*.35);
  vec4 mv=modelViewMatrix*vec4(pos,1.);
  gl_Position=projectionMatrix*mv;
  vDepth=(normalMatrix*normalize(pos)).z; vT=aT; vGlow=.5+s*.75+uLevel*.12; vTint=aTint; vDash=aMisc.z; vEdge=aSide;
}`;
const ARC_FRAG = `
uniform float uTime, uWho, uDim, uBoot; varying float vT, vGlow, vDepth, vTint, vDash, vEdge;
${NOISE}
void main(){
  float cell=floor(vT*abs(vDash)+uTime*.6*sign(vDash)), on=vDash==0.?1.:step(.34,h1(cell+floor(abs(vDash))));
  float ends=smoothstep(0.,.05,vT)*smoothstep(1.,.95,vT);
  vec3 gold=vec3(1.,.56,.14), ice=vec3(.30,.74,1.);
  vec3 c=mix(gold,ice,max(vTint,uWho*.92));
  c=mix(c,vec3(1.,.95,.86),clamp((vGlow-.8)*.7,0.,.4));
  float facing=mix(.16,1.,smoothstep(-.9,.9,vDepth));
  gl_FragColor=vec4(c*vGlow*.82*facing*on*ends*uDim*smoothstep(0.,.35,uBoot),1.);
}`;

const DUST_VERT = `
attribute vec4 aSeed; uniform float uTime, uSpin, uLevel, uSize, uBoot; varying float vA;
void main(){ float a=uSpin*(.1+aSeed.w*.2); mat2 m=mat2(cos(a),-sin(a),sin(a),cos(a)); vec3 p=position; p.xz=m*p.xz; p*=mix(3.,1.,smoothstep(0.,1.,uBoot))*(1.+uLevel*.12*sin(uTime*9.+aSeed.x*20.));
  vec4 mv=modelViewMatrix*vec4(p,1.); gl_Position=projectionMatrix*mv; gl_PointSize=uSize*(.5+aSeed.y)*(6./-mv.z); vA=(.25+.75*step(.5,fract(uTime*(.15+aSeed.z*.4)+aSeed.x)))*uBoot; }`;
const DUST_FRAG = `uniform vec3 uColor; uniform float uDim; varying float vA; void main(){ vec2 q=abs(gl_PointCoord-.5); if(max(q.x,q.y)>.42) discard; gl_FragColor=vec4(uColor*vA*uDim,1.); }`;

const FLAT_VERT = `varying vec2 vP; void main(){ vP=position.xy; gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.); }`;
/** Instrument dials, drawn as mathematics so they stay sharp at any size. */
const DIAL_FRAG = `
varying vec2 vP; uniform float uTime, uSpin, uDim, uBoot, uLayer, uPx, uSpec[${BANDS}], uWho;
${NOISE}
const float TAU=6.2831853;
float band(float r,float at,float w){ return smoothstep(uPx,0.,abs(r-at)-w); }
void main(){
  float r=length(vP), a=atan(vP.y,vP.x)/TAU+.5, v=0., hot=0.;
  float sweep=step(fract(a+.25),uBoot*1.02);
  if(uLayer<.5){
    float n=128., i=floor(a*n), f=abs(fract(a*n)-.5), m=abs(a*2.-1.); int b=int(min(15.,floor(m*16.)));
    float sp=0.; for(int k=0;k<${BANDS};k++) if(k==b) sp=uSpec[k];
    float len=.012+sp*.2; float bar=step(f,.24)*step(1.2,r)*smoothstep(uPx,0.,r-(1.2+len)); v+=bar*(.3+sp*1.6); hot+=bar*sp;
    v+=band(r,1.185,.002)*.5;
  } else if(uLayer<1.5){
    float t=a*180., major=step(fract(a*36.),.0+.2/1.0*.12); float f=abs(fract(t)-.5);
    float tick=step(f,.07)*step(1.44,r)*step(r,1.475); float big=step(abs(fract(a*18.)-.5),.012)*step(1.44,r)*step(r,1.52); v+=tick*.42+big*.9;
    v+=band(r,1.435,.0015)*.45;
    float s=fract(a+uSpin*.02); v+=band(r,1.58,.011)*(step(s,.17)+step(.42,s)*step(s,.47)+step(.6,s)*step(s,.83))*.62;
    float g=fract(a*60.+uSpin*.6); v+=band(r,1.58,.011)*step(.17,s)*step(s,.42)*step(g,.35)*.4;
  } else {
    float s=fract(a-uSpin*.013); v+=band(r,1.73,.0022)*(step(s,.3)+step(.5,s)*step(s,.92))*.6;
    v+=band(r,1.73,.012)*(step(abs(s-.3),.004)+step(abs(s-.5),.004)+step(abs(s-.92),.004));
    float q=fract(a+uSpin*.008); v+=band(r,1.82,.02)*step(q,.09)*step(fract(q*170.),.5)*.55; v+=band(r,1.82,.0012)*.22;
  }
  vec3 c=mix(vec3(.24,.66,.95),vec3(.8,.95,1.),hot); if(uWho<.5&&uLayer<.5) c=mix(c,vec3(1.,.66,.25),clamp(hot*1.6,0.,1.));
  gl_FragColor=vec4(c*v*.9*uDim*sweep,1.);
}`;
const NUCLEUS_FRAG = `varying vec2 vP; uniform float uTime,uLevel,uDim,uWho,uBoot; void main(){ float r=length(vP); float g=exp(-r*r*34.)*(.5+uLevel*.35)+exp(-r*4.2)*.1*(1.+uLevel*.8); vec3 c=mix(vec3(1.,.62,.2),vec3(.45,.82,1.),uWho); gl_FragColor=vec4((c+vec3(.5)*exp(-r*r*60.))*g*uDim*uBoot,1.); }`;

function rng(seed: number) { return () => { seed = (seed * 16807) % 2147483647; return seed / 2147483647; }; }

function arcs(count: number, make: (i: number, r: () => number) => { axis: THREE.Vector3; radius: number; span: number; width: number; speed: number; dash: number; lat: number; tint: number }, seed: number): THREE.BufferGeometry {
  const r = rng(seed), SEG = 56, per = (SEG + 1) * 2, n = count * per;
  const a = { aT: new Float32Array(n), aSide: new Float32Array(n), aAxis: new Float32Array(n * 3), aRef: new Float32Array(n * 3), aShape: new Float32Array(n * 4), aMisc: new Float32Array(n * 4), aTint: new Float32Array(n) };
  const index: number[] = [];
  for (let i = 0; i < count; i++) {
    const d = make(i, r), ref = new THREE.Vector3(r() - 0.5, r() - 0.5, r() - 0.5).cross(d.axis).normalize(), phase = r(), band = Math.floor(r() * BANDS);
    for (let j = 0; j <= SEG; j++) for (let k = 0; k < 2; k++) {
      const v = i * per + j * 2 + k;
      a.aT[v] = j / SEG; a.aSide[v] = k ? 1 : -1; a.aTint[v] = d.tint;
      d.axis.toArray(a.aAxis, v * 3); ref.toArray(a.aRef, v * 3);
      a.aShape.set([d.radius, d.span, d.width, d.speed], v * 4); a.aMisc.set([phase, band, d.dash, d.lat], v * 4);
      if (j < SEG && !k) index.push(v, v + 1, v + 2, v + 1, v + 3, v + 2);
    }
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute("position", new THREE.BufferAttribute(new Float32Array(n * 3), 3));
  for (const [name, data] of Object.entries(a)) g.setAttribute(name, new THREE.BufferAttribute(data, data.length / n));
  g.setIndex(index);
  return g;
}

const axisOf = (r: () => number) => new THREE.Vector3(r() - 0.5, r() - 0.5, r() - 0.5).normalize();

/** Look and motion of each state; the renderer eases between them. */
const MOOD: Record<State, { dim: number; speed: number; tight: number; who: number }> = {
  idle: { dim: 0.85, speed: 0.5, tight: 0, who: 0 },
  standby: { dim: 0.34, speed: 0.18, tight: 0.25, who: 0 },
  listening: { dim: 0.95, speed: 0.7, tight: 0, who: 1 },
  thinking: { dim: 1, speed: 3.4, tight: 1, who: 0 },
  speaking: { dim: 1.1, speed: 1, tight: 0, who: 0 },
};

export function Core({ live, state, offline, place }: { live: Pick<Live, "levels">; state: State; offline: boolean; place: Place }) {
  const ref = useRef<HTMLCanvasElement>(null);
  const cur = useRef({ state, offline, place });
  cur.current = { state, offline, place };

  useEffect(() => {
    const cv = ref.current!;
    let renderer: THREE.WebGLRenderer;
    try { renderer = new THREE.WebGLRenderer({ canvas: cv, antialias: false, powerPreference: "high-performance" }); } catch { return; } // the interface works without the hologram
    renderer.setClearColor(0x02060c, 1);
    renderer.outputColorSpace = THREE.LinearSRGBColorSpace; // colours below are display colours: deep blacks, saturated gold
    const scene = new THREE.Scene(), camera = new THREE.PerspectiveCamera(32, 1, 0.1, 60);
    camera.position.z = 7;
    const u = { uTime: { value: 0 }, uSpin: { value: 0 }, uBoot: { value: 0 }, uLevel: { value: 0 }, uTight: { value: 0 }, uWho: { value: 0 }, uDim: { value: 0 }, uPx: { value: 0.004 }, uSize: { value: 2.4 }, uSpec: { value: new Array<number>(BANDS).fill(0) } };
    const glow = { transparent: true, depthWrite: false, depthTest: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide } as const;
    const arcMat = new THREE.ShaderMaterial({ ...glow, vertexShader: ARC_VERT, fragmentShader: ARC_FRAG, uniforms: u });
    const root = new THREE.Group(), mind = new THREE.Group(), dials = new THREE.Group();
    scene.add(root);
    root.add(mind, dials);

    // The mind: thin filaments, a few broad plates, and a denser inner shell.
    mind.add(new THREE.Mesh(arcs(300, (i, r) => {
      const inner = i % 3 === 0, plate = i % 13 === 0;
      return { axis: axisOf(r), radius: inner ? 0.3 + r() * 0.28 : 0.68 + Math.pow(r(), 0.6) * 0.38, span: 0.5 + r() * r() * 4.6, width: plate ? 0.018 + r() * 0.022 : 0.0022 + r() * 0.0035, speed: (r() - 0.5) * 1.5, dash: r() < 0.55 ? (r() < 0.5 ? -1 : 1) * (14 + Math.floor(r() * 90)) : 0, lat: (r() - 0.5) * 1.7, tint: 0 };
    }, 11), arcMat));
    // Gimbal rings between the mind and the dials.
    const gimbal = new THREE.Mesh(arcs(9, (i, r) => ({ axis: axisOf(r), radius: 1.1 + (i % 3) * 0.022, span: 1.6 + r() * 3.4, width: i % 3 ? 0.004 : 0.02, speed: (r() - 0.5) * 0.7, dash: i % 3 === 1 ? 70 : 0, lat: 0, tint: 1 }), 5), arcMat);
    mind.add(gimbal);
    // Vast faint arcs that pass behind the panels and give the room depth.
    const far = new THREE.Mesh(arcs(16, (_i, r) => ({ axis: new THREE.Vector3((r() - 0.5) * 0.7, (r() - 0.5) * 0.7, 1).normalize(), radius: 2.5 + r() * 2.2, span: 0.5 + r() * 1.8, width: r() < 0.3 ? 0.02 : 0.004, speed: (r() - 0.5) * 0.14, dash: r() < 0.5 ? 60 : 0, lat: 0, tint: 1 }), 23), new THREE.ShaderMaterial({ ...glow, vertexShader: ARC_VERT, fragmentShader: ARC_FRAG, uniforms: { ...u, uDim: { value: 0.3 }, uLevel: { value: 0 }, uTight: { value: 0 }, uSpec: { value: new Array<number>(BANDS).fill(0) } } }));
    far.position.z = -2.5;
    scene.add(far);

    const cloud = (n: number, seed: number, radius: (r: () => number) => number, color: THREE.Color, dim: { value: number }) => {
      const r = rng(seed), g = new THREE.BufferGeometry(), p = new Float32Array(n * 3), s = new Float32Array(n * 4);
      for (let i = 0; i < n; i++) { axisOf(r).multiplyScalar(radius(r)).toArray(p, i * 3); s.set([r(), r(), r(), r()], i * 4); }
      g.setAttribute("position", new THREE.BufferAttribute(p, 3));
      g.setAttribute("aSeed", new THREE.BufferAttribute(s, 4));
      return new THREE.Points(g, new THREE.ShaderMaterial({ ...glow, vertexShader: DUST_VERT, fragmentShader: DUST_FRAG, uniforms: { ...u, uDim: dim, uColor: { value: color } } }));
    };
    const gold = new THREE.Color(1, 0.6, 0.2);
    mind.add(cloud(900, 31, (r) => 0.35 + r() * 0.72, gold, u.uDim));
    const motes = cloud(260, 47, (r) => 2 + r() * 4, new THREE.Color(0.25, 0.55, 0.8), { value: 0.35 });
    scene.add(motes);

    const plane = new THREE.PlaneGeometry(4, 4);
    const layers = [0, 1, 2].map((i) => {
      const m = new THREE.Mesh(plane, new THREE.ShaderMaterial({ ...glow, vertexShader: FLAT_VERT, fragmentShader: DIAL_FRAG, uniforms: { ...u, uLayer: { value: i } } }));
      m.position.z = [0.12, -0.12, -0.42][i]!;
      dials.add(m);
      return m;
    });
    const nucleus = new THREE.Mesh(plane, new THREE.ShaderMaterial({ ...glow, vertexShader: FLAT_VERT, fragmentShader: NUCLEUS_FRAG, uniforms: u }));
    root.add(nucleus);

    const composer = new EffectComposer(renderer);
    composer.addPass(new RenderPass(scene, camera));
    const bloom = new UnrealBloomPass(new THREE.Vector2(256, 256), 0.4, 0.5, 0.05);
    composer.addPass(bloom);
    composer.addPass(new OutputPass());

    const calm = matchMedia("(prefers-reduced-motion: reduce)");
    const pointer = { x: 0, y: 0 }, v = { x: NaN, y: 0, s: 1, px: 0, py: 0, speed: 0.5 };
    const onMove = (e: PointerEvent) => { pointer.x = e.clientX / innerWidth - 0.5; pointer.y = e.clientY / innerHeight - 0.5; };
    addEventListener("pointermove", onMove, { passive: true });
    let raf = 0, last = performance.now(), W = 0, H = 0;
    // Quality steps down by itself on a slow or hot machine: first resolution, then the glow.
    let quality = 1.75, slow = 0, counted = 0;
    const frame = (now: number) => {
      raf = requestAnimationFrame(frame);
      const dt = Math.min(0.05, (now - last) / 1000);
      last = now;
      const w = cv.clientWidth, h = cv.clientHeight;
      if (!w || !h) return;
      if (!document.hidden && u.uBoot.value === 1 && ++counted) {
        if (dt > 0.045) slow++; // below 22 fps; Safari itself caps at 30 in Low Power Mode, which is not slowness
        if (counted === 90) {
          if (slow > 60 && quality > 0.5) { quality = quality > 1.25 ? 1.25 : quality > 1 ? 1 : 0.5; bloom.enabled = quality >= 1; W = 0; }
          counted = slow = 0;
        }
      }
      if (w !== W || h !== H) {
        W = w; H = h;
        const dpr = Math.min(Math.max(quality, 1), devicePixelRatio || 1);
        renderer.setPixelRatio(dpr); renderer.setSize(w, h, false);
        composer.setPixelRatio(dpr); composer.setSize(w, h);
        camera.aspect = w / h;
        camera.updateProjectionMatrix();
        v.x = NaN;
      }
      const { state: st, offline: off, place: p } = cur.current, mood = MOOD[st], still = calm.matches ? 0.12 : 1;
      const heard = st === "listening" || st === "speaking" ? live.levels() : null, ease = 1 - Math.exp(-dt * 3.6);
      const to = (o: { value: number }, x: number, k = ease) => { o.value += (x - o.value) * k; };
      to(u.uLevel, heard?.level ?? 0, 1 - Math.exp(-dt * 13));
      to(u.uDim, off ? 0.14 : mood.dim); to(u.uTight, mood.tight * still); to(u.uWho, mood.who, 1 - Math.exp(-dt * 6));
      v.speed += (mood.speed - v.speed) * ease;
      u.uTime.value += dt * still;
      u.uSpin.value += dt * v.speed * still;
      u.uBoot.value = calm.matches ? 1 : Math.min(1, u.uBoot.value + dt / 1.9);
      for (let i = 0; i < BANDS; i++) {
        let s = 0;
        if (heard) for (let k = 0; k < 4; k++) s += heard.spectrum[2 + i * 4 + k]! / 1020;
        const old = u.uSpec.value[i]!;
        u.uSpec.value[i] = old + (s * (calm.matches ? 0.35 : 1) - old) * (1 - Math.exp(-dt * (s > old ? 24 : 7)));
      }

      const worldH = 2 * Math.tan((camera.fov * Math.PI) / 360) * camera.position.z, worldW = worldH * camera.aspect;
      const tx = (p.cx - 0.5) * worldW, ty = (0.5 - p.cy) * worldH, ts = (p.size * Math.min(w, h)) / h * worldH / 3.7;
      if (Number.isNaN(v.x)) { v.x = tx; v.y = ty; v.s = ts; }
      const glide = 1 - Math.exp(-dt * 4.5);
      v.x += (tx - v.x) * glide; v.y += (ty - v.y) * glide; v.s += (ts - v.s) * glide;
      v.px += (pointer.x * still - v.px) * 0.05; v.py += (pointer.y * still - v.py) * 0.05;
      root.position.set(v.x, v.y, 0);
      root.scale.setScalar(v.s);
      u.uPx.value = (worldH / h / v.s) * 1.1;
      u.uSize.value = Math.max(1.6, 3.2 * v.s) * renderer.getPixelRatio();
      mind.rotation.set(0.32 + v.py * 0.5, u.uSpin.value * 0.09 + v.px * 0.7, 0.12);
      dials.rotation.set(-0.16 + v.py * 0.35, 0.2 + v.px * 0.5, 0);
      layers.forEach((m, i) => { m.rotation.z = Math.sin(u.uTime.value * 0.1 + i) * 0.03; });
      far.position.x = v.x * 0.5 + v.px * 0.5; far.position.y = v.y * 0.5;
      bloom.strength = 0.5 + u.uLevel.value * 0.18 + u.uTight.value * 0.06;
      composer.render();
    };
    raf = requestAnimationFrame(frame);
    return () => {
      cancelAnimationFrame(raf);
      removeEventListener("pointermove", onMove);
      scene.traverse((o) => { const m = o as THREE.Mesh; m.geometry?.dispose(); (m.material as THREE.Material | undefined)?.dispose(); });
      composer.dispose(); bloom.dispose(); renderer.dispose();
    };
  }, [live]);

  return <canvas ref={ref} className="space" aria-hidden />;
}
