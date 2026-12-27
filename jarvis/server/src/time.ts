/** Local wall-clock <-> UTC conversions without a date library. */

const parts = (d: Date, tz: string) => {
  const p = Object.fromEntries(
    new Intl.DateTimeFormat("en-CA", {
      timeZone: tz, hourCycle: "h23", year: "numeric", month: "2-digit", day: "2-digit",
      hour: "2-digit", minute: "2-digit", second: "2-digit", weekday: "long",
    }).formatToParts(d).map((x) => [x.type, x.value]),
  );
  return p as Record<"year" | "month" | "day" | "hour" | "minute" | "second" | "weekday", string>;
};

export function toLocal(d: Date, tz: string): { date: string; time: string; weekday: string } {
  const p = parts(d, tz);
  return { date: `${p.year}-${p.month}-${p.day}`, time: `${p.hour}:${p.minute}`, weekday: p.weekday };
}

function offsetMs(d: Date, tz: string): number {
  const p = parts(d, tz);
  return Date.UTC(+p.year, +p.month - 1, +p.day, +p.hour, +p.minute, +p.second) - Math.floor(d.getTime() / 1000) * 1000;
}

/** "2026-12-28T09:30" in `tz` -> the UTC instant. */
export function fromLocal(local: string, tz: string): Date {
  const m = /^(\d{4})-(\d{2})-(\d{2})[T ](\d{2}):(\d{2})/.exec(local);
  if (!m) throw new Error(`expected YYYY-MM-DDTHH:MM, got "${local}"`);
  const [y, mo, d, h, mi] = m.slice(1).map(Number) as [number, number, number, number, number];
  const guess = Date.UTC(y, mo - 1, d, h, mi);
  const check = new Date(guess);
  if (check.getUTCMonth() !== mo - 1 || check.getUTCDate() !== d || h > 23 || mi > 59) throw new Error(`no such date or time: "${local}"`);
  const first = guess - offsetMs(new Date(guess), tz);
  return new Date(guess - offsetMs(new Date(first), tz));
}

export const REPEATS = ["none", "daily", "weekdays", "weekly", "monthly", "yearly"] as const;
export type Repeat = (typeof REPEATS)[number];

/** Next occurrence after `after`, keeping the same local clock time across DST changes. */
export function nextOccurrence(due: Date, repeat: Repeat, tz: string, after: Date): Date | null {
  if (repeat === "none") return null;
  const start = toLocal(due, tz);
  const [y, m, d] = start.date.split("-").map(Number) as [number, number, number];
  for (let i = 1; i < 5000; i++) {
    let c: Date;
    if (repeat === "monthly" || repeat === "yearly") {
      const months = repeat === "monthly" ? i : i * 12;
      const last = new Date(Date.UTC(y, m - 1 + months + 1, 0)).getUTCDate();
      c = new Date(Date.UTC(y, m - 1 + months, Math.min(d, last))); // 31 Jan -> 28 Feb, not 3 Mar
    } else {
      c = new Date(Date.UTC(y, m - 1, d + i * (repeat === "weekly" ? 7 : 1)));
      if (repeat === "weekdays" && (c.getUTCDay() === 0 || c.getUTCDay() === 6)) continue;
    }
    const at = fromLocal(`${c.toISOString().slice(0, 10)}T${start.time}`, tz);
    if (at > after) return at;
  }
  return null;
}
