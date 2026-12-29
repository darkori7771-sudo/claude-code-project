import { VersionLine } from "./Update";
import { type FormEvent, type ReactNode, useEffect, useRef, useState } from "react";
import { type ServicesInfo, type Settings, api } from "./api";
import { type Key, errText, formatDate, localDay, setUi, t } from "./i18n";
import type { Live } from "./live";
import { Choice, DeleteButton, Field, Icon, Markdown, Page, Toggle, say, useLoad } from "./ui";

export function History({ open, current, onDeleted }: { open(id: string): void; current: string | null; onDeleted(id: string): void }) {
  const [q, setQ] = useState("");
  const { data, error, reload } = useLoad(() => api<any[]>("GET", `/api/conversations${q ? `?q=${encodeURIComponent(q)}` : ""}`), [q]);
  return (
    <Page title={t("history")}>
      <input type="search" placeholder={t("search")} aria-label={t("search")} value={q} onChange={(e) => setQ(e.target.value)} />
      {error && <p className="error">{error}</p>}
      {data && !data.length && <p className="empty">{t("noChats")}</p>}
      <ul className="rows">{data?.map((c) => (
        <li key={c.id} className={c.id === current ? "current" : ""}>
          <button className="row-main" onClick={() => open(c.id)}><b>{c.title || "…"}</b><time>{formatDate(c.updated_at, true)}</time></button>
          <DeleteButton onDelete={() => api("DELETE", `/api/conversations/${c.id}`).then(() => { onDeleted(c.id); reload(); })} />
        </li>))}</ul>
    </Page>
  );
}

export function PlanList({ version, compact, quiet }: { version: number; compact?: boolean; quiet?: boolean }) {
  const { data, error, reload } = useLoad(() => api<{ tasks: any[]; reminders: any[] }>("GET", "/api/plan"), [version]);
  if (error) return <p className="error">{error}</p>;
  if (!data) return null;
  const pending = data.reminders.filter((r) => r.status === "pending");
  if (!data.tasks.length && !pending.length) return quiet ? null : <p className="empty">{t("noPlan")}</p>;
  const today = localDay();
  const days = [...new Set(data.tasks.map((x) => x.day as string | null))];
  return (
    <>
      {days.map((d) => (
        <div key={d ?? "none"} className="group">
          <h2>{d === today ? t("today") : d ? formatDate(d) : t("undated")}</h2>
          <ul className="rows">{data.tasks.filter((x) => x.day === d).map((x) => (
            <li key={x.id} className={x.status === "open" ? "" : "done"}>
              <label className="row-main task"><input type="checkbox" checked={x.status !== "open"} onChange={(e) => void api("POST", `/api/tasks/${x.id}/status`, { status: e.target.checked ? "done" : "open" }).then(reload)} />
                <span><b>{x.time && <time>{x.time}</time>} {x.title}</b>{!compact && x.notes && <small>{x.notes}</small>}</span>{x.priority === "high" && <i className="high" />}</label>
            </li>))}</ul>
        </div>))}
      {pending.length > 0 && <div className="group"><h2>{t("reminders")}</h2><ul className="rows">{pending.map((r) => (
        <li key={r.id}><div className="row-main"><b>{r.text}</b><time>{formatDate(r.due_at, true)}</time></div>{!compact && <DeleteButton label={t("cancel")} onDelete={() => void api("DELETE", `/api/reminders/${r.id}`).then(reload)} />}</li>))}</ul></div>}
    </>
  );
}
export const Plan = ({ version }: { version: number }) => <Page title={t("plan")}><PlanList version={version} /></Page>;

export function Documents({ version }: { version: number }) {
  const { data, error, reload } = useLoad(() => api<any[]>("GET", "/api/documents"), [version]);
  const [doc, setDoc] = useState<any>(null);
  const [copied, setCopied] = useState(false);
  if (doc) return (
    <Page title={doc.title} actions={<button className="quiet" onClick={() => setDoc(null)}><Icon name="close" /><span className="sr">{t("close")}</span></button>}>
      <div className="bar">
        <button onClick={() => { const a = document.createElement("a"); a.href = URL.createObjectURL(new Blob([doc.content], { type: "text/markdown" })); a.download = `${doc.title.replace(/[\\/:*?"<>|]/g, "")}.md`; a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 1000); }}>{t("download")}</button>
        <button onClick={() => void navigator.clipboard?.writeText(doc.content).then(() => { setCopied(true); setTimeout(() => setCopied(false), 1500); })}>{copied ? t("copied") : t("copy")}</button>
      </div>
      <article className="paper"><Markdown text={doc.content} /></article>
    </Page>
  );
  return (
    <Page title={t("documents")}>
      {error && <p className="error">{error}</p>}
      {data && !data.length && <p className="empty">{t("noDocs")}</p>}
      <ul className="rows">{data?.map((d) => (
        <li key={d.id}><button className="row-main" onClick={() => void api("GET", `/api/documents/${d.id}`).then(setDoc)}><b>{d.title}</b><time>{formatDate(d.updated_at)}</time></button>
          <DeleteButton onDelete={() => void api("DELETE", `/api/documents/${d.id}`).then(reload)} /></li>))}</ul>
    </Page>
  );
}

const CATS = ["profile", "preference", "person", "project", "fact"] as const;
export function Memory({ version }: { version: number }) {
  const { data, error, reload } = useLoad(() => api<any[]>("GET", "/api/memories"), [version]);
  const [cat, setCat] = useState<string>("fact");
  const [text, setText] = useState("");
  const [err, setErr] = useState("");
  const add = (e: FormEvent) => { e.preventDefault(); api("POST", "/api/memories", { category: cat, content: text }).then(() => { setText(""); setErr(""); reload(); }, (x) => setErr(say(x))); };
  return (
    <Page title={t("memory")}>
      <p className="lead">{t("memoryHint")}</p>
      <form className="inline" onSubmit={add}>
        <select value={cat} aria-label={t("memory")} onChange={(e) => setCat(e.target.value)}>{CATS.map((c) => <option key={c} value={c}>{t(c)}</option>)}</select>
        <input value={text} aria-label={t("add")} onChange={(e) => setText(e.target.value)} required minLength={3} maxLength={500} />
        <button>{t("add")}</button>
      </form>
      {(error || err) && <p className="error">{error || err}</p>}
      {data && !data.length && <p className="empty">{t("noMemory")}</p>}
      {CATS.map((c) => { const list = data?.filter((m) => m.category === c); return list?.length ? (
        <div className="group" key={c}><h2>{t(c)}</h2><ul className="rows">{list.map((m) => (
          <li key={m.id}><input className="row-main edit" defaultValue={m.content} aria-label={t(c)} onBlur={(e) => { const v = e.target.value.trim(); if (v !== m.content) void (v.length >= 3 ? api("PATCH", `/api/memories/${m.id}`, { content: v }).then(reload) : reload()); }} />
            <DeleteButton onDelete={() => void api("DELETE", `/api/memories/${m.id}`).then(reload)} /></li>))}</ul></div>) : null; })}
      <Words />
      {!!data?.length && <DeleteButton label={t("clearMemory")} onDelete={() => void api("DELETE", "/api/memories").then(reload)} />}
    </Page>
  );
}

function Words() {
  const { data, reload } = useLoad(() => api<{ id: number; heard: string; meant: string }[]>("GET", "/api/corrections"));
  const [text, setText] = useState("");
  return (
    <div className="group"><h2>{t("dictionary")}</h2><p className="lead">{t("dictionaryHint")}</p>
      <form className="inline" onSubmit={(e) => { e.preventDefault(); void api("POST", "/api/corrections", { meant: text }).then(() => { setText(""); reload(); }); }}><input value={text} aria-label={t("dictionary")} onChange={(e) => setText(e.target.value)} required minLength={2} maxLength={300} /><button>{t("add")}</button></form>
      <ul className="rows">{data?.map((c) => <li key={c.id}><div className="row-main"><b>{c.meant}</b>{c.heard && <small>{c.heard}</small>}</div><DeleteButton onDelete={() => void api("DELETE", `/api/corrections/${c.id}`).then(reload)} /></li>)}</ul></div>
  );
}

type Check = { state: "idle" | "busy" | "ok" | "bad"; detail?: string };
function useCheck(name: string): [Check, () => void] {
  const [c, set] = useState<Check>({ state: "idle" });
  return [c, () => { set({ state: "busy" }); api("POST", `/api/services/check/${name}`).then((r) => set({ state: r.ok ? "ok" : "bad", detail: r.ok ? r.detail : errText(r.code ?? "", r.detail) }), (e) => set({ state: "bad", detail: say(e) })); }];
}
const Status = ({ c, ready, idle }: { c: Check; ready: boolean; idle: string }) => (
  <p className={`status ${c.state === "ok" ? "ok" : c.state === "bad" ? "bad" : ready ? "ready" : ""}`}>
    {c.state === "busy" ? t("checking") : c.state === "ok" ? `${t("works")}: ${c.detail}` : c.state === "bad" ? `${t("failed")}: ${c.detail}` : idle}
  </p>
);

function KeyCard({ id, title, desc, info, reload, children }: { id: keyof ServicesInfo["keys"]; title: string; desc: Key; info: ServicesInfo["keys"]["anthropic"]; reload(): void; children?: ReactNode }) {
  const [value, setValue] = useState("");
  const [err, setErr] = useState("");
  const [c, check] = useCheck(id);
  const save = (e: FormEvent) => { e.preventDefault(); api("PUT", `/api/services/keys/${id}`, { value }).then(() => { setValue(""); setErr(""); reload(); check(); }, (x) => setErr(say(x))); };
  return (
    <div className="card">
      <h3>{title}</h3><p>{t(desc)}</p>
      <Status c={c} ready={info.configured} idle={info.configured ? `${t("connected")} ${info.source === "env" ? `(${t("fromEnv")})` : info.hint}` : t("notConnected")} />
      {info.source !== "env" && <form className="inline" onSubmit={save}><input type="password" autoComplete="off" placeholder={t("key")} aria-label={`${title}: ${t("key")}`} value={value} onChange={(e) => setValue(e.target.value)} /><button disabled={!value}>{t("save")}</button></form>}
      {err && <p className="error">{err}</p>}
      {children}
      {info.configured && <div className="bar"><button className="quiet" onClick={check}>{t("check")}</button>{info.source === "vault" && <DeleteButton onDelete={() => void api("DELETE", `/api/services/keys/${id}`).then(reload)} />}</div>}
    </div>
  );
}

interface Chat { id: string; title: string; username: string | null; kind: "channel" | "group" | "private" }
/** The bot finds its channels by itself; while there are none, keep looking so the owner sees the channel appear. */
function TelegramCard({ info, reload }: { info: ServicesInfo["keys"]["telegram"]; reload(): void }) {
  const [chats, setChats] = useState<Chat[]>([]);
  const [bot, setBot] = useState("");
  const [note, setNote] = useState("");
  const [turn, again] = useState(0);
  useEffect(() => {
    if (!info.configured) { setChats([]); setBot(""); setNote(""); return; }
    let on = true, timer: ReturnType<typeof setTimeout> | undefined;
    const look = () => api<{ bot: string; chats: Chat[] }>("GET", "/api/telegram").then((r) => {
      if (!on) return;
      setBot(r.bot); setChats(r.chats); setNote("");
      if (!r.chats.length) timer = setTimeout(look, 4000);
    }, (e) => { if (on) setNote(say(e)); });
    void look();
    return () => { on = false; clearTimeout(timer); };
  }, [info.configured, info.hint, turn]);
  const test = (c: Chat) => { setNote(""); api("POST", `/api/telegram/chats/${encodeURIComponent(c.id)}/test`).then(() => setNote(`${t("sent")}: ${c.title}`), (e) => setNote(say(e))); };
  return (
    <KeyCard id="telegram" title="Telegram" desc="telegramDesc" info={info} reload={() => { reload(); again((n) => n + 1); }}>
      {!info.configured ? <ol className="steps"><li>{t("tg1")} <a href="https://t.me/BotFather" target="_blank" rel="noreferrer">@BotFather</a></li><li>{t("tg2")}</li><li>{t("tg3")}</li></ol>
        : bot && !chats.length && <p className="steps">{t("tgAdd").replace("{bot}", bot)} <span className="chip start">{t("tgWait")}</span></p>}
      {chats.length > 0 && <ul className="rows">{chats.map((c) => <li key={c.id}><div className="row-main"><b>{c.title}</b>{c.username && <small>@{c.username}</small>}</div><button className="quiet" onClick={() => test(c)}>{t("tgTest")}</button><DeleteButton onDelete={() => void api("DELETE", `/api/telegram/chats/${encodeURIComponent(c.id)}`).then(() => again((n) => n + 1))} /></li>)}</ul>}
      {note && <p className="lead" role="status">{note}</p>}
    </KeyCard>
  );
}

const b64 = (s: string) => Uint8Array.from(atob(s.replace(/-/g, "+").replace(/_/g, "/")), (c) => c.charCodeAt(0));
function PushCard({ info, reload }: { info: ServicesInfo["push"]; reload(): void }) {
  const supported = "serviceWorker" in navigator && "PushManager" in window;
  const [msg, setMsg] = useState("");
  const enable = async () => {
    try {
      if ((await Notification.requestPermission()) !== "granted") return setMsg(t("pushDenied"));
      const reg = await navigator.serviceWorker.ready;
      const old = await reg.pushManager.getSubscription();
      await old?.unsubscribe();
      const sub = await reg.pushManager.subscribe({ userVisibleOnly: true, applicationServerKey: b64(info.publicKey) });
      await api("POST", "/api/push/subscribe", sub.toJSON());
      setMsg(""); reload();
    } catch (e) { setMsg(say(e)); }
  };
  return (
    <div className="card">
      <h3>{t("push")}</h3><p>{t("pushDesc")}</p>
      <p className={`status ${info.devices ? "ready" : ""}`}>{info.devices ? `${info.devices} ${t("devices")}` : t("notConnected")}</p>
      {supported ? <div className="bar"><button onClick={() => void enable()}>{t("enable")}</button>{info.devices > 0 && <button className="quiet" onClick={() => void api("POST", "/api/push/test").then((r) => setMsg(r.delivered ? `${t("works")}: ${r.delivered}` : t("failed")))}>{t("test")}</button>}</div> : <p className="lead">{t("pushUnsupported")}</p>}
      {msg && <p className="lead">{msg}</p>}
    </div>
  );
}

export function Services() {
  const { data, error, reload } = useLoad(() => api<ServicesInfo>("GET", "/api/services"));
  const [local, checkLocal] = useCheck("local");
  const [err, setErr] = useState("");
  const form = useRef<HTMLFormElement>(null);
  const add = (e: FormEvent<HTMLFormElement>) => {
    e.preventDefault();
    const f = new FormData(e.currentTarget);
    api("POST", "/api/automations", { name: f.get("name"), description: f.get("description"), url: f.get("url"), auth_header: f.get("auth") || null, needs_confirm: f.get("confirm") === "on" })
      .then(() => { form.current?.reset(); setErr(""); reload(); }, (x) => setErr(say(x)));
  };
  return (
    <Page title={t("services")}>
      {error && <p className="error">{error}</p>}
      {data && <>
        <div className="cards">
          <KeyCard id="anthropic" title="Claude" desc="claudeDesc" info={data.keys.anthropic} reload={reload} />
          <KeyCard id="elevenlabs" title="ElevenLabs" desc="elevenDesc" info={data.keys.elevenlabs} reload={reload} />
          <TelegramCard info={data.keys.telegram} reload={reload} />
          <div className="card"><h3>{t("local")}</h3><p>{t("localDesc")}</p><Status c={local} ready={data.localSpeech.configured} idle={data.localSpeech.configured ? "JARVIS_SPEECH_URL" : t("localOff")} />{data.localSpeech.configured && <div className="bar"><button className="quiet" onClick={checkLocal}>{t("check")}</button></div>}</div>
          <PushCard info={data.push} reload={reload} />
          <KeyCard id="youtube" title="YouTube" desc="youtubeDesc" info={data.keys.youtube} reload={reload} />
        </div>
        <details className="group" open={data.automations.length > 0}><summary>{t("automations")}</summary><p className="lead">{t("autoHint")}</p>
          <ul className="rows">{data.automations.map((a) => (
            <li key={a.id} className="auto"><div className="row-main"><b>{a.name}</b><small>{a.description}</small><Toggle label={t("askFirst")} value={a.needs_confirm} onChange={(v) => void api("PATCH", `/api/automations/${a.id}`, { needs_confirm: v }).then(reload)} /></div>
              <DeleteButton onDelete={() => void api("DELETE", `/api/automations/${a.id}`).then(reload)} /></li>))}</ul>
          <form ref={form} className="stack" onSubmit={add}>
            <Field label={t("name")}><input name="name" required maxLength={60} placeholder="telegram" /></Field>
            <Field label="Webhook URL"><input name="url" type="url" required placeholder="https://n8n.example.com/webhook/…" /></Field>
            <Field label={t("description")}><textarea name="description" required minLength={5} rows={2} /></Field>
            <Field label={t("authHeader")}><input name="auth" autoComplete="off" placeholder="X-Token: …" /></Field>
            <label className="toggle"><span>{t("askFirst")}</span><input type="checkbox" role="switch" name="confirm" defaultChecked /></label>
            {err && <p className="error">{err}</p>}
            <button>{t("add")}</button>
          </form></details>
      </>}
    </Page>
  );
}

export function SettingsPanel({ live, settings, change }: { live: Live; settings: Settings; change(p: Partial<Settings>): Promise<void> }) {
  const s = settings;
  const [voices, setVoices] = useState<{ id: string; name: string; gender: string }[]>([]);
  const [actions, setActions] = useState<any[] | null>(null);
  const [pw, setPw] = useState("");
  const [note, setNote] = useState("");
  const [mac, setMac] = useState(false);
  const [perm, checkMac] = useCheck("mac");
  useEffect(() => { api<ServicesInfo>("GET", "/api/services").then((x) => setMac(x.mac.available), () => {}); }, []);
  useEffect(() => { api("GET", "/api/voices").then(setVoices, () => {}); }, []);
  const set = <K extends keyof Settings>(k: K) => (v: Settings[K]) => { change({ [k]: v } as Partial<Settings>).then(() => setNote(""), (e) => setNote(say(e))); };
  const blur = (k: "ownerName" | "address" | "city" | "timezone") => ({ defaultValue: s[k], onBlur: (e: any) => { if (e.target.value !== s[k]) set(k)(e.target.value.trim()); } });
  const eff: [string, string][] = [["low", t("low")], ["medium", t("medium")], ["high", t("high")]];
  const prov: [string, string][] = [["auto", t("auto")], ["elevenlabs", "ElevenLabs"], ["local", t("local")]];
  const langs: [any, string][] = [["tg", "Тоҷикӣ"], ["ru", "Русский"], ["en", "English"]];
  return (
    <Page title={t("settings")}>
      {note && <p className="error" role="alert">{note}</p>}
      <VersionLine />
      <div className="group"><h2>{t("voice")}</h2><div className="stack">
        <Field label={t("voiceChoice")}><select value={s.voiceId} onChange={(e) => set("voiceId")(e.target.value)}><option value="">{t("firstMale")}</option>{[...voices].sort((a, b) => Number(b.gender === "male") - Number(a.gender === "male")).map((v) => <option key={v.id} value={v.id}>{v.name}</option>)}</select></Field>
        <Field label={t("stability")}><input type="range" min={0} max={1} step={0.05} defaultValue={s.voiceStability} onPointerUp={(e) => set("voiceStability")(Number(e.currentTarget.value))} onKeyUp={(e) => set("voiceStability")(Number(e.currentTarget.value))} /></Field>
        <button onClick={() => { live.unlock(); live.send({ type: "say_test" }); }}><Icon name="sound" size={18} /> {t("tryVoice")}</button>
        <Toggle label={t("wakeWord")} hint={t("wakeHint")} value={s.wakeWord} onChange={set("wakeWord")} />
        <Toggle label={t("bargeIn")} value={s.bargeIn} onChange={set("bargeIn")} />
        <Choice label={t("stt")} value={s.sttProvider} options={prov} onChange={set("sttProvider")} />
        <Choice label={t("tts")} value={s.ttsProvider} options={prov} onChange={set("ttsProvider")} />
      </div></div>
      {mac && <div className="group"><h2>{t("macControl")}</h2><div className="stack">
        <Toggle label={t("screenControl")} hint={t("screenHint")} value={s.screenControl} onChange={(v) => { set("screenControl")(v); if (v) checkMac(); }} />
        <button onClick={checkMac}>{t("permissions")}</button>
        {perm.state !== "idle" && <><Status c={perm} ready idle="" />{perm.state === "bad" && <><p className="lead">{t("permHint")}</p><div className="bar">{(["screen", "accessibility"] as const).map((pane) => <button key={pane} onClick={() => void api("POST", `/api/mac/privacy/${pane}`)}>{t(pane === "screen" ? "permScreen" : "permAccess")}</button>)}</div></>}</>}
      </div></div>}
      <div className="group"><h2>{t("language")}</h2><div className="stack">
        <Choice label={t("uiLanguage")} value={s.uiLanguage} options={langs} onChange={(v) => { setUi(v); set("uiLanguage")(v); }} />
        <Choice label={t("replyLanguage")} value={s.replyLanguage} options={[...langs, ["auto", t("sameAsMine")]]} onChange={set("replyLanguage")} />
      </div></div>
      <div className="group"><h2>{t("about")}</h2><div className="stack">
        <Field label={t("ownerName")}><input {...blur("ownerName")} /></Field><Field label={t("address")}><input {...blur("address")} /></Field>
        <Field label={t("city")}><input {...blur("city")} /></Field><Toggle label={t("autoZone")} hint={s.autoTimezone ? s.timezone : undefined} value={s.autoTimezone} onChange={(v) => { change({ autoTimezone: v, ...(v ? { timezone: Intl.DateTimeFormat().resolvedOptions().timeZone } : {}) }).then(() => setNote(""), (e) => setNote(say(e))); }} />{!s.autoTimezone && <Field label={t("timezone")}><input {...blur("timezone")} list="zones" /><datalist id="zones">{["Asia/Dushanbe", "Europe/Moscow", "Asia/Yekaterinburg", "Asia/Novosibirsk", "Asia/Tashkent", "Europe/Berlin", "Asia/Dubai", "America/New_York"].map((z) => <option key={z} value={z} />)}</datalist></Field>}
      </div></div>
      <div className="group"><h2>{t("mind")}</h2><div className="stack">
        <Choice label={t("model")} value={s.model} options={[["claude-opus-5-6", "Claude Opus 5.6"], ["claude-sonnet-5-6", "Claude Sonnet 5.6"], ["claude-haiku-5-5", "Claude Haiku 5.5"]]} onChange={set("model")} />
        <Choice label={t("voiceEffort")} value={s.voiceEffort} options={eff} onChange={set("voiceEffort")} /><Choice label={t("textEffort")} value={s.textEffort} options={eff} onChange={set("textEffort")} />
        <Choice label={t("humor")} value={s.humor} options={[["none", t("none")], ["light", t("light")], ["witty", t("witty")]]} onChange={set("humor")} />
        <Toggle label={t("autoMemory")} value={s.autoMemory} onChange={set("autoMemory")} />
        <p className="lead">{t("newChatNote")}</p>
      </div></div>
      <div className="group"><h2>{t("security")}</h2>
        <form className="stack" onSubmit={(e) => { e.preventDefault(); const f = new FormData(e.currentTarget), form = e.currentTarget; api("POST", "/api/password", { current: f.get("current"), next: f.get("next") }).then(() => { setPw(t("saved")); form.reset(); }, (x) => setPw(say(x))); }}>
          <Field label={t("currentPassword")}><input name="current" type="password" autoComplete="current-password" required /></Field>
          <Field label={t("newPassword")}><input name="next" type="password" autoComplete="new-password" minLength={10} required /></Field>
          {pw && <p className="lead" role="status">{pw}</p>}<button>{t("changePassword")}</button>
        </form>
        <div className="bar"><button className="quiet" onClick={() => void api("GET", "/api/actions").then(setActions)}>{t("actions")}</button><button className="quiet" onClick={() => void api("POST", "/api/logout").then(() => location.reload())}>{t("logout")}</button></div>
        {actions && <ul className="rows log">{actions.map((a) => <li key={a.id}><div className="row-main"><b>{a.tool}</b><small>{a.outcome}{a.detail ? `: ${a.detail}` : ""}</small><time>{formatDate(a.created_at, true)}</time></div></li>)}</ul>}
      </div>
    </Page>
  );
}
