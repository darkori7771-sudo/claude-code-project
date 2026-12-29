import crypto from "node:crypto";
import Anthropic from "@anthropic-ai/sdk";
import type { AttachmentStore } from "./files.ts";
import { now } from "./db.ts";
import { buildSystem, turnContext } from "./prompt.ts";
import type { Settings } from "./settings.ts";
import { isPersianScript } from "./speech/text.ts";
import { type ConfirmRequest, type Services, runTool, toolDefinitions } from "./tools.ts";

type Beta = Anthropic.Beta.BetaMessageParam;
type Block = Anthropic.Beta.BetaContentBlockParam;
/** Stored in place of file bytes; expanded to the same blocks on every request. */
type StoredBlock = Block | { type: "attachment"; id: string };

export interface Source { title: string; url: string }
export interface Display {
  text: string;
  attachments?: { id: string; name: string; kind: string }[];
  sources?: Source[];
  tools?: string[];
  interrupted?: boolean;
  channel?: "voice" | "text";
}
export type AgentEvent =
  | { type: "delta"; text: string }
  | { type: "tool"; name: string; state: "start" | "done" | "error" }
  | { type: "sources"; sources: Source[] }
  | { type: "progress"; text: string }
  | { type: "user_text"; from: string; text: string };

/** An error whose message is safe and useful to show to the owner. `code` is translated by the UI. */
export class UserError extends Error {
  constructor(readonly code: string, message: string) { super(message); }
}

const MAX_STEPS = 14;
const COMPACT_AFTER = 120_000;

export class Agent {
  constructor(private s: Services, private files: AttachmentStore) {}

  client = (): Anthropic => {
    const apiKey = this.s.vault.get("anthropic");
    if (!apiKey) throw new UserError("no_anthropic_key", "Claude API key is not configured");
    return new Anthropic({ apiKey, authToken: null, baseURL: this.s.config.anthropicBase ?? "https://api.anthropic.com" });
  };

  createConversation(): string {
    const id = crypto.randomUUID();
    const system = buildSystem(this.s.settings.get(), this.s.memory.list(), this.s.computer.enabled, this.s.dictionary.list());
    this.s.db.run("INSERT INTO conversations(id,system,tools,created_at,updated_at) VALUES(?,?,?,?,?)",
      id, system, JSON.stringify(toolDefinitions()), now(), now());
    return id;
  }

  /** An order the app carried out by itself. Claude sees it in the history like any other exchange. */
  record(conv: string, text: string, reply: string, channel: "voice" | "text", tool: string): void {
    this.repair(conv);
    const settings = this.s.settings.get();
    this.append(conv, "user", [{ type: "text", text: turnContext(settings, channel, false, new Date(), { computer: this.s.computer.enabled }) }, { type: "text", text }], { text, channel });
    this.append(conv, "assistant", [{ type: "text", text: reply }], { text: reply, channel, ...(tool ? { tools: [tool] } : {}) });
    this.s.db.run("UPDATE conversations SET title=? WHERE id=? AND (title IS NULL OR title='')", text.slice(0, 80), conv);
  }

  private append(conv: string, role: "user" | "assistant", content: StoredBlock[], display: Display | null): number {
    const { id } = this.s.db.run("INSERT INTO messages(conversation_id,role,content,display,created_at) VALUES(?,?,?,?,?)",
      conv, role, JSON.stringify(content), display && JSON.stringify(display), now());
    this.s.db.run("UPDATE conversations SET updated_at=? WHERE id=?", now(), conv);
    return id;
  }

  /**
   * Speech recognition occasionally writes Tajik in Persian script. The model reads that fine; the owner may not.
   * Only the on-screen text changes: the transcript sent to Claude stays as it was.
   */
  private async showInCyrillic(client: Anthropic, conv: string, id: number, text: string, emit: (e: AgentEvent) => void): Promise<void> {
    try {
      const m = await client.messages.create({
        model: "claude-haiku-5-5", max_tokens: 4000, thinking: { type: "adaptive" }, output_config: { effort: "low" },
        system: "The user message is Tajik speech that a recogniser wrote in Persian script. Rewrite it in standard Tajik Cyrillic (ғ ӣ қ ӯ ҳ ҷ), word for word. Do not translate, answer or explain. Output only the rewritten text.",
        messages: [{ role: "user", content: text }],
      });
      const out = m.content.flatMap((b) => (b.type === "text" ? [b.text] : [])).join("").trim();
      if (m.stop_reason !== "end_turn" || !out || isPersianScript(out)) return;
      const row = this.s.db.get<{ display: string }>("SELECT display FROM messages WHERE id=?", id);
      if (row) this.s.db.run("UPDATE messages SET display=? WHERE id=?", JSON.stringify({ ...JSON.parse(row.display), text: out }), id);
      this.s.db.run("UPDATE conversations SET title=? WHERE id=? AND title=?", out.slice(0, 80), conv, text.slice(0, 80));
      emit({ type: "user_text", from: text, text: out });
    } catch { /* cosmetic: the original stays on screen */ }
  }

  /** The transcript is append-only. Nothing already sent is ever rewritten or trimmed. */
  private history(conv: string): Beta[] {
    return this.s.db.all<{ role: "user" | "assistant"; content: string }>("SELECT role,content FROM messages WHERE conversation_id=? ORDER BY id", conv)
      .map((m) => ({
        role: m.role,
        content: (JSON.parse(m.content) as StoredBlock[]).flatMap((b): Block[] => (b.type === "attachment" ? this.files.blocks(b.id) : [b])),
      }));
  }

  /** If the server died while a tool ran, answer the dangling call: the API rejects a tool_use without a result. */
  private repair(conv: string): void {
    const last = this.s.db.get<{ role: string; content: string }>("SELECT role,content FROM messages WHERE conversation_id=? ORDER BY id DESC LIMIT 1", conv);
    if (last?.role !== "assistant") return;
    const open = (JSON.parse(last.content) as StoredBlock[]).filter((b) => b.type === "tool_use");
    if (open.length) {
      this.append(conv, "user", open.map((b) => ({
        type: "tool_result" as const, tool_use_id: b.id, is_error: true, content: "The app restarted before this finished. Its outcome is unknown.",
      })), null);
    }
  }

  /** Opens the connection while the last words are still being recognised. */
  warm(): void { void fetch(this.s.config.anthropicBase ?? "https://api.anthropic.com", { method: "HEAD", signal: AbortSignal.timeout(5000) }).then((r) => r.body?.cancel(), () => {}); }

  async run(opts: {
    conversationId: string; text: string; attachments?: string[]; channel: "voice" | "text"; signal: AbortSignal; confidence?: number;
    emit(e: AgentEvent): void; confirm(r: ConfirmRequest): Promise<boolean>;
  }): Promise<{ text: string; interrupted: boolean }> {
    const { conversationId: conv, signal, emit, channel } = opts;
    const client = this.client(); // fail before storing anything if there is no key
    const row = this.s.db.get("SELECT * FROM conversations WHERE id=?", conv);
    if (!row) throw new UserError("no_conversation", "conversation not found");
    const settings = this.s.settings.get();
    const system: Anthropic.Beta.BetaTextBlockParam[] = [{ type: "text", text: row.system, cache_control: { type: "ephemeral", ttl: "1h" } }]; // one person talks with long breaks
    const tools = JSON.parse(row.tools) as Anthropic.Beta.BetaToolUnion[];

    const last = this.s.db.get<{ display: string }>("SELECT display FROM messages WHERE conversation_id=? AND role='assistant' AND display IS NOT NULL ORDER BY id DESC LIMIT 1", conv);
    const wasInterrupted = !!last && !!(JSON.parse(last.display) as Display).interrupted;
    this.repair(conv);
    const atts = (opts.attachments ?? []).map((id) => this.files.info(id));
    const messageId = this.append(conv, "user", [
      { type: "text", text: turnContext(settings, channel, wasInterrupted, new Date(), { computer: this.s.computer.enabled, confidence: opts.confidence }) },
      ...atts.map((a) => ({ type: "attachment" as const, id: a.id })),
      ...(opts.text ? [{ type: "text" as const, text: opts.text }] : []),
    ], { text: opts.text, channel, ...(atts.length ? { attachments: atts } : {}) });
    if (!row.title) this.s.db.run("UPDATE conversations SET title=? WHERE id=?", (opts.text || atts[0]?.name || "…").slice(0, 80), conv);

    if (isPersianScript(opts.text)) void this.showInCyrillic(client, conv, messageId, opts.text, emit);

    let container: string | null = row.container_id;
    let compaction = !!row.compaction || row.last_input_tokens > COMPACT_AFTER;
    if (compaction && !row.compaction) this.s.db.run("UPDATE conversations SET compaction=1 WHERE id=?", conv);
    let full = "";
    let parseRetries = 0;

    for (let step = 0; step < MAX_STEPS; step++) {
      let partial = "";
      const usedTools: string[] = [];
      const stream = client.beta.messages.stream(this.request(settings, channel, system, tools, this.history(conv), container, compaction), { signal });
      stream.on("streamEvent", (ev) => {
        if (ev.type === "content_block_delta" && ev.delta.type === "text_delta") {
          partial += ev.delta.text;
          emit({ type: "delta", text: ev.delta.text });
        } else if (ev.type === "content_block_start" && (ev.content_block.type === "tool_use" || ev.content_block.type === "server_tool_use")) {
          const name = ev.content_block.name;
          if (name === "web_search" || name === "web_fetch" || ev.content_block.type === "tool_use") {
            usedTools.push(name);
            emit({ type: "tool", name, state: "start" });
          }
        } else if (ev.type === "content_block_stop") {
          const n = usedTools.at(-1);
          if (n === "web_search" || n === "web_fetch") emit({ type: "tool", name: n, state: "done" });
        }
      });

      let msg: Anthropic.Beta.BetaMessage;
      try {
        msg = await stream.finalMessage();
      } catch (e) {
        if (signal.aborted) return this.saveInterrupted(conv, partial, full, channel);
        if (e instanceof Anthropic.APIError) throw explain(e);
        if (partial || parseRetries++ >= 2) throw new UserError("connection_lost", "The connection to Claude was lost mid-reply");
        continue; // unparseable tool input: ask again, nothing was stored
      }
      parseRetries = 0;

      const u = msg.usage;
      const inputTokens = u.input_tokens + (u.cache_read_input_tokens ?? 0) + (u.cache_creation_input_tokens ?? 0);
      container = msg.container?.id ?? container;
      this.s.db.run("UPDATE conversations SET container_id=?, last_input_tokens=? WHERE id=?", container, inputTokens, conv);

      if (msg.stop_reason === "refusal") throw new UserError("refused", "Claude declined this request for safety reasons");
      if ((msg.stop_reason as string) === "schema_enforcement_failed") throw new UserError("bad_output", "Claude returned malformed output");

      const text = msg.content.flatMap((b) => (b.type === "text" ? [b.text] : [])).join("");
      const sources = collectSources(msg.content);
      if (sources.length) emit({ type: "sources", sources });
      full += text;
      const calls = msg.content.filter((b): b is Anthropic.Beta.BetaToolUseBlock => b.type === "tool_use");
      // A call cut off by max_tokens may look complete, so it is neither stored nor run.
      const truncatedCall = calls.length > 0 && msg.stop_reason !== "tool_use";
      const content = truncatedCall ? (text ? [{ type: "text" as const, text }] : []) : (msg.content as Block[]);
      if (content.length) {
        this.append(conv, "assistant", content, text || usedTools.length
          ? { text, channel, ...(sources.length ? { sources } : {}), ...(usedTools.length ? { tools: usedTools } : {}) } : null);
      }
      if (truncatedCall) throw new UserError("truncated", "The reply was too long and an action was cut off. It was not performed.");
      if (msg.stop_reason === "pause_turn") continue;
      if (msg.stop_reason !== "tool_use") return { text: full, interrupted: false };

      // End the sentence now, so voice says "one moment" before a slow tool and not after it.
      if (text) { full += "\n"; emit({ type: "delta", text: "\n" }); }
      const results = await Promise.all(calls.map(async (c): Promise<Anthropic.Beta.BetaToolResultBlockParam> => {
        const r = signal.aborted
          ? { content: "Interrupted by the owner before this ran.", isError: true }
          : await runTool(c.name, c.input, { conversationId: conv, signal, confirm: opts.confirm, progress: (text) => emit({ type: "progress", text }) }, this.s);
        emit({ type: "tool", name: c.name, state: r.isError ? "error" : "done" });
        return { type: "tool_result", tool_use_id: c.id, content: r.content, is_error: r.isError };
      }));
      this.append(conv, "user", results, null);
      if (signal.aborted) return this.saveInterrupted(conv, "", full, channel);
    }
    throw new UserError("too_many_steps", "The task needed too many steps and was stopped");
  }

  private saveInterrupted(conv: string, partial: string, full: string, channel: "voice" | "text") {
    this.append(conv, "assistant", [{ type: "text", text: partial.trim() || "…" }], { text: partial.trim(), interrupted: true, channel });
    return { text: full + partial, interrupted: true };
  }

  private request(
    s: Settings, channel: "voice" | "text", system: Anthropic.Beta.BetaTextBlockParam[], tools: Anthropic.Beta.BetaToolUnion[],
    messages: Beta[], container: string | null, compaction: boolean,
  ): Anthropic.Beta.MessageCreateParamsStreaming {
    const betas: string[] = [];
    // Haiku has no server-side fallback model.
    const fallbacks = !s.model.includes("haiku");
    if (fallbacks) betas.push("server-side-fallback-2026-07-01");
    if (compaction) betas.push("compact-2026-01-12");
    return {
      model: s.model,
      max_tokens: 32_000,
      stream: true,
      system, tools, messages,
      cache_control: { type: "ephemeral" },
      thinking: { type: "adaptive" },
      output_config: { effort: channel === "voice" ? s.voiceEffort : s.textEffort },
      ...(container ? { container } : {}),
      ...(fallbacks ? { fallbacks: "default" as const } : {}),
      ...(compaction ? { context_management: { edits: [{ type: "compact_20260112" as const }] } } : {}),
      ...(betas.length ? { betas } : {}),
    };
  }
}

function collectSources(content: Anthropic.Beta.BetaContentBlock[]): Source[] {
  const out = new Map<string, Source>();
  for (const b of content) {
    if (b.type !== "text") continue;
    for (const c of b.citations ?? []) {
      if (c.type === "web_search_result_location" && /^https?:/.test(c.url)) out.set(c.url, { url: c.url, title: c.title ?? c.url });
    }
  }
  return [...out.values()];
}

export function explain(e: InstanceType<typeof Anthropic.APIError>): UserError {
  if (e instanceof Anthropic.AuthenticationError) return new UserError("bad_anthropic_key", "Claude rejected the API key");
  if (e instanceof Anthropic.PermissionDeniedError) return new UserError("anthropic_forbidden", `Claude denied access: ${e.message}`);
  if (e instanceof Anthropic.RateLimitError) return new UserError("rate_limited", "Claude's rate limit was reached. Try again in a minute");
  if (e instanceof Anthropic.APIConnectionError) return new UserError("offline", "Cannot reach the Claude API");
  if (e instanceof Anthropic.InternalServerError) return new UserError("claude_down", "Claude is temporarily unavailable");
  return new UserError("claude_error", `Claude API error: ${e.message}`);
}
