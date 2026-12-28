import "@fontsource-variable/exo-2/index.css";
import "./styles.css";
import { type FormEvent, useCallback, useEffect, useRef, useState } from "react";
import { createRoot } from "react-dom/client";
import { type Attachment, type Msg, type Settings, api } from "./api";
import { type Key, errText, formatDate, localHour, setUi, setZone, t, toolText } from "./i18n";
import { Live, type State } from "./live";
import { Core, type Place } from "./Core";
import { UpdateNotice } from "./Update";
import { Examples, LeftHud, RightHud, type Speed } from "./Hud";
import { Documents, History, Memory, Plan, Services, SettingsPanel } from "./panels";
import { Icon, Markdown, say } from "./ui";

const VIEWS = ["chat", "history", "plan", "documents", "memory", "services", "settings"] as const;
type View = (typeof VIEWS)[number];
let seq = 0;
const key = () => `m${++seq}`;

const wide = () => innerWidth >= 1000;
const SILENT = { levels: () => ({ level: 0, spectrum: new Uint8Array(128) }) };

function Gate({ initialized, onIn }: { initialized: boolean; onIn(): void }) {
  const [err, setErr] = useState("");
  const submit = (e: FormEvent<HTMLFormElement>) => {
    e.preventDefault();
    const f = new FormData(e.currentTarget);
    api("POST", initialized ? "/api/login" : "/api/setup", { password: f.get("password"), ...(initialized ? {} : { token: f.get("token") }) }).then(onIn, (x) => setErr(say(x)));
  };
  return (
    <main className="gate"><Core live={SILENT} state="idle" offline={false} place={wide() ? { cx: 0.31, cy: 0.5, size: 0.8 } : { cx: 0.5, cy: 0.25, size: 0.8 }} /><form onSubmit={submit}>
      <h1>TajJarvis</h1><p className="lead">{initialized ? t("loginHint") : t("setupHint")}</p>
      {!initialized && <label className="field"><span>{t("setupCode")}</span><input name="token" required autoComplete="off" autoFocus /></label>}
      <label className="field"><span>{initialized ? t("password") : t("newPassword")}</span><input name="password" type="password" required minLength={initialized ? 1 : 10} autoComplete={initialized ? "current-password" : "new-password"} autoFocus={initialized} /></label>
      {err && <p className="error" role="alert">{err}</p>}<button className="primary">{initialized ? t("login") : t("start")}</button>
    </form></main>
  );
}

function Message({ m, onFix }: { m: Msg; onFix(heard: string, meant: string): void }) {
  const [edit, setEdit] = useState(false);
  return (
    <div className={`msg ${m.role}`}>
      {!!m.attachments?.length && <div className="atts">{m.attachments.map((a) => a.kind === "image" ? <img key={a.id} src={`/api/files/${a.id}`} alt={a.name} loading="lazy" /> : <span key={a.id} className="chip">{a.name}</span>)}</div>}
      {!!m.tools?.length && <div className="tools">{m.tools.map((x, i) => <span key={i} className={`chip ${x.state}`}>{toolText(x.name)}</span>)}</div>}
      {m.text && (m.role === "user" ? <p>{m.text}</p> : <Markdown text={m.text} />)}
      {m.role === "user" && m.channel === "voice" && !edit && <button className="quiet fix" onClick={() => setEdit(true)}>{t("fix")}</button>}
      {edit && <form className="fixing" onSubmit={(e) => { e.preventDefault(); const v = String(new FormData(e.currentTarget).get("meant")).trim(); if (v.length > 1) { setEdit(false); onFix(m.text, v); } }}>
        <label className="field"><span>{t("fixHint")}</span><input name="meant" defaultValue={m.text} maxLength={300} autoFocus onFocus={(e) => e.target.select()} onKeyDown={(e) => { if (e.key === "Escape") setEdit(false); }} /></label>
        <div className="bar"><button className="primary">{t("fixSave")}</button><button type="button" className="quiet" onClick={() => setEdit(false)}>{t("cancel")}</button></div></form>}
      {m.live && m.note && <p className="note">{m.note}</p>}
      {m.interrupted && <small className="cut">{t("interrupted")}</small>}
      {!!m.sources?.length && <details className="sources"><summary>{t("sources")} ({m.sources.length})</summary><ul>{m.sources.map((s) => <li key={s.url}><a href={s.url} target="_blank" rel="noopener noreferrer">{s.title}</a> <small>{new URL(s.url).hostname}</small></li>)}</ul></details>}
    </div>
  );
}

/** Phones send 12-megapixel photos and HEIC; Claude needs neither. */
async function shrink(f: File): Promise<File> {
  if (!f.type.startsWith("image/") || f.type === "image/gif") return f;
  try {
    const bmp = await createImageBitmap(f, { imageOrientation: "from-image" });
    const k = Math.min(1, 2000 / Math.max(bmp.width, bmp.height));
    if (k === 1 && f.size < 3e6 && /jpeg|png|webp/.test(f.type)) return f;
    const c = Object.assign(document.createElement("canvas"), { width: Math.round(bmp.width * k), height: Math.round(bmp.height * k) });
    c.getContext("2d")!.drawImage(bmp, 0, 0, c.width, c.height);
    const blob = await new Promise<Blob | null>((r) => c.toBlob(r, "image/jpeg", 0.88));
    return blob ? new File([blob], f.name.replace(/\.\w+$/, ".jpg"), { type: "image/jpeg" }) : f;
  } catch { return f; }
}

function App() {
  const [view, setView] = useState<View>("chat");
  const [settings, setSettings] = useState<Settings | null>(null);
  const [state, setState] = useState<State>("idle");
  const [online, setOnline] = useState(false);
  const [speed, setSpeed] = useState<Speed | null>(null);
  const [lost, setLost] = useState(false);
  const [playing, setPlaying] = useState(false);
  const [mic, setMic] = useState(false);
  const [msgs, setMsgs] = useState<Msg[]>([]);
  const [conv, setConv] = useState<string | null>(null);
  const [heard, setHeard] = useState("");
  const [error, setError] = useState<{ code: string; text: string } | null>(null);
  const [ask, setAsk] = useState<{ id: string; title: string; detail: string; tool: string } | null>(null);
  const [due, setDue] = useState<{ id: number; text: string; due_at: string; missed?: boolean }[]>([]);
  const [version, setVersion] = useState(0);
  const [text, setText] = useState("");
  const [files, setFiles] = useState<Attachment[]>([]);
  const [uploading, setUploading] = useState(0);
  const [aloud, setAloud] = useState(false);
  const [menu, setMenu] = useState(false);
  const [frame, setFrame] = useState({ w: innerWidth, h: innerHeight });
  useEffect(() => { const f = () => setFrame({ w: innerWidth, h: innerHeight }); addEventListener("resize", f); return () => removeEventListener("resize", f); }, []);
  const feed = useRef<HTMLDivElement>(null), picker = useRef<HTMLInputElement>(null), box = useRef<HTMLTextAreaElement>(null);
  const live = useRef<Live>(null!);
  const built = useRef<string | null>(null);

  const onEvent = useCallback((m: any) => {
    const patch = (f: (x: Msg) => Msg) => setMsgs((l) => { const i = l.findLastIndex((x) => x.role === "assistant" && x.live); return i < 0 ? l : l.with(i, f(l[i]!)); });
    switch (m.type) {
      case "state": setState(m.state); break;
      case "online": setOnline(m.online); setLost(!m.online); if (!m.online) { setState("idle"); setAsk(null); } break;
      case "mic": setMic(m.active); if (!m.active) setHeard(""); break;
      case "mic_muted": setError((e) => (m.muted ? { code: "mic_muted", text: errText("mic_muted", "") } : e?.code === "mic_muted" ? null : e)); break;
      case "playing": setPlaying(m.active); if (m.active) setError(null); break;
      case "conversation": setConv(m.id); break;
      case "stt_partial": setHeard(m.text); break;
      case "stt_final": setHeard(""); break;
      case "need_wake": setHeard(t("needWake")); setTimeout(() => setHeard((h) => (h === t("needWake") ? "" : h)), 3000); break;
      case "mic_silent": setError((e) => (m.silent ? { code: "mic_silent", text: errText("mic_silent", "") } : e?.code === "mic_silent" ? null : e)); break;
      case "unclear": setHeard(t("unclear")); setTimeout(() => setHeard((h) => (h === t("unclear") ? "" : h)), 2500); break;
      // Two halves of one sentence: the first bubble gives way to the whole.
      case "joined": setMsgs((l) => { const i = l.findLastIndex((x) => x.role === "user"); return i < 0 ? l : l.slice(0, i); }); break;
      // The server was replaced by another version: this page is out of date too.
      case "version": if (built.current && m.version && built.current !== m.version) location.reload(); built.current ??= m.version; break;
      case "speed": setSpeed(m); break;
      case "wake": navigator.vibrate?.(40); break;
      case "turn_start":
        setView("chat");
        setMsgs((l) => [...l.map((x) => ({ ...x, live: false })), ...(m.channel === "voice" ? [{ key: key(), role: "user" as const, text: m.text, channel: "voice" as const }] : []), { key: key(), role: "assistant", text: "", live: true }]);
        break;
      case "user_text": setMsgs((l) => l.map((x) => (x.role === "user" && x.text === m.from ? { ...x, text: m.text } : x))); break;
      case "delta": patch((x) => ({ ...x, text: x.text + m.text })); break;
      case "progress": patch((x) => ({ ...x, note: m.text })); break;
      case "tool": patch((x) => {
        const tools = [...(x.tools ?? [])];
        if (m.state === "start") tools.push({ name: m.name, state: "start" });
        else { const i = tools.findIndex((y) => y.name === m.name && y.state === "start"); if (i >= 0) tools[i] = { name: m.name, state: m.state }; }
        return { ...x, tools };
      }); break;
      case "sources": patch((x) => ({ ...x, sources: [...(x.sources ?? []), ...m.sources.filter((s: any) => !x.sources?.some((y) => y.url === s.url))] })); break;
      case "turn_end":
        setMsgs((l) => l.map((x) => (x.live ? { ...x, live: false, interrupted: m.interrupted, tools: x.tools?.map((y) => (y.state === "start" ? { ...y, state: "error" } : y)) } : x)).filter((x) => x.role === "user" || x.text || x.tools?.length));
        setVersion((v) => v + 1);
        break;
      case "confirm": setAsk(m); break;
      case "confirm_done": setAsk((a) => (a?.id === m.id ? null : a)); break;
      case "reminder": setDue((l) => [...l.filter((x) => x.id !== m.id), m]); setVersion((v) => v + 1); navigator.vibrate?.([80, 60, 80]); break;
      case "error": setError({ code: m.code, text: errText(m.code, m.message) }); break;
    }
  }, []);
  live.current ??= new Live(onEvent);

  useEffect(() => {
    live.current.connect();
    api<Settings>("GET", "/api/settings").then(async (s) => {
      setUi(s.uiLanguage);
      // The clock, the plan and new reminders follow the place where the owner actually is.
      const here = Intl.DateTimeFormat().resolvedOptions().timeZone;
      if (s.autoTimezone && here && here !== s.timezone) s = await api<Settings>("PATCH", "/api/settings", { timezone: here }).catch(() => s);
      setZone(s.timezone); setSettings(s);
    }, (e) => setError({ code: "", text: say(e) }));
    void navigator.serviceWorker?.register("/sw.js").catch(() => {});
    if (import.meta.env.DEV) (window as any).live = live.current;
    const wake = () => { if (!document.hidden) live.current.wake(); };
    document.addEventListener("visibilitychange", wake); addEventListener("online", wake);
    return () => { document.removeEventListener("visibilitychange", wake); removeEventListener("online", wake); live.current.disconnect(); };
  }, []);
  useEffect(() => { const f = feed.current; if (f) f.scrollTop = f.scrollHeight; }, [msgs, heard, view]);
  useEffect(() => { const b = box.current; if (b) { b.style.height = "auto"; b.style.height = `${Math.min(b.scrollHeight, 160)}px`; } }, [text]);

  const shown: State = playing ? "speaking" : state === "speaking" ? "thinking" : state;
  const busy = shown === "thinking" || shown === "speaking";
  const toggleMic = async () => {
    setError(null);
    // Waiting only because of a video: one tap returns to ordinary listening.
    if (mic && state === "standby" && !settings?.wakeWord) { live.current.send({ type: "mic_on", standby: false }); return; }
    if (mic) return live.current.micOff();
    try { await live.current.micOn(!!settings?.wakeWord); } catch (e: any) { setError({ code: e.code, text: errText(e.code ?? "", e.message) }); }
  };
  const orbTap = () => { live.current.unlock(); if (busy) { live.current.stopPlayback(); live.current.send({ type: "interrupt" }); } else void toggleMic(); };
  const go = (v: View) => { setMenu(false); setView(v); };
  const submit = (said = text) => {
    const x = said.trim();
    if ((!x && !files.length) || uploading) return;
    live.current.unlock();
    setError(null);
    if (!live.current.send({ type: "text", text: x, attachments: files.map((f) => f.id), speak: aloud })) return setError({ code: "", text: t("offline") });
    setMsgs((l) => [...l, { key: key(), role: "user", text: x, attachments: files }]);
    setText(""); setFiles([]);
  };
  const fix = async (heard: string, meant: string) => {
    live.current.unlock();
    try { await api("POST", "/api/corrections", { heard, meant }); } catch (e) { return setError({ code: "", text: say(e) }); }
    setMsgs((l) => [...l, { key: key(), role: "user", text: meant }]);
    live.current.send({ type: "text", text: meant, speak: true });
  };
  const attach = async (list: FileList | File[]) => {
    for (const f of [...list].slice(0, 10)) {
      setUploading((n) => n + 1);
      try { const d = new FormData(); d.set("file", await shrink(f)); const a = await api<Attachment>("POST", "/api/files", d); setFiles((l) => [...l, a]); } catch (e) { setError({ code: "", text: say(e) }); } finally { setUploading((n) => n - 1); }
    }
  };
  const open = async (id: string | null) => {
    live.current.conversationId = id;
    live.current.send({ type: "open", conversationId: id });
    setConv(id); setView("chat"); setError(null);
    setMsgs(id ? (await api<any[]>("GET", `/api/conversations/${id}`)).map((m) => ({ ...m, key: key(), tools: m.tools?.map((name: string) => ({ name, state: "done" })) })) : []);
  };
  const change = async (p: Partial<Settings>) => { const s = await api<Settings>("PATCH", "/api/settings", p); setZone(s.timezone); setSettings(s); };
  if (!settings) return error ? <main className="gate"><p className="error">{error.text}</p></main> : null;

  const label = !online ? t(lost ? "offline" : "connecting") : t(shown);
  const chat = view === "chat", talking = msgs.length > 0;
  const hour = localHour();
  const hello = hour < 4 ? t("hello") : hour < 11 ? t("morning") : hour < 17 ? t("day") : t("evening");
  const nav = VIEWS.map((v) => <button key={v} className={view === v ? "on" : ""} aria-current={view === v ? "page" : undefined} onClick={() => go(v)}>{t(v as Key)}</button>);
  const { w, h } = frame, big = w >= 1000, short = Math.min(w, h);
  const place: Place = !chat ? (big ? { cx: 0.13, cy: 0.4, size: Math.min(0.42, (w * 0.25) / short) } : { cx: 0.5, cy: -0.4, size: 0.5 })
    : talking ? (big ? { cx: 0.5, cy: 0.245, size: 0.42 } : { cx: 0.5, cy: 0.165, size: Math.min(0.46, (h * 0.21) / short) })
    : big ? { cx: 0.5, cy: 0.405, size: 0.68 } : { cx: 0.5, cy: 0.3, size: Math.min(0.86, (h * 0.42) / short) };
  const hit = place.size * short * 0.64, under = place.cy * h + (place.size * short) / 2;
  return (
    <div className={`app ${chat ? (talking ? "talking" : "home") : "reading"}`} onDragOver={(e) => e.preventDefault()} onDrop={(e) => { e.preventDefault(); if (e.dataTransfer.files.length) void attach(e.dataTransfer.files); }}>
      <Core live={live.current} state={shown} offline={!online} place={place} />
      <button className="hit" style={{ left: place.cx * w - hit / 2, top: place.cy * h - hit / 2, width: hit, height: hit }} onClick={chat ? orbTap : () => go("chat")} aria-label={!chat ? t("chat") : busy ? t("tapToStop") : mic ? t("micOff") : t("tapToTalk")} />
      <header className="top">
        <button className="brand" onClick={() => go("chat")}>TajJarvis</button>
        <nav className="words" aria-label={t("menu")}>{nav}</nav>
        <button className="quiet burger" aria-expanded={menu} onClick={() => setMenu(!menu)}>{menu ? t("close") : t("menu")}</button>
      </header>
      {menu && <nav className="sheet" aria-label={t("menu")}>{nav}</nav>}
      {chat ? <>
        {big && w >= 1180 && <><LeftHud online={online} /><RightHud version={version} home={!talking} onSay={submit} speed={speed} /></>}
        <div className="desk" style={{ paddingTop: under }}>
          <p className={`readout ${shown}`} role="status">{label}</p>
          {talking ? <div className="feed" ref={feed}>{msgs.map((m) => <Message key={m.key} m={m} onFix={fix} />)}{heard && <div className="msg user hearing"><p>{heard}</p></div>}</div>
            : <div className="welcome"><h1>{hello}{settings.ownerName ? `, ${settings.ownerName}` : ""}</h1><p>{heard || (busy ? t("tapToStop") : mic ? "" : t("tapToTalk"))}</p>{w < 1180 && <Examples onSay={submit} />}</div>}
          <div className="dock">
            <UpdateNotice />
            {due.map((r) => <div key={r.id} className="notice remind" role="alert"><span><b>{r.text}</b><small>{r.missed ? `${t("missed")}: ` : ""}{formatDate(r.due_at, true)}</small></span><button className="quiet" onClick={() => setDue((l) => l.filter((x) => x.id !== r.id))}>{t("close")}</button></div>)}
            {ask && <div className="notice ask" role="alertdialog" aria-label={t("needsApproval")}><span><small>{t("needsApproval")}</small><b>{ask.title}</b><details><summary>{t("details")}</summary><pre>{ask.detail}</pre></details></span>
              <div className="bar"><button className="solid" onClick={() => live.current.send({ type: "confirm", id: ask.id, approve: true })}>{t("approve")}</button><button className="quiet" onClick={() => live.current.send({ type: "confirm", id: ask.id, approve: false })}>{t("decline")}</button></div></div>}
            {error && <div className="notice bad" role="alert"><span>{error.text}</span>{/no_|bad_/.test(error.code) && !/password/.test(error.code) && <button onClick={() => { setError(null); go("services"); }}>{t("openServices")}</button>}<button className="quiet" onClick={() => setError(null)}>{t("close")}</button></div>}
            {(files.length > 0 || uploading > 0) && <div className="atts">{files.map((f) => <span key={f.id} className="chip">{f.name}<button onClick={() => setFiles((l) => l.filter((x) => x.id !== f.id))}><Icon name="close" size={14} /><span className="sr">{t("delete")}</span></button></span>)}{uploading > 0 && <span className="chip start">{t("uploading")}</span>}</div>}
            <form className="composer" onSubmit={(e) => { e.preventDefault(); submit(); }}>
              <button type="button" className="quiet" aria-label={t("attach")} title={t("attach")} onClick={() => picker.current?.click()}><Icon name="clip" /></button>
              <input ref={picker} type="file" hidden multiple accept="image/*,video/*,audio/*,.pdf,.docx,.txt,.md,.csv,.json,.srt" onChange={(e) => { if (e.target.files) void attach(e.target.files); e.target.value = ""; }} />
              <textarea ref={box} rows={1} value={text} placeholder={t("placeholder")} aria-label={t("placeholder")} onChange={(e) => setText(e.target.value)} onPaste={(e) => { if (e.clipboardData.files.length) { e.preventDefault(); void attach(e.clipboardData.files); } }}
                onKeyDown={(e) => { if (e.key === "Enter" && !e.shiftKey && !e.nativeEvent.isComposing && matchMedia("(hover:hover)").matches) { e.preventDefault(); submit(); } }} />
              <button type="button" className={`quiet ${aloud ? "lit" : ""}`} aria-pressed={aloud} aria-label={t("readAloud")} title={t("readAloud")} onClick={() => { live.current.unlock(); setAloud(!aloud); }}><Icon name="sound" /></button>
              {talking && <button type="button" className="quiet" aria-label={t("newChat")} title={t("newChat")} onClick={() => void open(null)}><Icon name="plus" /></button>}
              {text.trim() || files.length ? <button className="primary round" aria-label={t("send")}><Icon name="send" /></button>
                : busy ? <button type="button" className="primary round" aria-label={t("tapToStop")} onClick={orbTap}><Icon name="stop" /></button>
                : <button type="button" className={`round ${mic ? "live" : "primary"}`} aria-label={mic ? t("micOff") : t("micOn")} aria-pressed={mic} onClick={() => void toggleMic()}><Icon name="mic" /></button>}
            </form>
          </div>
        </div>
      </> : <main className="side">{view === "history" ? <History open={(id) => void open(id)} current={conv} onDeleted={(id) => { if (id === conv) { void open(null); setView("history"); } }} />
          : view === "plan" ? <Plan version={version} /> : view === "documents" ? <Documents version={version} /> : view === "memory" ? <Memory version={version} />
          : view === "services" ? <Services /> : <SettingsPanel live={live.current} settings={settings} change={change} />}</main>}
    </div>
  );
}

function Root() {
  const [st, set] = useState<{ initialized: boolean; authenticated: boolean } | null>(null);
  const [err, setErr] = useState("");
  const load = () => { api("GET", "/api/status").then((s) => { setUi(s.uiLanguage); set(s); setErr(""); }, (e) => setErr(say(e))); };
  useEffect(() => { load(); const out = () => set((s) => (s ? { ...s, authenticated: false } : s)); addEventListener("jarvis:signed-out", out); return () => removeEventListener("jarvis:signed-out", out); }, []);
  if (err) return <main className="gate"><div><p className="error">{err}</p><button onClick={load}>↻</button></div></main>;
  if (!st) return null;
  return st.authenticated ? <App /> : <Gate initialized={st.initialized} onIn={load} />;
}

createRoot(document.getElementById("root")!).render(<Root />);
