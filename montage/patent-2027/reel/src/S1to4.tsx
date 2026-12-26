import React from "react";
import {Img, staticFile} from "remotion";
import {C, Check, Dots, Glass, Marker, Seq, Shine, Txt, cl, ei, eo, eo5, fit, goldText, greenText, lerp, p, pop, sm, type, vis, whip, width} from "./lib";

const Layer: React.FC<{f: number; children: React.ReactNode}> = ({f, children}) => {const w = whip(f); return <div style={{position: "absolute", inset: 0, translate: `${w.x}px ${w.y}px`, filter: w.b > 1 ? `blur(${w.b}px)` : undefined}}>{children}</div>;};
const slam = (f: number, a: number, d: number, from = 1.9): React.CSSProperties => {const t = p(f, a, a + d); return {scale: String(lerp(from, 1, eo(t)) * (1 - 0.02 * Math.sin(Math.PI * p(f, a + d, a + d + 6)))), opacity: cl(0.25 + t * 2.2), filter: t < 1 ? `blur(${(1 - t) * 18}px)` : undefined};};

/* ------------------------------------------------ 00:00-00:07  HOOK */
export const S1Back: React.FC<{f: number}> = ({f}) => {
  if (f >= 211) return null; const out = p(f, 64, 74), calOut = p(f, 96, 106); const arc = eo(p(f, 24, 42)); const fl = Math.sin(f / 14) * 5;
  return <Layer f={f}>
    {f < 74 && <div style={{position: "absolute", left: 540, top: 505, ...slam(f, 4, 8, 2.2), opacity: cl((f - 3) / 3) * (1 - out)}}><Txt x={0} y={0} size={344} ls={-0.035} style={{...goldText, translate: `-50% calc(-50% - ${out * 150}px)`, scale: String(1 - out * 0.5)}}>2027</Txt></div>}
    {f >= 9 && f < 106 && <div style={{opacity: 1 - calOut}}>
      <svg width={1080} height={1920} style={{position: "absolute", left: 0, top: 0, filter: "drop-shadow(0 0 14px rgba(255,201,40,.75))"}}><path d="M 262 742 C 380 640, 700 640, 806 732" pathLength={1} strokeDasharray={1} strokeDashoffset={1 - arc} fill="none" stroke={C.gold} strokeWidth={13} strokeLinecap="round" />{arc > 0.96 && <path d="M 770 694 L 812 738 L 752 748" fill="none" stroke={C.gold} strokeWidth={13} strokeLinecap="round" strokeLinejoin="round" />}</svg>
      <Seq name="cal_dec" i={(f - 9) * 0.9} cx={152 - calOut * 260} cy={812 + fl} h={262} style={{scale: String(pop(f, 9, 14)), opacity: p(f, 9, 12)}} />
      <Seq name="cal_jan" i={(f - 13) * 0.95} cx={922 + calOut * 260} cy={812 - fl} h={262} style={{scale: String(pop(f, 13, 14)), opacity: p(f, 13, 16)}} />
    </div>}
  </Layer>;
};
export const S1: React.FC<{f: number}> = ({f}) => {
  if (f >= 211) return null; const out = p(f, 64, 74); const q1 = "ПЕШАКӢ СУПОРЕМ"; const z1 = fit(q1, 900, 96, 870, 0); const w2 = 900;
  const word = (a: number): React.CSSProperties => ({display: "inline-block", opacity: p(f, a, a + 4), translate: `0 ${(1 - eo(p(f, a, a + 7))) * 34}px`, scale: String(pop(f, a, 11)), filter: p(f, a, a + 5) < 1 ? `blur(${(1 - p(f, a, a + 5)) * 10}px)` : undefined});
  const z2 = fit("БОЗ ДОПЛАТА МЕКУНЕМ?", w2, 74, 850); const px = 389 + 10 * Math.sin((f - 184) / 9), nx = 799;
  return <Layer f={f}>
    {f < 74 && <div style={{position: "absolute", left: 540, top: 298, ...slam(f, 0, 8, 1.7), opacity: cl(0.35 + f / 5) * (1 - out)}}><Txt x={0} y={0} size={176} ls={-0.015} style={{translate: `-50% calc(-50% - ${out * 40}px)`, scale: String(1 - out * 0.45)}}>ПАТЕНТ</Txt></div>}
    {f >= 38 && f < 106 && <div style={{opacity: 1 - p(f, 96, 104), scale: String(pop(f, 38, 13)), transformOrigin: "924px 1090px"}}>
      <Glass x={810} y={968} w={236} h={250} r={44} t={0.7} edge="rgba(255,65,65,.45)" /><Seq name="arrow" i={(f - 39) * 1.0} cx={930} cy={1076} h={206} sh={0.6} />
      <Txt x={928} y={1190} size={31} w={800} c="#fff" style={{opacity: p(f, 50, 56)}}>НАРХ <span style={{color: C.red}}>▲</span></Txt></div>}
    {f >= 66 && <>
      <Txt x={540} y={262} size={92} ls={0.005} style={{opacity: p(f, 67, 73), translate: `-50% calc(-50% + ${(1 - eo(p(f, 66, 76))) * 60}px)`, scale: String(lerp(1.35, 1, eo(p(f, 66, 76))))}}>ПАТЕНТ <span style={{color: C.gold}}>2027</span></Txt>
      <div style={{position: "absolute", left: 540 - 60 * eo(p(f, 72, 84)), top: 312, width: 120 * eo(p(f, 72, 84)), height: 7, borderRadius: 4, background: C.gold}} />
      <Txt x={540} y={402} size={z1}><span style={word(73)}>ПЕШАКӢ</span>&nbsp;<span style={word(80)}>СУПОРЕМ</span></Txt>
      <Txt x={540} y={502} size={z2} style={{wordSpacing: "0.12em"}}><span style={word(145)}>БОЗ</span>&nbsp;<span style={{...word(168), color: C.gold, textShadow: `0 0 ${34 * (1 - p(f, 172, 196)) + 10}px rgba(255,201,40,.65), 0 4px 14px rgba(0,0,0,.5)`}}>ДОПЛАТА</span>&nbsp;<span style={word(181)}>МЕКУНЕМ?</span></Txt></>}
    {([[184, px, 1072, "ҲА?", C.green, "#8CFFD0"], [189, nx, 1020, "НЕ?", C.red, "#FFB0B0"]] as const).map(([a, x, y, t, c, hi]) => f >= a && <div key={t} style={{position: "absolute", left: x - 118, top: y - 62 - 14 * eo(p(f, a, a + 10)), width: 236, height: 124, scale: String(pop(f, a, 12)), opacity: p(f, a, a + 3)}}>
      <Glass x={0} y={0} w={236} h={124} r={62} t={0.72} edge={c + "AA"} style={{boxShadow: `0 20px 50px rgba(0,0,0,.5), 0 0 46px ${c}88, inset 0 2px 0 rgba(255,255,255,.3), inset 0 0 0 3px ${c}`}} />
      <div style={{position: "absolute", left: 24, top: 38, width: 48, height: 48, borderRadius: 24, background: `radial-gradient(circle at 34% 28%, ${hi}, ${c} 62%)`, boxShadow: `0 0 22px ${c}`}} /><Txt x={88} y={61} a="l" size={62}>{t}</Txt></div>)}
  </Layer>;
};

/* ------------------------------------------------ 00:07-00:13.7  115-FZ */
export const S2: React.FC<{f: number}> = ({f}) => {
  if (f < 211 || f >= 412) return null; const inn = eo5(p(f, 224, 240)), out = ei(p(f, 351, 361)); const roll = p(f, 295, 309); const num = roll >= 1 ? "115" : roll <= 0 ? "" : String(100 + Math.floor((f * 37) % 90)); const h1 = "ПЕШАКӢ СУПОРИДАН";
  return <Layer f={f}>
    {f >= 224 && f < 362 && <div style={{position: "absolute", left: 96, top: 226, width: 888, height: 356, perspective: 1500, opacity: p(f, 224, 229) * (1 - out)}}><div style={{position: "absolute", inset: 0, borderRadius: 28, background: "linear-gradient(170deg,#ffffff,#eef1f6)", boxShadow: "0 50px 90px rgba(0,0,0,.55), 0 10px 24px rgba(0,0,0,.35), inset 0 0 0 2px rgba(255,255,255,.9)", transformOrigin: "50% 0", transform: `translate(${(1 - inn) * 620}px, ${(1 - inn) * -60 - out * 190}px) rotateX(${lerp(32, 5, inn)}deg) rotateY(${lerp(-38, -4 + 3 * Math.sin(f / 40), inn)}deg) rotateZ(${lerp(12, -0.8, inn)}deg) scale(${1 - out * 0.16})`}}>
      <div style={{position: "absolute", left: 0, top: 0, bottom: 0, width: 14, borderRadius: "28px 0 0 28px", background: C.gold}} />
      <Txt x={52} y={52} a="l" size={30} w={800} c="#7a8294" ls={0.06} sh={false}>ФЕДЕРАЛЬНЫЙ ЗАКОН</Txt>
      <Txt x={50} y={142} a="l" size={118} c={C.ink} ls={-0.03} sh={false}>{num ? <span>{num}-ФЗ</span> : <span style={{color: "#c8cdd8"}}>•••-ФЗ</span>}</Txt>
      <Txt x={846} y={86} a="r" size={48} w={900} c={C.ink} sh={false}>{type("СТАТЬЯИ 13.3", f, 236, 14)}</Txt><Txt x={846} y={154} a="r" size={48} w={900} c={C.ink} sh={false}>{type("ПУНКТИ 5", f, 276, 11)}</Txt>
      <div style={{position: "absolute", left: 52, right: 44, top: 224, height: 2, background: "#d9dde6"}} />
      <div style={{position: "absolute", left: 52, top: 240, fontFamily: "NS", fontWeight: 600, fontSize: 32, lineHeight: "46px", color: "#1c202a", whiteSpace: "nowrap", opacity: p(f, 246, 256)}}>Срок действия патента <Marker t={eo(p(f, 316, 326))}>считается продленным</Marker><br /><Marker t={eo(p(f, 325, 337))}>на период, за который уплачен налог</Marker>…</div>
      <Shine f={f} at={243} r={28} o={0.8} d={22} /></div></div>}
    {f >= 359 && <>
      <Txt x={540} y={322} size={fit(h1, 900, 96, 880)} style={{opacity: p(f, 360, 364), translate: `-50% calc(-50% + ${(1 - eo(p(f, 360, 370))) * 46}px)`, filter: f < 366 ? `blur(${(1 - p(f, 360, 366)) * 12}px)` : undefined}}>{h1}</Txt>
      {f >= 391 && <Txt x={440} y={450} size={fit("МУМКИН АСТ", 900, 124, 752)} style={{...greenText, scale: String(pop(f, 391, 12)), opacity: p(f, 391, 394)}}>МУМКИН АСТ</Txt>}<Check x={914} y={450} s={128} f={f} at={394} /></>}
    {f >= 320 && <div style={{opacity: p(f, 320, 326), translate: `0 ${(1 - eo(p(f, 320, 332))) * 50}px`}}><Glass x={96} y={590} w={888} h={108} r={36} t={0.66} edge="rgba(255,201,40,.35)">
      <svg width={84} height={84} style={{position: "absolute", left: 18, top: 14}}><circle cx={42} cy={42} r={35} fill="none" stroke="rgba(255,255,255,.18)" strokeWidth={8} /><circle cx={42} cy={42} r={35} fill="none" stroke={C.gold} strokeWidth={8} strokeLinecap="round" pathLength={1} strokeDasharray={1} strokeDashoffset={1 - eo(p(f, 326, 356))} transform="rotate(-90 42 42)" /></svg><Txt x={60} y={57} size={36} sh={false}>12</Txt>
      <Txt x={122} y={37} a="l" size={33} w={700} sh={false}>Муҳлати умумии патент бо тамдид —</Txt><Txt x={122} y={79} a="l" size={33} w={700} sh={false}><span style={{color: C.gold, fontWeight: 900}}>то 12 моҳ</span> аз рӯзи додани патент</Txt></Glass></div>}
  </Layer>;
};

/* ------------------------------------------------ 00:13.7-00:16.7  letter of the tax service (voice kept) */
export const S3: React.FC<{f: number}> = ({f}) => {
  if (f < 412 || f >= 506) return null; const t = eo5(p(f, 415, 436)), dive = ei(p(f, 491, 505)); const scan = p(f, 456, 488);
  return <Layer f={f}><div style={{position: "absolute", left: 110, top: 236, width: 860, height: 412, perspective: 1400, opacity: p(f, 415, 422) * (1 - p(f, 499, 505))}}><div style={{position: "absolute", inset: 0, transform: `translateZ(${lerp(-1900, 0, t)}px) rotateX(${lerp(24, 3, t)}deg) rotateY(${lerp(22, 5 * Math.sin(f / 30), t)}deg) scale(${1 + dive * 1.3})`, filter: t < 0.98 ? `blur(${(1 - t) * 16}px)` : dive > 0 ? `blur(${dive * 12}px)` : undefined}}>
    <Glass flat x={0} y={0} w={860} h={412} r={44} t={0.80} edge="rgba(34,199,130,.5)">
      <div style={{position: "absolute", left: 40, top: 40, width: 128, height: 128, borderRadius: 34, background: "linear-gradient(150deg,#2fe09a,#12935c)", boxShadow: "0 14px 34px rgba(34,199,130,.45), inset 0 2px 0 rgba(255,255,255,.5)"}}><svg viewBox="0 0 24 24" width={84} height={84} style={{position: "absolute", left: 22, top: 22}} fill="none" stroke="#fff" strokeWidth={1.9} strokeLinecap="round" strokeLinejoin="round"><path d="M6 2.8h8l4.5 4.5v13.9H6z M14 2.8v4.8h4.5 M9 12h6.5 M9 15.5h6.5" /></svg></div>
      <Txt x={200} y={104} a="l" size={86} style={{opacity: p(f, 417, 424)}}>ФНС РОССИИ</Txt><div style={{position: "absolute", left: 42, right: 42, top: 200, height: 2, background: "rgba(255,255,255,.18)"}} />
      <Txt x={44} y={262} a="l" size={72} style={{opacity: p(f, 442, 447), translate: `${(1 - eo(p(f, 442, 452))) * 60}px -50%`}}><span style={{color: C.gold}}>22 ЯНВАРЯ 2018</span></Txt><Txt x={44} y={346} a="l" size={56} w={800} ls={0.01}>{type("№ ГД-4-11/926@", f, 466, 20)}<span style={{color: C.green, opacity: f > 466 && f < 490 && f % 8 < 5 ? 1 : 0}}>▌</span></Txt>
      {scan > 0 && scan < 1 && <div style={{position: "absolute", inset: 0, borderRadius: 44, overflow: "hidden"}}><div style={{position: "absolute", left: 0, right: 0, top: `${lerp(-12, 104, sm(scan))}%`, height: 5, background: "#7DFFC9", boxShadow: "0 0 34px 10px rgba(34,199,130,.75)"}} /><div style={{position: "absolute", left: 0, right: 0, top: `${lerp(-52, 64, sm(scan))}%`, height: "40%", background: "linear-gradient(180deg, transparent, rgba(34,199,130,.20))"}} /></div>}
    </Glass></div></div></Layer>;
};

/* ------------------------------------------------ 00:16.7-00:28.6  voiceless legal insert */
const ST: [number, number, string][] = [[508, 548, "ФНС-и Россия дар мактуби"], [548, 584, "22 январи соли 2018"], [584, 610, "фаҳмондааст, ки"], [610, 640, "дар ҳолати зикршуда"], [640, 684, "барои моҳҳои пешакӣ супоридашуда"], [684, 716, "аз сабаби тағйир ёфтани"], [716, 748, "коэффитсиенти дефлятор"], [748, 792, "доплата лозим набуд."]];
const Statement: React.FC<{s: [number, number, string]; f: number}> = ({s, f}) => {
  const ws = s[2].split(" "), full = width(s[2], 80, 900); let L = [ws]; if (full > 1010) {let best = 1e9; for (let i = 1; i < ws.length; i++) {const m = Math.max(width(ws.slice(0, i).join(" "), 80, 900), width(ws.slice(i).join(" "), 80, 900)); if (m < best) {best = m; L = [ws.slice(0, i), ws.slice(i)];}}}
  const size = Math.min(80, ...L.map((l) => fit(l.join(" "), 900, 80, 890))); const d = (s[1] - s[0] - 6) / ws.length; let k = -1;
  return <>{L.map((l, r) => <Txt key={r} x={540} y={1270 + (r - (L.length - 1) / 2) * size * 1.18} size={size} ls={-0.012}>{l.map((w, i) => {k++; const on = f >= s[0] + 2 + k * d && f < s[0] + 2 + (k + 1) * d, key = /2018|доплата|пешакӣ|ФНС|дефлятор|набуд/.test(w); return <span key={i} style={{color: on || (key && f >= s[0] + 2 + k * d) ? C.gold : "#fff"}}>{w}{i < l.length - 1 ? " " : ""}</span>;})}</Txt>)}</>;
};
const PaperLine: React.FC<{children: React.ReactNode}> = ({children}) => <div style={{height: 50}}>{children}</div>;
export const S3b: React.FC<{f: number}> = ({f}) => {
  if (f < 500 || f >= 864) return null; const L = eo5(p(f, 502, 520)), Lo = ei(p(f, 622, 636)); const scan = p(f, 520, 562); const A = f >= 628 && f < 806, Ao = p(f, 796, 806); const st = ST.find((s) => f >= s[0] && f < s[1]);
  const rc = eo(p(f, 632, 662)); const calI = (f - 684) * 0.8; const W = eo5(p(f, 799, 813));
  return <Layer f={f}><div style={{position: "absolute", inset: 0, translate: "0 52px"}}>
    {f < 640 && <><div style={{opacity: p(f, 504, 512) * (1 - p(f, 622, 632)), translate: `0 ${(1 - eo(p(f, 504, 516))) * -50}px`}}><div style={{position: "absolute", left: 540, top: 262, translate: "-50% -50%", padding: "18px 40px", borderRadius: 60, background: "linear-gradient(180deg,#FFD85A,#FFC01A)", boxShadow: "0 16px 46px rgba(255,201,40,.35), inset 0 2px 0 rgba(255,255,255,.7)", fontFamily: "NS", fontWeight: 900, fontSize: 48, color: C.ink, whiteSpace: "nowrap", lineHeight: 1.1}}>МАКТУБИ ФАҲМОНДАДИҲӢ</div></div>
      <div style={{position: "absolute", left: 100, top: 340, width: 880, height: 790, perspective: 1600, opacity: p(f, 501, 508) * (1 - Lo)}}><div style={{position: "absolute", inset: 0, borderRadius: 30, background: "linear-gradient(172deg,#ffffff,#eceff5)", boxShadow: "0 60px 110px rgba(0,0,0,.6), inset 0 0 0 2px #fff", transform: `translateY(${(1 - L) * 260 - Lo * 160}px) rotateX(${lerp(38, 4, L)}deg) rotateY(${3.5 * Math.sin(f / 34)}deg) scale(${lerp(0.7, 1, L) * (1 - Lo * 0.2)})`, overflow: "hidden"}}>
        <Txt x={440} y={62} size={30} w={800} c="#5d6577" ls={0.03} sh={false}>ФЕДЕРАЛЬНАЯ НАЛОГОВАЯ СЛУЖБА</Txt><Txt x={440} y={126} size={64} c={C.ink} sh={false} ls={0.06}>ПИСЬМО</Txt><Txt x={440} y={190} size={36} w={800} c={C.ink} sh={false}>от 22 января 2018 г. № ГД-4-11/926@</Txt>
        <div style={{position: "absolute", left: 56, right: 56, top: 226, height: 2, background: "#cfd4de"}} />
        <div style={{position: "absolute", left: 56, top: 250, fontFamily: "NS", fontWeight: 600, fontSize: 33, color: "#1c202a", whiteSpace: "nowrap", lineHeight: "50px"}}>
          <PaperLine>«…если иностранным гражданином уплачен</PaperLine><PaperLine>налог {"<…>"} с применением коэффициента-</PaperLine><PaperLine>дефлятора, установленного на 2017 год,</PaperLine><PaperLine>и {"<…>"} выдан (продлен) патент {"<…>"}</PaperLine><PaperLine>до 1 января 2018 года {"<…>"}, то</PaperLine>
          <PaperLine><Marker t={eo(p(f, 566, 575))}>необходимости в перерасчете сумм</Marker></PaperLine><PaperLine><Marker t={eo(p(f, 574, 584))}>фиксированных авансовых платежей</Marker></PaperLine><PaperLine>с учетом коэффициента-дефлятора,</PaperLine><PaperLine>установленного на 2018 год, <Marker t={eo(p(f, 590, 600))}><b style={{fontWeight: 900}}>не имеется</b></Marker>».</PaperLine></div>
        <Txt x={824} y={745} a="r" size={27} w={600} c="#8a92a3" sh={false} ls={0}>матн аз мактуби ФНС</Txt>
        {scan > 0 && scan < 1 && <><div style={{position: "absolute", left: 0, right: 0, top: `${lerp(-4, 102, sm(scan))}%`, height: 6, background: "#2fe09a", boxShadow: "0 0 40px 14px rgba(34,199,130,.6)"}} /><div style={{position: "absolute", left: 0, right: 0, top: `${lerp(-34, 72, sm(scan))}%`, height: "30%", background: "linear-gradient(180deg, transparent, rgba(34,199,130,.22))"}} /></>}
      </div></div></>}
    {A && <div style={{opacity: p(f, 628, 636) * (1 - Ao), translate: `0 ${-Ao * 70}px`}}>
      <Txt x={540} y={268} size={fit("ПЕШПАРДОХТ ВА", 900, 78, 900)} style={{translate: `-50% calc(-50% + ${(1 - eo(p(f, 630, 642))) * 40}px)`}}>ПЕШПАРДОХТ ВА</Txt><Txt x={540} y={354} size={fit("ТАҒЙИРИ КОЭФФИТСИЕНТ", 900, 78, 900)} c={C.gold} style={{opacity: p(f, 636, 642), translate: `-50% calc(-50% + ${(1 - eo(p(f, 636, 648))) * 40}px)`}}>ТАҒЙИРИ КОЭФФИТСИЕНТ</Txt>
      <div style={{position: "absolute", left: 92, top: 450, width: 424, height: 34, borderRadius: 17, background: "linear-gradient(180deg,#3a4152,#171a22)", boxShadow: "0 12px 30px rgba(0,0,0,.6), inset 0 2px 0 rgba(255,255,255,.25)"}} />
      <div style={{position: "absolute", left: 116, top: 468, width: 376, height: 640, overflow: "hidden"}}><div style={{position: "absolute", left: 0, top: -640 * (1 - rc), width: 376, height: 606, background: "linear-gradient(180deg,#ffffff,#eef1f6)", clipPath: "polygon(0 0,100% 0,100% 97%,95% 100%,90% 97%,85% 100%,80% 97%,75% 100%,70% 97%,65% 100%,60% 97%,55% 100%,50% 97%,45% 100%,40% 97%,35% 100%,30% 97%,25% 100%,20% 97%,15% 100%,10% 97%,5% 100%,0 97%)"}}>
        <Txt x={188} y={66} size={48} c={C.ink} sh={false}>КВИТАНСИЯ</Txt><Txt x={188} y={116} size={30} w={700} c="#6b7385" sh={false}>НДФЛ • ПАТЕНТ</Txt><div style={{position: "absolute", left: 28, right: 28, top: 146, borderTop: "4px dashed #c3c9d5"}} />
        {[1, 2, 3].map((k) => <React.Fragment key={k}><Txt x={34} y={150 + k * 74} a="l" size={40} w={800} c={C.ink} sh={false}>МОҲИ {k}</Txt><Check x={326} y={150 + k * 74} s={50} f={f} at={648 + k * 7} /></React.Fragment>)}
        <div style={{position: "absolute", left: 28, right: 28, top: 424, borderTop: "4px dashed #c3c9d5"}} /><Txt x={188} y={478} size={42} c={C.ink} sh={false}>ПЕШПАРДОХТ</Txt><div style={{position: "absolute", left: 34, top: 516, width: 308, height: 44, background: "repeating-linear-gradient(90deg,#14171d 0 6px,transparent 6px 11px,#14171d 11px 14px,transparent 14px 22px)"}} /></div></div>
      {f >= 676 && <><Seq name="cal_year" i={calI} cx={776} cy={858 + 4 * Math.sin(f / 12)} h={380} style={{scale: String(pop(f, 676, 14)), opacity: p(f, 676, 680)}} />
        <Txt x={776} y={1100} size={48} w={900} style={{opacity: p(f, 690, 698)}}>2026<span style={{color: C.gold, margin: "0 .28em"}}>»</span>2027</Txt></>}
      {f >= 750 && <div style={{position: "absolute", left: 470, top: 1052, translate: "-50% -50%"}}><Seq name="check" cx={0} cy={0} h={204} sh={0.9} style={{scale: String(lerp(2.3, 1, eo(p(f, 750, 757))) * (1 + 0.05 * Math.sin(Math.PI * p(f, 757, 766)))), opacity: p(f, 750, 753), filter: f < 757 ? `blur(${(1 - p(f, 750, 757)) * 14}px)` : "drop-shadow(0 26px 34px rgba(0,0,0,.45))"}} /></div>}
      {f >= 757 && f < 780 && <div style={{position: "absolute", left: 470, top: 1052, width: 240 + 340 * eo(p(f, 757, 778)), height: 240 + 340 * eo(p(f, 757, 778)), translate: "-50% -50%", borderRadius: "50%", border: `${10 * (1 - p(f, 757, 778))}px solid ${C.green}`, opacity: 1 - p(f, 757, 778)}} />}
    </div>}
    {st && <div style={{opacity: vis(f, st[0], st[1], 4, 3), translate: `0 ${(1 - eo(p(f, st[0], st[0] + 7))) * 26}px`}}><Statement s={st} f={f} /></div>}
    {f >= 799 && f < 864 && <div style={{opacity: p(f, 799, 805)}}><div style={{position: "absolute", left: 76, top: 470, width: 928, height: 700, perspective: 1500}}><div style={{position: "absolute", inset: 0, transform: `translateY(${(1 - W) * 300}px) rotateX(${lerp(-30, 0, W)}deg) scale(${lerp(0.82, 1, W)})`}}>
      <Glass flat x={0} y={0} w={928} h={700} r={56} t={0.78} edge="rgba(255,201,40,.75)" style={{boxShadow: "0 40px 100px rgba(0,0,0,.6), 0 0 80px rgba(255,201,40,.22), inset 0 2px 0 rgba(255,255,255,.3), inset 0 0 0 3px rgba(255,201,40,.8)"}} />
      <Seq name="warn" cx={464} cy={-20} h={210} style={{scale: String(pop(f, 803, 14)), rotate: `${7 * Math.sin((f - 803) / 2.4) * Math.exp(-(f - 803) / 9)}deg`}} /><Txt x={464} y={168} size={82} c={C.gold}>БАРОИ СОЛИ 2027</Txt>
      {([["family", "Фарзанд доред?", 811], ["home", "Дар частное лицо кор мекунед?", 819]] as const).map(([k, t, a], i) => <div key={k} style={{opacity: p(f, a, a + 5), translate: `${(1 - eo(p(f, a, a + 10))) * 90}px 0`}}><div style={{position: "absolute", left: 40, top: 246 + i * 138, width: 848, height: 116, borderRadius: 34, background: "rgba(255,255,255,.09)", boxShadow: "inset 0 0 0 2px rgba(255,255,255,.12)"}} />
        {k === "family" ? <Seq name="family" i={99} cx={106} cy={304} h={88} sh={0.3} /> : <svg viewBox="0 0 24 24" width={78} height={78} style={{position: "absolute", left: 67, top: 403}} fill={C.gold}><path d="M12 2.6 2.4 10.8l1.5 1.8L5 11.7V21h5.2v-5.6h3.6V21H19v-9.3l1.1.9 1.5-1.8z" /></svg>}<Txt x={172} y={304 + i * 138} a="l" size={fit(t, 800, 56, 690)} w={800}>{t}</Txt></div>)}
      <div style={{position: "absolute", left: 40, top: 540, width: 848, height: 118, borderRadius: 59, background: "linear-gradient(180deg,#FFD85A,#FFBE14)", scale: String(pop(f, 827, 13)), opacity: p(f, 827, 831), boxShadow: "0 18px 50px rgba(255,201,40,.35), inset 0 2px 0 rgba(255,255,255,.7)"}}><Txt x={424} y={59} size={fit("ШАРТҲОИ НАВРО АНИҚ КУНЕД", 900, 54, 764)} c={C.ink} sh={false}>ШАРТҲОИ НАВРО АНИҚ КУНЕД</Txt></div></div></div></div>}
  </div></Layer>;
};

/* ------------------------------------------------ 00:28.6-00:42.7  law of 2027 */
const Reel: React.FC<{x: number; from: number; to: number; f: number; a: number; b: number}> = ({x, from, to, f, a, b}) => {
  const t = p(f, a, b), pos = lerp(from, to, eo(t)), sp = Math.abs(lerp(from, to, eo(p(f + 1, a, b))) - pos); const n = Math.floor(pos), fr = pos - n; const settle = f >= b ? Math.sin((f - b) * 1.5) * 9 * Math.exp(-(f - b) / 3) : 0;
  return <div style={{position: "absolute", left: x, top: 340, width: 196, height: 262, borderRadius: 34, overflow: "hidden", background: "linear-gradient(180deg,#0a0c11 0%,#2b303d 22%,#3a4050 50%,#262b37 78%,#08090d 100%)", boxShadow: "0 30px 60px rgba(0,0,0,.55), inset 0 0 0 3px rgba(255,255,255,.16), inset 0 3px 0 rgba(255,255,255,.3)"}}>
    {[0, 1].map((k) => <Txt key={k} x={98} y={131 + (k - fr) * 262 + settle} size={236} c={f >= b ? C.gold : "#fff"} sh={false} style={{filter: sp > 0.12 ? `blur(${Math.min(10, sp * 9)}px)` : undefined}}>{((n + k) % 10 + 10) % 10}</Txt>)}
    <div style={{position: "absolute", inset: 0, background: "linear-gradient(180deg, rgba(0,0,0,.75), transparent 28%, transparent 72%, rgba(0,0,0,.75))"}} /><div style={{position: "absolute", left: 0, right: 0, top: 129, height: 3, background: "rgba(0,0,0,.55)"}} /></div>;
};
export const S4: React.FC<{f: number}> = ({f}) => {
  if (f < 855 || f >= 1286) return null; const o1 = p(f, 990, 999), F = 1178; const inn = eo5(p(f, 1000, 1015)), o2 = ei(p(f, 1154, 1164)); const mv = sm(p(f, 1221, 1233)); const hit = f - F;
  return <Layer f={f}>
    {f >= 906 && f < 1000 && <div style={{opacity: 1 - o1, translate: `0 ${-o1 * 80}px`}}><Txt x={540} y={272} size={112} style={{opacity: p(f, 907, 912), scale: String(pop(f, 907, 12))}}>АЗ <span style={{color: C.gold}}>1</span> ЯНВАРИ</Txt>
      <div style={{opacity: p(f, 914, 919), translate: `0 ${(1 - eo(p(f, 914, 926))) * 70}px`}}><Reel x={128} from={0} to={2} f={f} a={916} b={932} /><Reel x={337} from={5} to={10} f={f} a={916} b={937} /><Reel x={546} from={6} to={12} f={f} a={916} b={943} /><Reel x={755} from={0} to={17} f={f} a={916} b={951} /></div></div>}
    {f >= 1000 && f < 1165 && <div style={{position: "absolute", inset: 0, opacity: p(f, 1000, 1006) * (1 - o2), transform: `translateY(${(1 - inn) * -120 - o2 * 120}px) scale(${lerp(0.9, 1, inn) * (1 - 0.1 * o2)})`, transformOrigin: "540px 460px"}}>
      <Glass x={60} y={226} w={960} h={474} r={52} t={0.62} edge="rgba(34,199,130,.38)" /><Seq name="family" i={(f - 1003) * 0.75} cx={236} cy={400} h={248} />
      <Txt x={416} y={306} a="l" size={70} style={{opacity: p(f, 1026, 1031), translate: `${(1 - eo(p(f, 1026, 1036))) * 50}px -50%`}}>ФАРЗАНДИ</Txt><Txt x={416} y={404} a="l" size={fit("ТО 18-СОЛА", 900, 108, 564)} style={{opacity: p(f, 1047, 1051), scale: String(pop(f, 1047, 13)), transformOrigin: "0 50%"}}>ТО <span style={{color: C.gold}}>18</span>-СОЛА</Txt>
      {([["Дар Русия қарор дорад", 1086, 500], ["ва дар таъминоти шумост", 1098, 556]] as const).map(([t, a, y]) => <div key={a} style={{opacity: p(f, a, a + 5), translate: `${(1 - eo(p(f, a, a + 9))) * 40}px 0`}}><Check x={442} y={y} s={44} f={f} at={a} /><Txt x={480} y={y} a="l" size={36.5} w={700}>{t}</Txt></div>)}
      <div style={{opacity: p(f, 1120, 1127)}}><div style={{position: "absolute", left: 96, top: 604, width: 888, height: 2, background: "rgba(255,255,255,.18)"}} /><Txt x={540} y={652} size={42} w={800} ls={0.01}><span style={{color: C.gold}}>242-ФЗ</span>&nbsp; | &nbsp;Ст. 227.1 п. 3 НК РФ</Txt></div></div>}
    {f >= F && f < 1286 && <>
      {hit < 6 && <div style={{position: "absolute", inset: 0, background: "#FFF6DC", opacity: 0.34 * (1 - hit / 6)}} />}
      <div style={{position: "absolute", left: 540, top: lerp(470, 300, mv), width: 1500, height: 900, translate: "-50% -50%", background: "radial-gradient(closest-side, rgba(255,201,40,.42), rgba(255,201,40,0))", opacity: 1 - 0.55 * p(hit, 0, 30)}} />
      {hit < 26 && <div style={{position: "absolute", left: 540, top: 470, width: 300 + 1300 * eo(hit / 24), height: 300 + 1300 * eo(hit / 24), translate: "-50% -50%", borderRadius: "50%", border: `${26 * (1 - hit / 26)}px solid rgba(255,214,90,.8)`, opacity: 1 - hit / 26}} />}
      <Dots f={f} at={F} cx={540} cy={470} n={46} r={620} d={36} />
      <Seq name="plus50" i={hit * 0.85} cx={540} cy={lerp(462, 522, mv)} h={288} sh={1.2} style={{scale: String((hit < 5 ? lerp(2.4, 1.04, eo(hit / 5)) : 1.04 - 0.04 * sm((hit - 5) / 7)) * lerp(1, 0.94, mv)), filter: hit < 5 ? `blur(${(1 - hit / 5) * 16}px)` : "drop-shadow(0 30px 34px rgba(0,0,0,.5))"}} />
      {f >= 1208 && <Txt x={540} y={lerp(700, 746, mv)} size={fit("БАРОИ ҲАР ЯК ФАРЗАНД", 900, 78, 900)} style={{opacity: p(f, 1209, 1214), scale: String(pop(f, 1209, 12))}}>БАРОИ ҲАР ЯК ФАРЗАНД</Txt>}
      {f >= 1225 && <div style={{position: "absolute", left: 270, top: 222, width: 540, height: 140, opacity: p(f, 1225, 1229), scale: String(pop(f, 1225, 13)), translate: `0 ${(1 - eo(p(f, 1225, 1236))) * -60}px`}}><Glass x={0} y={0} w={540} h={140} r={70} t={0.68} edge="rgba(34,199,130,.6)" blur={18} /><Seq name="kid" cx={92} cy={58} h={138} sh={0.6} /><Txt x={168} y={71} a="l" size={fit("1 ФАРЗАНД", 900, 72, 336)}><span style={{color: C.gold}}>1</span> ФАРЗАНД</Txt></div>}
    </>}
  </Layer>;
};
export {Img, staticFile};
