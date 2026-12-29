import type Anthropic from "@anthropic-ai/sdk";
import { z } from "zod";
import { Computer, FOLDERS } from "./computer.ts";
import type { Config } from "./config.ts";
import type { Mac } from "./mac.ts";
import { operate } from "./operator.ts";
import type { Db } from "./db.ts";
import type { Dictionary } from "./dictionary.ts";
import { now } from "./db.ts";
import { CATEGORIES, type MemoryStore } from "./memory.ts";
import type { SettingsStore } from "./settings.ts";
import { search } from "./youtube.ts";
import { type Telegram, findChat } from "./telegram.ts";
import { REPEATS, fromLocal, toLocal } from "./time.ts";
import type { Vault } from "./vault.ts";

export interface ConfirmRequest { tool: string; title: string; detail: string }
export interface ToolContext {
  conversationId: string;
  signal: AbortSignal;
  /** Resolves true only if the owner approved. */
  confirm(req: ConfirmRequest): Promise<boolean>;
  /** Short notes on what a long task is doing. */
  progress?(text: string): void;
}
export interface Services { db: Db; vault: Vault; config: Config; settings: SettingsStore; memory: MemoryStore; computer: Computer; dictionary: Dictionary; mac: Mac; telegram: Telegram; claude(): Anthropic }

export class Declined extends Error {
  constructor() { super("The owner did not approve this action. It was NOT performed."); }
}

interface ToolDef<T extends z.ZodType> {
  name: string;
  description: string;
  input: T;
  run(input: z.infer<T>, ctx: ToolContext, s: Services): Promise<unknown> | unknown;
}
const tool = <T extends z.ZodType>(d: ToolDef<T>): ToolDef<any> => d;
const day = z.string().regex(/^\d{4}-\d{2}-\d{2}$/).describe("YYYY-MM-DD, owner's local date");

export interface Automation {
  id: number; name: string; description: string; url: string; auth_header: string | null;
  needs_confirm: number; enabled: number;
}

async function youtube(s: Services, path: string, params: Record<string, string>, signal: AbortSignal): Promise<any> {
  const key = s.vault.get("youtube");
  if (!key) throw new Error("YouTube is not connected. The owner has to add a YouTube Data API key in Settings → Services.");
  const res = await fetch(`${s.config.youtubeBase}/${path}?${new URLSearchParams(params)}`, {
    headers: { "x-goog-api-key": key }, signal: AbortSignal.any([signal, AbortSignal.timeout(20_000)]),
  });
  const body = (await res.json().catch(() => ({}))) as any;
  if (!res.ok) throw new Error(`YouTube API error ${res.status}: ${body?.error?.message ?? "unknown"}`);
  return body;
}

let operating = false;

export const TOOLS: ToolDef<any>[] = [
  // --- memory -------------------------------------------------------------
  tool({
    name: "remember",
    description: "Save one lasting fact about the owner to long-term memory. One self-contained sentence, in Tajik or the owner's language. To correct an existing memory, pass its id.",
    input: z.object({
      category: z.enum(CATEGORIES),
      content: z.string().min(3).max(500),
      replace_id: z.number().int().optional().describe("id of an outdated memory this one replaces"),
    }),
    run(i, _c, s) {
      if (i.replace_id !== undefined) {
        if (!s.memory.update(i.replace_id, i.content)) throw new Error(`no memory #${i.replace_id}`);
        return { saved: true, id: i.replace_id };
      }
      return { saved: true, id: s.memory.add(i.category, i.content).id };
    },
  }),
  tool({
    name: "recall",
    description: "Search long-term memory and past conversations by keywords. Use several likely word forms.",
    input: z.object({ query: z.string().min(2).max(200) }),
    run: (i, _c, s) => ({ memories: s.memory.search(i.query), conversations: s.memory.searchConversations(i.query) }),
  }),
  tool({
    name: "forget",
    description: "Permanently delete one memory by id, when the owner asks.",
    input: z.object({ id: z.number().int() }),
    run(i, _c, s) {
      if (!s.memory.remove(i.id)) throw new Error(`no memory #${i.id}`);
      return { deleted: true };
    },
  }),

  // --- reminders ----------------------------------------------------------
  tool({
    name: "create_reminder",
    description: "Schedule a reminder. It is delivered in the open app and as a push notification on devices where the owner enabled them.",
    input: z.object({
      text: z.string().min(1).max(300).describe("What to remind about, phrased for the owner"),
      local_time: z.string().regex(/^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}$/).describe("Owner's local time, YYYY-MM-DDTHH:MM"),
      repeat: z.enum(REPEATS).default("none"),
    }),
    run(i, _c, s) {
      const tz = s.settings.get().timezone;
      const due = fromLocal(i.local_time, tz);
      if (due.getTime() < Date.now() - 60_000) throw new Error(`${i.local_time} is in the past`);
      const { id } = s.db.run("INSERT INTO reminders(text,due_at,repeat,created_at) VALUES(?,?,?,?)", i.text, due.toISOString(), i.repeat, now());
      const push = s.db.get<{ n: number }>("SELECT count(*) n FROM push_subscriptions")!.n;
      return { id, scheduled_for: i.local_time, repeat: i.repeat, push_devices: push, ...(push ? {} : { note: "No device has push notifications enabled, so this reminder is shown only while the app is open." }) };
    },
  }),
  tool({
    name: "list_reminders",
    description: "List pending reminders.",
    input: z.object({}),
    run(_i, _c, s) {
      const tz = s.settings.get().timezone;
      return s.db.all("SELECT id,text,due_at,repeat FROM reminders WHERE status='pending' ORDER BY due_at LIMIT 100").map((r) => {
        const t = toLocal(new Date(r.due_at), tz);
        return { id: r.id, text: r.text, local_time: `${t.date}T${t.time}`, repeat: r.repeat };
      });
    },
  }),
  tool({
    name: "cancel_reminder",
    description: "Cancel a pending reminder by id.",
    input: z.object({ id: z.number().int() }),
    run(i, _c, s) {
      if (!s.db.run("UPDATE reminders SET status='cancelled' WHERE id=? AND status='pending'", i.id).changes) throw new Error(`no pending reminder #${i.id}`);
      return { cancelled: true };
    },
  }),

  // --- day planning -------------------------------------------------------
  tool({
    name: "add_tasks",
    description: "Add one or more tasks to the owner's plan.",
    input: z.object({
      tasks: z.array(z.object({
        title: z.string().min(1).max(200),
        notes: z.string().max(2000).default(""),
        day: day.optional(),
        time: z.string().regex(/^\d{2}:\d{2}$/).optional().describe("HH:MM start time"),
        priority: z.enum(["low", "normal", "high"]).default("normal"),
      })).min(1).max(30),
    }),
    run: (i, _c, s) => ({
      added: i.tasks.map((t: any) => ({
        id: s.db.run("INSERT INTO tasks(title,notes,day,time,priority,created_at,updated_at) VALUES(?,?,?,?,?,?,?)",
          t.title, t.notes, t.day ?? null, t.time ?? null, t.priority, now(), now()).id,
        title: t.title,
      })),
    }),
  }),
  tool({
    name: "list_tasks",
    description: "Read the owner's plan. With `day`: tasks for that day plus overdue and undated ones. Without: all open tasks.",
    input: z.object({ day: day.optional(), include_done: z.boolean().default(false) }),
    run: (i, _c, s) => s.db.all(
      `SELECT id,title,notes,day,time,priority,status FROM tasks WHERE (?1 OR status='open') AND (?2 IS NULL OR day IS NULL OR day=?2 OR (day<?2 AND status='open')) ORDER BY day IS NULL, day, time IS NULL, time LIMIT 200`,
      i.include_done ? 1 : 0, i.day ?? null,
    ),
  }),
  tool({
    name: "update_task",
    description: "Change a task: mark it done, move it, or edit it.",
    input: z.object({
      id: z.number().int(),
      title: z.string().min(1).max(200).optional(),
      notes: z.string().max(2000).optional(),
      day: day.nullable().optional(),
      time: z.string().regex(/^\d{2}:\d{2}$/).nullable().optional(),
      priority: z.enum(["low", "normal", "high"]).optional(),
      status: z.enum(["open", "done", "dropped"]).optional(),
    }),
    run(i, _c, s) {
      const { id, ...rest } = i;
      const cur = s.db.get("SELECT * FROM tasks WHERE id=?", id);
      if (!cur) throw new Error(`no task #${id}`);
      const n = { ...cur, ...Object.fromEntries(Object.entries(rest).filter(([, v]) => v !== undefined)) } as any;
      s.db.run("UPDATE tasks SET title=?,notes=?,day=?,time=?,priority=?,status=?,updated_at=? WHERE id=?", n.title, n.notes, n.day, n.time, n.priority, n.status, now(), id);
      return { id, title: n.title, day: n.day, time: n.time, status: n.status };
    },
  }),

  // --- documents ----------------------------------------------------------
  tool({
    name: "create_document",
    description: "Write a finished text (script, letter, article, plan, report) into the owner's document library, in Markdown. Pass `id` to replace an existing document.",
    input: z.object({
      title: z.string().min(1).max(200),
      kind: z.enum(["script", "letter", "article", "plan", "report", "note"]),
      content: z.string().min(1).max(200_000),
      id: z.number().int().optional(),
    }),
    run(i, _c, s) {
      if (i.id !== undefined) {
        if (!s.db.run("UPDATE documents SET title=?,kind=?,content=?,updated_at=? WHERE id=?", i.title, i.kind, i.content, now(), i.id).changes) throw new Error(`no document #${i.id}`);
        return { id: i.id, updated: true };
      }
      const { id } = s.db.run("INSERT INTO documents(title,kind,content,created_at,updated_at) VALUES(?,?,?,?,?)", i.title, i.kind, i.content, now(), now());
      return { id, created: true };
    },
  }),
  tool({
    name: "list_documents",
    description: "List documents in the owner's library.",
    input: z.object({}),
    run: (_i, _c, s) => s.db.all("SELECT id,title,kind,updated_at,length(content) AS characters FROM documents ORDER BY updated_at DESC LIMIT 100"),
  }),
  tool({
    name: "read_document",
    description: "Read a document from the owner's library.",
    input: z.object({ id: z.number().int() }),
    run(i, _c, s) {
      const d = s.db.get("SELECT id,title,kind,content FROM documents WHERE id=?", i.id);
      if (!d) throw new Error(`no document #${i.id}`);
      return d;
    },
  }),

  // --- the owner's computer --------------------------------------------------
  tool({
    name: "open_website",
    description: "Open a web page in the owner's browser on their Mac. To search inside a site, build its search address, e.g. https://www.youtube.com/results?search_query=… or https://www.google.com/search?q=…. For music, clips and any other video use `play_youtube` instead.",
    input: z.object({ url: z.string().min(3).max(2000), summary: z.string().min(2).max(200).describe("What is being opened, in the owner's language") }),
    async run(i, ctx, s) {
      const { url, known } = Computer.parse(i.url);
      if (s.computer.enabled && !known && !(await ctx.confirm({ tool: "Safari", title: i.summary, detail: url }))) throw new Declined();
      await s.computer.openUrl(url);
      return { opened: url };
    },
  }),
  tool({
    name: "play_youtube",
    description: "Find a video, song, clip or film on YouTube and start it in the owner's browser at once. Use it for every request to play, watch or listen to something. It needs no permission, no key and no screen control. Put artist, title, language or kind into the query, in the spelling used on YouTube; for an open request («ягон клип мон») choose something fitting yourself. To play another one, pass `video_id` from the list of others.",
    input: z.object({
      query: z.string().min(2).max(200),
      video_id: z.string().regex(/^[\w-]{11}$/).optional().describe("One of the ids returned earlier"),
      any: z.boolean().optional().describe("True when the owner left the choice open, so that the same video is not played every time"),
    }),
    async run(i, ctx, s) {
      if (!s.computer.enabled) throw new Error("Opening videos works only when JARVIS runs on the owner's Mac.");
      if (i.video_id) { await s.computer.playVideo(i.video_id, s.computer.nextVideos.find((v) => v.id === i.video_id)?.seconds ?? null); return { started: i.video_id }; }
      let found: Awaited<ReturnType<typeof search>> = [];
      try { found = await search(s.config.youtubeSite, i.query, ctx.signal); } catch (e) { ctx.signal.throwIfAborted(); console.error("[youtube]", (e as Error).message); }
      const fit = found.filter((v) => v.seconds === null || (v.seconds >= 60 && (!i.any || v.seconds < 900)));
      const best = (i.any ? fit[Math.floor(Math.random() * Math.min(5, fit.length))] : fit[0]) ?? found[0];
      if (!best) {
        await s.computer.openUrl(`https://www.youtube.com/results?${new URLSearchParams({ search_query: i.query })}`);
        return { started: false, opened: "the YouTube search page; the owner has to click a video" };
      }
      await s.computer.playVideo(best.id, best.seconds);
      const others = [...fit.filter((v) => v !== best), ...found.filter((v) => v !== best && !fit.includes(v))].slice(0, 6);
      s.computer.nextVideos = others;
      return { started: best, others };
    },
  }),
  tool({
    name: "stop_video",
    description: "Stop the video or song started with play_youtube by closing its tab.",
    input: z.object({}),
    async run(_i, _c, s) {
      const closed = await s.computer.stopVideos();
      if (!closed) throw new Error("No video was closed. Either none started by JARVIS is open, or the owner has not allowed TajJarvis to control the browser when macOS asked. set_volume with 0 silences the Mac.");
      return { closed };
    },
  }),
  tool({
    name: "open_app",
    description: "Open or bring to the front an application on the owner's Mac by its English name, e.g. Telegram, WhatsApp, Safari, Notes, Calendar, Music, Photos, Finder, System Settings, CapCut.",
    input: z.object({ name: z.string().min(1).max(60) }),
    async run(i, _c, s) { await s.computer.openApp(i.name); return { opened: i.name }; },
  }),
  tool({
    name: "open_folder",
    description: "Open one of the owner's standard folders in Finder.",
    input: z.object({ folder: z.enum(Object.keys(FOLDERS) as [keyof typeof FOLDERS]) }),
    async run(i, _c, s) { await s.computer.openFolder(i.folder); return { opened: i.folder }; },
  }),
  tool({
    name: "set_volume",
    description: "Set the Mac's output volume, 0 to 100. For «louder» or «quieter» without a number choose a sensible level.",
    input: z.object({ percent: z.number().min(0).max(100) }),
    async run(i, _c, s) { await s.computer.volume(i.percent); return { volume: i.percent }; },
  }),

  tool({
    name: "quit_app",
    description: "Quit an application on the owner's Mac politely; it may still ask the owner to save.",
    input: z.object({ name: z.string().min(1).max(60) }),
    async run(i, _c, s) { await s.mac.quit(i.name); return { asked_to_quit: i.name }; },
  }),
  tool({
    name: "operate_mac",
    description: "Carry out a multi-step task on the owner's Mac by looking at the screen and using mouse and keyboard, in any application or site: write a message in Telegram or WhatsApp, fill in a form, play a song, find something on a site, read what is on the screen. Slow (often a minute or more) and costs more, so use a direct tool when one is enough. It asks the owner by itself before sending, buying, deleting or posting. Only one task at a time.",
    input: z.object({ task: z.string().min(5).max(4000).describe("Complete instructions: the goal, application or site, exact names and texts, and what counts as done. The operator does not see this conversation.") }),
    async run(i, ctx, s) {
      if (!s.mac.available) throw new Error("This works only when JARVIS runs on the owner's Mac.");
      if (!s.settings.get().screenControl) throw new Error("Screen control is switched off. The owner can turn it on in Settings (Танзимот → Идораи Mac).");
      const may = await s.mac.info();
      if (!may.screenRecording || !may.accessibility) {
        // Bring the owner straight to the switch instead of describing the way.
        await s.mac.requestPermissions().catch(() => {});
        await s.computer.openPrivacy(may.screenRecording ? "accessibility" : "screen");
        throw new Error(`Not done yet: macOS has not allowed TajJarvis to ${[may.screenRecording ? "" : "see the screen", may.accessibility ? "" : "click and type"].filter(Boolean).join(" and to ")}. The right list is open on the owner's screen now. Tell them in one sentence to switch TajJarvis on there and repeat the request.`);
      }
      if (operating) throw new Error("Another screen task is still running.");
      operating = true;
      try { return { report: await operate(i.task, s.claude(), s, ctx) }; } finally { operating = false; }
    },
  }),

  // --- outside world ------------------------------------------------------
  tool({
    name: "send_telegram",
    description: "Post a message to a Telegram channel, group or person through the owner's bot. It appears under the bot's or the channel's name, not the owner's. The bot can write only where it was added, or to people who wrote to it first. Omit `to` to get the list of available chats without sending. To write to one of the owner's contacts from the owner personally, use operate_mac. The app asks the owner before sending.",
    input: z.object({
      to: z.string().max(200).optional().describe("Chat title, @name or id, exactly as in the list"),
      text: z.string().trim().max(4096).optional().describe("The finished message, plain text without markup"),
    }),
    async run(i, ctx, s) {
      const show = (l: ReturnType<Telegram["chats"]>) => l.map(({ id, title, username, kind }) => ({ id, title, username, kind }));
      const chats = await s.telegram.discover(ctx.signal);
      if (!chats.length) return "Nothing was sent. The bot has no chats yet: the owner has to add it to a channel as an administrator, or write to it.";
      if (!i.to) return { sent: false, chats: show(chats) };
      const chat = findChat(chats, i.to);
      if (!chat) throw new Error(`Nothing was sent: no single chat is called "${i.to}". Available: ${JSON.stringify(show(chats))}`);
      if (!i.text) throw new Error("Nothing was sent: the text is empty.");
      const where = `${chat.title}${chat.username ? ` (@${chat.username})` : ""}`;
      if (!(await ctx.confirm({ tool: "Telegram", title: `Telegram → ${where}: «${i.text.length > 280 ? `${i.text.slice(0, 280)}…` : i.text}»`, detail: i.text }))) throw new Declined();
      return { sent: true, to: where, ...(await s.telegram.send(chat, i.text, ctx.signal)) };
    },
  }),
  tool({
    name: "list_automations",
    description: "List the n8n automations the owner has connected (messages, calendar, CRM, posting and so on), with what each one does and which data it expects.",
    input: z.object({}),
    run(_i, _c, s) {
      const list = s.db.all<Automation>("SELECT * FROM automations WHERE enabled=1 ORDER BY name");
      return list.length
        ? list.map((a) => ({ name: a.name, description: a.description, asks_owner_first: !!a.needs_confirm }))
        : "No automations are connected. The owner can add n8n webhooks in the Services panel.";
    },
  }),
  tool({
    name: "run_automation",
    description: "Run one connected n8n automation. Call list_automations first to get the exact name and expected data. The app asks the owner to confirm when required. Report success only from the returned status and response.",
    input: z.object({
      name: z.string(),
      data: z.record(z.string(), z.unknown()).describe("JSON body for the webhook"),
      summary: z.string().min(3).max(300).describe("One sentence for the owner, in their language: exactly what will happen, to whom"),
    }),
    async run(i, ctx, s) {
      const a = s.db.get<Automation>("SELECT * FROM automations WHERE name=? AND enabled=1", i.name);
      if (!a) throw new Error(`no automation named "${i.name}"`);
      if (a.needs_confirm && !(await ctx.confirm({ tool: a.name, title: i.summary, detail: JSON.stringify(i.data, null, 2) }))) throw new Declined();
      const headers: Record<string, string> = { "content-type": "application/json" };
      if (a.auth_header) {
        const h = s.vault.decrypt(a.auth_header);
        const at = h.indexOf(":");
        headers[h.slice(0, at).trim()] = h.slice(at + 1).trim();
      }
      const res = await fetch(a.url, {
        method: "POST", headers, body: JSON.stringify(i.data), redirect: "error",
        signal: AbortSignal.any([ctx.signal, AbortSignal.timeout(60_000)]),
      });
      const text = (await res.text()).slice(0, 20_000);
      if (!res.ok) throw new Error(`automation "${a.name}" failed with HTTP ${res.status}: ${text.slice(0, 500)}`);
      return { http_status: res.status, response: text || "(empty)", note: "HTTP success means n8n accepted the request. The workflow's own result is in `response`, if it returns one." };
    },
  }),
  tool({
    name: "youtube_channel",
    description: "Real statistics for a YouTube channel and its recent videos (views, likes, comments, dates). Needs the owner's YouTube Data API key.",
    input: z.object({
      channel: z.string().min(2).max(100).describe("@handle, channel ID (UC…), or search words"),
      videos: z.number().int().min(1).max(50).default(15),
    }),
    async run(i, ctx, s) {
      const part = "snippet,statistics,contentDetails";
      const find = async (p: Record<string, string>) => (await youtube(s, "channels", { part, ...p }, ctx.signal)).items?.[0];
      let ch = /^UC[\w-]{22}$/.test(i.channel) ? await find({ id: i.channel }) : await find({ forHandle: i.channel.replace(/^@?/, "@") });
      if (!ch && !i.channel.startsWith("@")) {
        const hit = (await youtube(s, "search", { part: "snippet", type: "channel", maxResults: "1", q: i.channel }, ctx.signal)).items?.[0];
        if (hit) ch = await find({ id: hit.id.channelId });
      }
      if (!ch) throw new Error(`channel "${i.channel}" not found`);
      const list = await youtube(s, "playlistItems", { part: "contentDetails", playlistId: ch.contentDetails.relatedPlaylists.uploads, maxResults: String(i.videos) }, ctx.signal);
      const ids = (list.items ?? []).map((v: any) => v.contentDetails.videoId).join(",");
      const vids = ids ? await youtube(s, "videos", { part, id: ids }, ctx.signal) : { items: [] };
      const num = (x: unknown) => (x === undefined ? null : Number(x));
      return {
        channel: {
          title: ch.snippet.title, handle: ch.snippet.customUrl, created: ch.snippet.publishedAt,
          subscribers: ch.statistics.hiddenSubscriberCount ? null : num(ch.statistics.subscriberCount),
          views: num(ch.statistics.viewCount), videos: num(ch.statistics.videoCount),
        },
        recent_videos: vids.items.map((v: any) => ({
          title: v.snippet.title, url: `https://youtu.be/${v.id}`, published: v.snippet.publishedAt, duration: v.contentDetails.duration,
          views: num(v.statistics.viewCount), likes: num(v.statistics.likeCount), comments: num(v.statistics.commentCount),
        })),
        retrieved_at: now(),
      };
    },
  }),
];

const byName = new Map(TOOLS.map((t) => [t.name, t]));

/** Tool list for a new conversation. It is stored with the conversation and never changes for it. */
export function toolDefinitions(): Anthropic.Beta.BetaToolUnion[] {
  const own = TOOLS.map((t): Anthropic.Beta.BetaTool => {
    const { $schema: _drop, ...schema } = z.toJSONSchema(t.input, { io: "input" }) as Record<string, unknown>;
    return { name: t.name, description: t.description, input_schema: schema as Anthropic.Beta.BetaTool.InputSchema, eager_input_streaming: true };
  }).sort((a, b) => (a.name < b.name ? -1 : 1));
  return [
    ...own,
    { type: "web_search_20260318", name: "web_search", max_uses: 6 },
    { type: "web_fetch_20260318", name: "web_fetch", max_uses: 6, max_content_tokens: 30_000 },
  ];
}

export async function runTool(name: string, rawInput: unknown, ctx: ToolContext, s: Services): Promise<{ content: string; isError: boolean }> {
  const log = (outcome: string, detail: string | null) =>
    s.db.run("INSERT INTO actions(conversation_id,tool,input,outcome,detail,created_at) VALUES(?,?,?,?,?,?)",
      ctx.conversationId, name, JSON.stringify(rawInput ?? null).slice(0, 4000), outcome, detail?.slice(0, 1000) ?? null, now());
  const def = byName.get(name);
  if (!def) {
    log("error", "unknown tool");
    return { content: `Tool "${name}" does not exist in this version of the app.`, isError: true };
  }
  const parsed = def.input.safeParse(rawInput);
  if (!parsed.success) {
    log("invalid_input", z.prettifyError(parsed.error));
    return { content: JSON.stringify({ INVALID_INPUT: z.prettifyError(parsed.error), received: rawInput }), isError: true };
  }
  try {
    const out = await def.run(parsed.data, ctx, s);
    log("ok", null);
    return { content: typeof out === "string" ? out : JSON.stringify(out), isError: false };
  } catch (e) {
    const msg = e instanceof Error ? e.message : String(e);
    log(e instanceof Declined ? "declined" : ctx.signal.aborted ? "interrupted" : "error", msg);
    return { content: msg, isError: true };
  }
}
