import DOMPurify from "dompurify";
import { marked } from "marked";
import { type ReactNode, useEffect, useMemo, useRef, useState } from "react";
import { ApiError } from "./api";
import { errText, t } from "./i18n";

const P: Record<string, string> = {
  chat: "M4 5h16v11H9l-5 4z", history: "M12 7v5l3 2M4 12a8 8 0 1 0 2.5-5.8M4 4v4h4", plan: "M5 6h14v14H5zM5 10h14M9 3v4M15 3v4", documents: "M7 3h7l4 4v14H7zM14 3v4h4M10 12h5M10 16h5",
  memory: "M12 4a5 5 0 0 0-5 5 4 4 0 0 0 1 7.6V18a2.5 2.5 0 0 0 4 2 2.5 2.5 0 0 0 4-2v-1.400A4 4 0 0 0 17 9a5 5 0 0 0-5-5zM12 4v16", services: "M9 3v5M15 3v5M6 8h12v3a6 6 0 0 1-12 0zM12 17v4",
  settings: "M4 7h9M17 7h3M4 17h3M11 17h9M15 4.500v5M9 14.500v5", mic: "M12 3a3 3 0 0 1 3 3v5a3 3 0 0 1-6 0V6a3 3 0 0 1 3-3zM5.500 11a6.500 6.500 0 0 0 13 0M12 17.500V21", send: "M5 12h13M12 5l7 7-7 7", stop: "M7 7h10v10H7z",
  clip: "M20 11l-8.500 8.500a5 5 0 0 1-7-7L13 4a3.300 3.300 0 0 1 4.700 4.700L9.200 17.200a1.700 1.700 0 0 1-2.400-2.400L14.500 7", plus: "M12 5v14M5 12h14", close: "M6 6l12 12M18 6L6 18", sound: "M4 10v4h4l5 4V6L8 10zM16.500 9a4 4 0 0 1 0 6M19 6.500a8 8 0 0 1 0 11", check: "M5 12.500l4.500 4.500L19 7.500", bell: "M6 16V11a6 6 0 0 1 12 0v5l1.500 2h-15zM10 21h4",
};
export const Icon = ({ name, size = 22 }: { name: string; size?: number }) => (
  <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" strokeLinejoin="round" aria-hidden><path d={P[name]} /></svg>
);

export type Look = "auto" | "day" | "night";
export const getLook = (): Look => (localStorage.getItem("look") as Look) ?? "auto";
export function applyLook(look: Look = getLook()): void {
  localStorage.setItem("look", look);
  if (look === "auto") delete document.documentElement.dataset.look; else document.documentElement.dataset.look = look;
}

export const say = (e: unknown): string => {
  const x = e as ApiError & { code?: string };
  return errText(x.code ?? "internal", x.message ?? String(e));
};

export function Markdown({ text }: { text: string }) {
  const html = useMemo(() => {
    const d = new DOMParser().parseFromString(DOMPurify.sanitize(marked.parse(text, { async: false, gfm: true, breaks: true }), { FORBID_TAGS: ["img", "style", "form", "input"], FORBID_ATTR: ["style"] }), "text/html");
    d.querySelectorAll("a").forEach((a) => { a.target = "_blank"; a.rel = "noopener noreferrer"; });
    d.querySelectorAll("table").forEach((x) => { const w = d.createElement("div"); w.className = "scroll-x"; x.replaceWith(w); w.append(x); });
    return d.body.innerHTML;
  }, [text]);
  return <div className="md" dangerouslySetInnerHTML={{ __html: html }} />;
}

/** Two taps to delete: no modal, no accident. */
export function DeleteButton({ onDelete, label }: { onDelete(): void; label?: string }) {
  const [armed, arm] = useState(false);
  const timer = useRef(0);
  useEffect(() => () => clearTimeout(timer.current), []);
  return (
    <button type="button" className={`quiet danger ${armed ? "armed" : ""}`} onClick={(e) => {
      e.stopPropagation();
      if (armed) { arm(false); return onDelete(); }
      arm(true); timer.current = window.setTimeout(() => arm(false), 3000);
    }}>{armed ? t("confirmDelete") : (label ?? t("delete"))}</button>
  );
}

export function useLoad<T>(load: () => Promise<T>, deps: unknown[] = []) {
  const [data, set] = useState<T | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [n, bump] = useState(0);
  useEffect(() => {
    let on = true;
    load().then((d) => { if (on) { set(d); setError(null); } }, (e) => { if (on) setError(say(e)); });
    return () => { on = false; };
  }, [...deps, n]);
  return { data, error, reload: () => bump((x) => x + 1), set };
}

export const Page = ({ title, actions, children }: { title: string; actions?: ReactNode; children: ReactNode }) => (
  <section className="page"><header className="page-head"><h1>{title}</h1>{actions}</header>{children}</section>
);
export const Field = ({ label, hint, children }: { label: string; hint?: string; children: ReactNode }) => (
  <label className="field"><span>{label}</span>{children}{hint && <small>{hint}</small>}</label>
);
export const Toggle = ({ label, hint, value, onChange }: { label: string; hint?: string; value: boolean; onChange(v: boolean): void }) => (
  <label className="toggle"><span>{label}{hint && <small>{hint}</small>}</span><input type="checkbox" role="switch" checked={value} onChange={(e) => onChange(e.target.checked)} /></label>
);
export const Choice = <T extends string>({ label, value, options, onChange }: { label: string; value: T; options: [T, string][]; onChange(v: T): void }) => (
  <Field label={label}><select value={value} onChange={(e) => onChange(e.target.value as T)}>{options.map(([v, l]) => <option key={v} value={v}>{l}</option>)}</select></Field>
);
