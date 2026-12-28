import { type ReactNode, useEffect, useState } from "react";
import { type ServicesInfo, api } from "./api";
import { type Key, clock, formatDate, t, toolText, weekday } from "./i18n";
import { PlanList } from "./panels";

const Pane = ({ title, children }: { title: string; children: ReactNode }) => <section className="pane"><h2>{title}</h2>{children}</section>;

function Gauge({ label, value, warn }: { label: string; value: number; warn?: boolean }) {
  const R = 30, C = 2 * Math.PI * R;
  return (
    <div className={`gauge ${warn ? "warn" : ""}`}>
      <svg viewBox="0 0 76 76" role="img" aria-label={`${label}: ${value}%`}>
        <circle cx="38" cy="38" r="35" className="hair" /><circle cx="38" cy="38" r={R} className="rail" />
        <circle cx="38" cy="38" r={R} className="fill" strokeDasharray={`${(C * value) / 100} ${C}`} transform="rotate(-90 38 38)" />
        <text x="38" y="44">{value}</text>
      </svg><span>{label}</span>
    </div>
  );
}

function Clock() {
  const [now, tick] = useState(() => new Date());
  useEffect(() => { const id = setInterval(() => tick(new Date()), 1000); return () => clearInterval(id); }, []);
  const [h, m, s] = clock(now);
  return <div className="clock"><time>{h}:{m}<i>{s}</i></time><span>{weekday(now)}, {formatDate(now.toISOString())}</span></div>;
}

export function LeftHud({ online }: { online: boolean }) {
  const [v, setV] = useState<{ cpu: number; memory: number; disk: number; battery: { percent: number; charging: boolean } | null; host: string } | null>(null);
  const [links, setLinks] = useState<[string, boolean][]>([]);
  useEffect(() => {
    const read = () => { if (!document.hidden) api("GET", "/api/system").then(setV, () => setV(null)); };
    read();
    const id = setInterval(read, 4000);
    return () => clearInterval(id);
  }, []);
  useEffect(() => {
    void Promise.all([api<ServicesInfo>("GET", "/api/services"), api<{ screenControl: boolean }>("GET", "/api/settings")]).then(([s, st]) => setLinks([
      ["Claude", s.keys.anthropic.configured], ["ElevenLabs", s.keys.elevenlabs.configured], ...(s.mac.available ? [[t("macControl"), st.screenControl] as [string, boolean]] : []),
      [t("push"), s.push.devices > 0], ...(s.keys.telegram.configured ? [["Telegram", true] as [string, boolean]] : []), ...(s.keys.youtube.configured ? [["YouTube", true] as [string, boolean]] : []), ...s.automations.filter((a) => a.enabled).slice(0, 3).map((a) => [a.name, true] as [string, boolean]),
    ]), () => {});
  }, []);
  return (
    <aside className="hud left">
      <Clock />
      {v && <Pane title={v.host}><div className="gauges">
        <Gauge label={t("cpu")} value={v.cpu} warn={v.cpu > 90} /><Gauge label={t("ram")} value={v.memory} warn={v.memory > 90} /><Gauge label={t("disk")} value={v.disk} warn={v.disk > 92} />
        {v.battery && <Gauge label={v.battery.charging ? t("charging") : t("battery")} value={v.battery.percent} warn={!v.battery.charging && v.battery.percent < 15} />}
      </div></Pane>}
      <Pane title={t("links")}><ul className="links"><li className={online ? "on" : ""}>TajJarvis<b>{online ? t("linkOn") : t("linkOff")}</b></li>{links.map(([n, on]) => <li key={n} className={on ? "on" : ""}>{n}<b>{on ? t("linkOn") : t("linkOff")}</b></li>)}</ul></Pane>
    </aside>
  );
}

export interface Speed { hear: number; think: number; voice: number; total: number }
export function RightHud({ version, home, onSay, speed }: { version: number; home: boolean; onSay(text: string): void; speed: Speed | null }) {
  const [log, setLog] = useState<{ id: number; tool: string; outcome: string; created_at: string }[]>([]);
  useEffect(() => { api("GET", "/api/actions").then((a) => setLog(a.slice(0, 7)), () => {}); }, [version]);
  return (
    <aside className="hud right">
      <Pane title={t("plan")}><PlanList version={version} compact /></Pane>
      {speed && <Pane title={t("speed")}><Reply s={speed} /></Pane>}
      {home && <Pane title={t("trySaying")}><Examples onSay={onSay} /></Pane>}
      {log.length > 0 && <Pane title={t("recent")}><ul className="log">{log.map((a) => { const [h, m] = clock(new Date(a.created_at)); return <li key={a.id} className={a.outcome === "ok" ? "" : "bad"}><time>{h}:{m}</time>{toolText(a.tool)}</li>; })}</ul></Pane>}
    </aside>
  );
}

const secs = (ms: number) => `${(ms / 1000).toFixed(1)} ${t("sec")}`;
const Reply = ({ s }: { s: Speed }) => (
  <div className="speed"><b>{secs(s.total)}</b><ul>{([["hear", s.hear], ["think", s.think], ["voiceOut", s.voice]] as [Key, number][]).filter(([, v]) => v > 20).map(([k, v]) => <li key={k} style={{ flexGrow: v }}><i />{t(k)}<small>{secs(v)}</small></li>)}</ul></div>
);
export const Examples = ({ onSay }: { onSay(text: string): void }) => <ul className="says">{(["ex1", "ex2", "ex3", "ex4"] satisfies Key[]).map((k) => <li key={k}><button onClick={() => onSay(t(k))}>{t(k)}</button></li>)}</ul>;
