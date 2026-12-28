import type { Config } from "./config.ts";
import type { Db } from "./db.ts";
import type { Vault } from "./vault.ts";

export interface TelegramChat { id: string; title: string; username: string | null; kind: "channel" | "group" | "private" }

export class TelegramError extends Error {
  constructor(readonly code: "no_telegram" | "telegram_key" | "telegram_net" | "telegram_error", message: string) { super(message); }
}

/**
 * Sends through the owner's own Telegram bot. The bot learns where it may write by itself: from being added to a
 * channel or group, or from somebody writing to it. Error texts never contain the token, which is part of the address.
 */
export class Telegram {
  private offset = 0;
  constructor(private db: Db, private vault: Vault, private config: Config) {}

  chats(): TelegramChat[] {
    return this.db.all<TelegramChat>("SELECT id, title, username, kind FROM telegram_chats ORDER BY kind='private', title");
  }
  forget(id: string): void { this.db.run("DELETE FROM telegram_chats WHERE id=?", id); }
  /** A different bot has different chats. */
  reset(): void { this.db.run("DELETE FROM telegram_chats"); this.offset = 0; }

  private async call(method: string, params: object, signal?: AbortSignal): Promise<any> {
    const token = this.vault.get("telegram");
    if (!token) throw new TelegramError("no_telegram", "Telegram is not connected. The owner has to add a bot key from @BotFather in Services (Хизматҳо).");
    const limit = AbortSignal.timeout(20_000);
    let res: Response;
    try {
      res = await fetch(`${this.config.telegramBase}/bot${token}/${method}`, {
        method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify(params), redirect: "error",
        signal: signal ? AbortSignal.any([signal, limit]) : limit,
      });
    } catch {
      throw new TelegramError("telegram_net", signal?.aborted ? "Stopped before Telegram answered; the message may or may not have been sent." : "Telegram did not answer. Check the internet connection. If this was a message, it may or may not have been sent.");
    }
    const body = (await res.json().catch(() => null)) as any;
    if (res.status === 401 || res.status === 404) throw new TelegramError("telegram_key", "Telegram does not accept this bot key. Copy it again from @BotFather.");
    if (!body?.ok) throw new TelegramError("telegram_error", `Telegram: ${String(body?.description ?? `HTTP ${res.status}`).replaceAll(token, "…")}`);
    return body.result;
  }

  async name(): Promise<string> { return `@${(await this.call("getMe", {})).username}`; }

  /** Reads what happened to the bot since last time and updates the list of chats. */
  async discover(signal?: AbortSignal): Promise<TelegramChat[]> {
    for (let page = 0; page < 10; page++) {
      const updates: any[] = await this.call("getUpdates", { offset: this.offset, limit: 100, timeout: 0, allowed_updates: ["message", "channel_post", "my_chat_member"] }, signal);
      if (!updates.length) break;
      for (const u of updates) this.learn(u);
      this.offset = updates.at(-1).update_id + 1;
    }
    return this.chats();
  }

  private learn(u: any): void {
    const chat = (u.my_chat_member ?? u.channel_post ?? u.message)?.chat;
    if (!chat) return;
    const member = u.my_chat_member?.new_chat_member;
    if (member && (["left", "kicked"].includes(member.status) || (chat.type === "channel" && !member.can_post_messages))) return this.forget(String(chat.id));
    // A supergroup replaces the group it grew from.
    if (u.message?.migrate_to_chat_id) return this.forget(String(chat.id));
    const kind = chat.type === "channel" ? "channel" : chat.type === "private" ? "private" : "group";
    const title = chat.title ?? [chat.first_name, chat.last_name].filter(Boolean).join(" ");
    this.db.run("INSERT INTO telegram_chats(id,title,username,kind) VALUES(?,?,?,?) ON CONFLICT(id) DO UPDATE SET title=excluded.title, username=excluded.username, kind=excluded.kind",
      String(chat.id), title || chat.username || String(chat.id), chat.username ?? null, kind);
  }

  async send(chat: TelegramChat, text: string, signal?: AbortSignal): Promise<{ message_id: number; link: string | null }> {
    const m = await this.call("sendMessage", { chat_id: chat.id, text }, signal);
    return { message_id: m.message_id, link: chat.username && chat.kind !== "private" ? `https://t.me/${chat.username}/${m.message_id}` : null };
  }
}

const plain = (s: string): string => s.normalize("NFC").toLowerCase().replace(/^@/, "").trim();
/** Exact title, @name or id only: a message must never go to a similar chat by guess. */
export function findChat(chats: TelegramChat[], to: string): TelegramChat | null {
  const hits = chats.filter((c) => c.id === to.trim() || plain(c.title) === plain(to) || (c.username && plain(c.username) === plain(to)));
  return hits.length === 1 ? hits[0]! : null;
}
