import { execFile } from "node:child_process";
import { statfs } from "node:fs/promises";
import os from "node:os";
import { promisify } from "node:util";

const exec = promisify(execFile);
export interface Vitals { cpu: number; memory: number; disk: number; battery: { percent: number; charging: boolean } | null; host: string }

const percent = (x: number): number => Math.round(Math.min(1, Math.max(0, x)) * 100);
let previous = os.cpus();

/** Share of processor time in use since the last call. */
function cpu(): number {
  const now = os.cpus();
  let idle = 0, total = 0;
  now.forEach((c, i) => {
    const was = previous[i]?.times;
    for (const k of Object.keys(c.times) as (keyof typeof c.times)[]) { const d = c.times[k] - (was?.[k] ?? 0); total += d; if (k === "idle") idle += d; }
  });
  previous = now;
  return total > 0 ? 1 - idle / total : 0;
}

export const parseMemory = (out: string): number | null => { const m = /free percentage:\s*(\d+)%/.exec(out); return m ? 1 - Number(m[1]) / 100 : null; };
export const parseBattery = (out: string): Vitals["battery"] => { const m = /(\d+)%;\s*([^;]+);/.exec(out); return m ? { percent: Number(m[1]), charging: /^(charging|charged|finishing charge|AC attached)/i.test(m[2]!.trim()) } : null; };

/** Real readings of the machine the server runs on. */
export async function vitals(): Promise<Vitals> {
  const mac = process.platform === "darwin";
  const run = async (file: string, args: string[]): Promise<string> => (await exec(file, args, { timeout: 4000 })).stdout;
  const [disk, mem, batt] = await Promise.all([
    statfs("/"),
    mac ? run("/usr/bin/memory_pressure", ["-Q"]).then(parseMemory, () => null) : null, // os.freemem ignores reclaimable cache on macOS
    mac ? run("/usr/bin/pmset", ["-g", "batt"]).then(parseBattery, () => null) : null,
  ]);
  return { cpu: percent(cpu()), memory: percent(mem ?? 1 - os.freemem() / os.totalmem()), disk: percent(1 - disk.bavail / disk.blocks), battery: batt, host: os.hostname().replace(/\.local$/, "") };
}
