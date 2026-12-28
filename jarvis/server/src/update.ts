import { execFile, spawn } from "node:child_process";
import fs from "node:fs";
import path from "node:path";
import { promisify } from "node:util";
import { ROOT } from "./config.ts";

const exec = promisify(execFile);
const git = async (...args: string[]): Promise<string> => (await exec("git", args, { cwd: ROOT, timeout: 25_000, env: { ...process.env, GIT_TERMINAL_PROMPT: "0" } })).stdout.trim();
const LAUNCHER = path.join(ROOT, "TajJarvis.command");

export interface Version { commit: string; date: string }

/** Updating from inside the app, for a copy that was cloned with git and is started by the launcher. */
export class Updater {
  readonly available = process.platform !== "win32" && fs.existsSync(LAUNCHER) && fs.existsSync(path.join(ROOT, "..", ".git"));
  /** Read once at start: it names the code that is running, not the files that may have changed since. */
  readonly running: Promise<Version | null> = this.available ? git("log", "-1", "--format=%h %cI").then((s) => ({ commit: s.split(" ")[0]!, date: s.split(" ")[1]! }), () => null) : Promise.resolve(null);

  async check(): Promise<{ available: boolean; running: Version | null; newer: number }> {
    const running = await this.running;
    if (!running) return { available: false, running: null, newer: 0 };
    await git("fetch", "--quiet");
    return { available: true, running, newer: Number(await git("rev-list", "--count", `${running.commit}..@{upstream}`)) };
  }

  /** The launcher pulls, builds, stops this process and starts the new one. A failed build leaves this one running. */
  start(dataDir: string): void {
    const { TAJJARVIS_UPDATED: _done, ...env } = process.env; // set by the launcher that started us; it would skip the download
    const log = fs.openSync(path.join(dataDir, "update.log"), "w", 0o600);
    spawn("/bin/bash", [LAUNCHER], { cwd: ROOT, detached: true, stdio: ["ignore", log, log], env: { ...env, TAJJARVIS_NO_OPEN: "1" } }).unref();
    fs.closeSync(log);
  }
}
