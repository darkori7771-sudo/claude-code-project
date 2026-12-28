import { type PushSubscription, type WebPushError, generateVAPIDKeys, sendNotification } from "web-push";
import type { Db } from "./db.ts";
import { now } from "./db.ts";
import type { SettingsStore } from "./settings.ts";
import { type Repeat, nextOccurrence } from "./time.ts";
import type { Vault } from "./vault.ts";

export interface Note { title: string; body: string; tag: string }

/** Web Push with a VAPID key pair generated on first run. */
export class Push {
  readonly publicKey: string;
  private privateKey: string;

  constructor(private db: Db, vault: Vault, private contact: string) {
    let stored = db.meta("vapid");
    if (stored) {
      try { vault.decrypt(stored); } catch { stored = null; } // master key changed
    }
    if (!stored) {
      stored = vault.encrypt(JSON.stringify(generateVAPIDKeys()));
      db.setMeta("vapid", stored);
      db.run("DELETE FROM push_subscriptions"); // they belong to the old key
    }
    ({ publicKey: this.publicKey, privateKey: this.privateKey } = JSON.parse(vault.decrypt(stored)));
  }

  subscribe(sub: PushSubscription): void {
    this.db.run("INSERT INTO push_subscriptions VALUES(?,?,?) ON CONFLICT(endpoint) DO UPDATE SET subscription=excluded.subscription", sub.endpoint, JSON.stringify(sub), now());
  }
  unsubscribe(endpoint: string): void { this.db.run("DELETE FROM push_subscriptions WHERE endpoint=?", endpoint); }

  /** Returns how many push services accepted the message. */
  async send(note: Note): Promise<number> {
    const subs = this.db.all<{ endpoint: string; subscription: string }>("SELECT endpoint,subscription FROM push_subscriptions");
    const results = await Promise.all(subs.map(async (s) => {
      try {
        await sendNotification(JSON.parse(s.subscription), JSON.stringify(note), {
          TTL: 3600, urgency: "high", timeout: 15_000, vapidDetails: { subject: this.contact, publicKey: this.publicKey, privateKey: this.privateKey },
        });
        return 1;
      } catch (e) {
        const code = (e as WebPushError).statusCode;
        if (code === 404 || code === 410) this.unsubscribe(s.endpoint);
        else console.error("[push]", code ?? "", (e as Error).message);
        return 0;
      }
    }));
    return results.reduce((a: number, b) => a + b, 0);
  }
}

export class Scheduler {
  private timer: NodeJS.Timeout | null = null;
  private busy = false;

  /** `broadcast` returns the number of open clients that received the reminder. */
  constructor(private db: Db, private settings: SettingsStore, private push: Pick<Push, "send">, private broadcast: (m: { type: "reminder"; id: number; text: string; due_at: string }) => number) {}

  start(): void {
    const tick = () => void this.tick().catch((e) => console.error("[scheduler]", e));
    this.timer = setInterval(tick, 10_000);
    tick();
  }
  stop(): void { if (this.timer) clearInterval(this.timer); }

  async tick(at = new Date()): Promise<void> {
    if (this.busy) return;
    this.busy = true;
    try {
      for (const r of this.db.all("SELECT * FROM reminders WHERE status='pending' AND due_at<=? ORDER BY due_at", at.toISOString())) {
        const next = nextOccurrence(new Date(r.due_at), r.repeat as Repeat, this.settings.get().timezone, at);
        // Advance first: a crash while sending must not repeat the reminder forever.
        this.db.run("UPDATE reminders SET status=?, due_at=?, last_fired_at=? WHERE id=?", next ? "pending" : "fired", next?.toISOString() ?? r.due_at, at.toISOString(), r.id);
        const open = this.broadcast({ type: "reminder", id: r.id, text: r.text, due_at: r.due_at });
        const pushed = await this.push.send({ title: "TajJarvis", body: r.text, tag: `reminder-${r.id}` });
        this.db.run("UPDATE reminders SET delivery=? WHERE id=?", open + pushed ? `app:${open} push:${pushed}` : "missed", r.id);
      }
    } catch (e) {
      console.error("[scheduler]", e);
    } finally { this.busy = false; }
  }
}
