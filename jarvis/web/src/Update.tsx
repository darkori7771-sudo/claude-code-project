import { useEffect, useState } from "react";
import { api } from "./api";
import { formatDate, t } from "./i18n";

interface Info { available: boolean; running: { commit: string; date: string } | null; newer: number; failed?: boolean }
const HOUR = 3600_000;

function useUpdate() {
  const [info, setInfo] = useState<Info | null>(null);
  const [state, setState] = useState<"idle" | "busy" | "slow">("idle");
  useEffect(() => {
    const look = () => { if (!document.hidden) api<Info>("GET", "/api/update").then(setInfo, () => {}); };
    look();
    const id = setInterval(look, HOUR);
    return () => clearInterval(id);
  }, []);
  // A successful update replaces the server, and the page reloads when it reconnects.
  const run = () => { setState("busy"); api("POST", "/api/update").then(() => setTimeout(() => setState("slow"), 240_000), () => setState("slow")); };
  return { info, state, run };
}

export function UpdateNotice() {
  const { info, state, run } = useUpdate();
  if (!info?.newer && state === "idle") return null;
  return <div className={`notice ${state === "slow" ? "bad" : "remind"}`} role="status"><span><b>{state === "busy" ? t("updBusy") : state === "slow" ? t("updSlow") : t("updNew")}</b></span>{state === "idle" && <button className="solid" onClick={run}>{t("updDo")}</button>}</div>;
}

export function VersionLine() {
  const { info, state, run } = useUpdate();
  if (!info?.running) return null;
  return <p className="lead">{t("version")}: {formatDate(info.running.date, true)} ({info.running.commit}). {state === "busy" ? t("updBusy") : state === "slow" ? t("updSlow") : info.failed ? t("updFail") : info.newer ? <button className="solid" onClick={run}>{t("updDo")}</button> : t("updOk")}</p>;
}
