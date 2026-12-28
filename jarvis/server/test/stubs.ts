/**
 * Protocol stubs for tests only. They stand in for Claude, ElevenLabs and n8n so that our own logic can be
 * exercised offline. They prove nothing about the live services: that is what `npm run selftest` is for.
 */
import http from "node:http";
import type { AddressInfo } from "node:net";
import { WebSocketServer } from "ws";

export type Reply = { text?: string; tools?: { name: string; input: unknown; toolset?: string }[]; stop?: string; delayMs?: number; cite?: { url: string; title: string } };

const listen = (s: http.Server) => new Promise<string>((r) => s.listen(0, "127.0.0.1", () => r(`http://127.0.0.1:${(s.address() as AddressInfo).port}`)));

/** Checks the invariants the real API enforces and that we must never break. */
function validate(body: any): string | null {
  const ids = new Set<string>();
  const sets = new Map<string, string | undefined>();
  let open: string[] = [];
  for (const [i, m] of body.messages.entries()) {
    const results = (Array.isArray(m.content) ? m.content : (m.content = [{ type: "text", text: m.content }])).filter((b: any) => b.type === "tool_result").map((b: any) => b.tool_use_id);
    if (open.length && (m.role !== "user" || open.some((id) => !results.includes(id)))) return `messages.${i}: tool_use without tool_result`;
    if (results.some((id: string) => !ids.has(id))) return `messages.${i}: unexpected tool_result`;
    for (const b of m.content) {
      if (b.type === "tool_use") sets.set(b.id, b.toolset_name);
      if (b.type === "tool_result" && b.toolset_name !== sets.get(b.tool_use_id)) return `messages.${i}: toolset_name mismatch`;
    }
    open = m.role === "assistant" ? m.content.filter((b: any) => b.type === "tool_use").map((b: any) => b.id) : [];
    open.forEach((id) => ids.add(id));
    if (!m.content.length || m.content.some((b: any) => b.type === "text" && !b.text.trim())) return `messages.${i}: empty text`;
    if (m.content.some((b: any) => b.type === "attachment")) return `messages.${i}: unknown block type`;
  }
  if (body.messages[0]?.role !== "user" || body.messages.at(-1)?.role !== "user") return "must start and end with user";
  if ("temperature" in body || body.thinking?.type !== "adaptive") return "bad sampling or thinking";
  return null;
}

export async function claudeStub(script: (body: any, n: number) => Reply) {
  const requests: any[] = [];
  const server = http.createServer(async (req, res) => {
    let raw = "";
    for await (const c of req) raw += c;
    if (req.headers.authorization !== "Bearer sk-test-claude") {
      res.writeHead(401, { "content-type": "application/json" });
      return res.end(JSON.stringify({ type: "error", error: { type: "authentication_error", message: "invalid x-api-key" } }));
    }
    const body = JSON.parse(raw);
    const bad = validate(body);
    if (bad) {
      res.writeHead(400, { "content-type": "application/json" });
      return res.end(JSON.stringify({ type: "error", error: { type: "invalid_request_error", message: bad } }));
    }
    requests.push({ ...body, betaHeader: req.headers["anthropic-beta"] });
    const r = script(body, requests.length);
    if (!body.stream) {
      res.writeHead(200, { "content-type": "application/json" });
      return res.end(JSON.stringify({ id: "msg_x", type: "message", role: "assistant", model: body.model, content: [{ type: "text", text: r.text, citations: null }], stop_reason: "end_turn", stop_sequence: null, usage: { input_tokens: 1, output_tokens: 1 } }));
    }
    res.writeHead(200, { "content-type": "text/event-stream" });
    const ev = (type: string, d: object) => res.write(`event: ${type}\ndata: ${JSON.stringify({ type, ...d })}\n\n`);
    ev("message_start", { message: { id: `msg_${requests.length}`, type: "message", role: "assistant", model: body.model, content: [], stop_reason: null, stop_sequence: null, usage: { input_tokens: 10, output_tokens: 1 } } });
    let i = 0;
    ev("content_block_start", { index: i, content_block: { type: "thinking", thinking: "", signature: "" } });
    ev("content_block_delta", { index: i, delta: { type: "signature_delta", signature: `sig-${requests.length}` } });
    ev("content_block_stop", { index: i++ });
    if (r.text) {
      ev("content_block_start", { index: i, content_block: { type: "text", text: "", citations: null } });
      for (const w of r.text.match(/\S+\s*/g)!) {
        if (res.destroyed) return;
        ev("content_block_delta", { index: i, delta: { type: "text_delta", text: w } });
        if (r.delayMs) await new Promise((x) => setTimeout(x, r.delayMs));
      }
      if (r.cite) ev("content_block_delta", { index: i, delta: { type: "citations_delta", citation: { type: "web_search_result_location", cited_text: "x", encrypted_index: "e", ...r.cite } } });
      ev("content_block_stop", { index: i++ });
    }
    for (const [k, t] of (r.tools ?? []).entries()) {
      ev("content_block_start", { index: i, content_block: { type: "tool_use", id: `toolu_${requests.length}_${k}`, name: t.name, input: {}, ...(t.toolset ? { toolset_name: t.toolset } : {}) } });
      const j = JSON.stringify(t.input);
      ev("content_block_delta", { index: i, delta: { type: "input_json_delta", partial_json: j.slice(0, 7) } });
      ev("content_block_delta", { index: i, delta: { type: "input_json_delta", partial_json: j.slice(7) } });
      ev("content_block_stop", { index: i++ });
    }
    ev("message_delta", { delta: { stop_reason: r.stop ?? (r.tools ? "tool_use" : "end_turn"), stop_sequence: null }, usage: { output_tokens: 5 } });
    ev("message_stop", {});
    res.end();
  });
  return { url: await listen(server), requests, close: () => { server.closeAllConnections(); server.close(); } };
}

/** Message shapes follow the AsyncAPI specs on elevenlabs.io/docs (realtime STT, text-to-dialogue WebSocket). */
export async function elevenStub() {
  const said: string[] = [], ttsQueries: URLSearchParams[] = [], sttQueries: URLSearchParams[] = [];
  let sttSocket: any = null, batchText = "", batchSure = 0, lastUpload = "", audioBytes = 0;
  const server = http.createServer(async (req, res) => {
    const parts: Buffer[] = [];
    for await (const c of req) parts.push(c as Buffer);
    if (req.url === "/v1/speech-to-text") lastUpload = Buffer.concat(parts).toString("utf8");
    res.setHeader("content-type", "application/json");
    if (req.headers["xi-api-key"] !== "el-test-key") { res.statusCode = 401; return res.end("{}"); }
    if (req.url!.startsWith("/v2/voices")) return res.end(JSON.stringify({ voices: [{ voice_id: "f1", name: "Anna", labels: { gender: "female" } }, { voice_id: "m1", name: "Daler", labels: { gender: "male" } }] }));
    if (req.url!.startsWith("/v1/text-to-dialogue/stream?")) return res.end(); // a voice that says nothing
    if (req.url === "/v1/speech-to-text") return res.end(JSON.stringify({ text: batchText, words: batchText.split(" ").map((text) => ({ type: "word", text, logprob: batchSure })) }));
    res.statusCode = 404; res.end("{}");
  });
  const wss = new WebSocketServer({ server });
  wss.on("connection", (ws, req) => {
    const u = new URL(req.url!, "http://x");
    if (u.pathname.endsWith("/speech-to-text/realtime")) {
      sttSocket = ws; sttQueries.push(u.searchParams);
      ws.send(JSON.stringify({ message_type: "session_started", session_id: "s", config: {} }));
      ws.on("message", (d) => {
        const m = JSON.parse(d.toString());
        if (m.message_type !== "input_audio_chunk" || m.sample_rate !== 16000 || m.commit !== false) ws.send(JSON.stringify({ message_type: "input_error", error: "bad chunk" }));
        audioBytes += Buffer.from(m.audio_base_64, "base64").length;
      });
      return;
    }
    ttsQueries.push(u.searchParams);
    let first = true;
    ws.on("message", (d) => {
      const m = JSON.parse(d.toString());
      if (first) {
        first = false;
        if (m.voices?.length !== 1) return ws.send(JSON.stringify({ error: "invalid_voices", message: "exactly one voice", code: 1008 }));
        return;
      }
      for (const i of m.inputs ?? []) { said.push(i.text.trim()); ws.send(JSON.stringify({ audio: Buffer.alloc(4800).toString("base64") })); }
      if (m.close_socket) { ws.send(JSON.stringify({ is_final: true })); ws.close(1000); }
    });
  });
  return {
    url: await listen(server), said, ttsQueries, sttQueries,
    get audioBytes() { return audioBytes; },
    get lastUpload() { return lastUpload; },
    set batchText(t: string) { batchText = t; },
    set batchSure(v: number) { batchSure = v; },
    partial: (text: string) => sttSocket.send(JSON.stringify({ message_type: "partial_transcript", text, turn_probability: 0.1 })),
    commit: (text: string) => sttSocket.send(JSON.stringify({ message_type: "committed_transcript", text })),
    close: () => { for (const c of wss.clients) c.terminate(); server.closeAllConnections(); server.close(); },
  };
}

export async function hookStub(status = 200) {
  const calls: { body: any; headers: http.IncomingHttpHeaders }[] = [];
  const server = http.createServer(async (req, res) => {
    let raw = "";
    for await (const c of req) raw += c;
    calls.push({ body: JSON.parse(raw), headers: req.headers });
    res.statusCode = status;
    res.end(JSON.stringify({ delivered: status === 200 }));
  });
  return { url: await listen(server), calls, close: () => { server.closeAllConnections(); server.close(); } };
}

/** Shapes follow core.telegram.org/bots/api: getMe, getUpdates (offset confirms), sendMessage. */
export async function telegramStub(token: string) {
  let updates: any[] = [], next = 100;
  const sent: { chat_id: string; text: string }[] = [];
  const server = http.createServer(async (req, res) => {
    let raw = "";
    for await (const c of req) raw += c;
    const p = JSON.parse(raw || "{}"), method = req.url!.split("/").at(-1);
    const answer = (status: number, body: object) => { res.writeHead(status, { "content-type": "application/json" }); res.end(JSON.stringify(body)); };
    if (!req.url!.startsWith(`/bot${token}/`)) return answer(401, { ok: false, error_code: 401, description: "Unauthorized" });
    if (method === "getMe") return answer(200, { ok: true, result: { id: 1, is_bot: true, first_name: "Jarvis", username: "taj_jarvis_bot" } });
    if (method === "getUpdates") { updates = updates.filter((u) => u.update_id >= p.offset); return answer(200, { ok: true, result: updates }); }
    if (method === "sendMessage") {
      if (p.chat_id === "-1009") return answer(403, { ok: false, error_code: 403, description: "Forbidden: bot is not a member of the channel chat" });
      sent.push(p);
      return answer(200, { ok: true, result: { message_id: sent.length } });
    }
    answer(404, { ok: false, error_code: 404, description: "Not Found" });
  });
  return { url: await listen(server), sent, push: (u: object) => updates.push({ update_id: next++, ...u }), close: () => { server.closeAllConnections(); server.close(); } };
}

/** The part of a YouTube search page that is read, in the shape seen on 2026-12-28. */
export async function youtubeStub() {
  const asked: string[] = [];
  const video = (videoId: string, title: string, length?: string) => ({ videoRenderer: { videoId, title: { runs: [{ text: title }] }, ownerText: { runs: [{ text: "Канал" }] }, ...(length ? { lengthText: { simpleText: length } } : {}), viewCountText: { simpleText: "1,000 views" } } });
  const server = http.createServer((req, res) => {
    asked.push(new URL(req.url!, "http://x").searchParams.get("search_query")!);
    const data = { contents: [{ adSlotRenderer: {} }, video("short000001", "Кӯтоҳ", "0:16"), video("clip0000001", "Клипи тоҷикӣ </script>", "3:09"), video("clip0000002", "Дигар", "1:02:03")] };
    res.end(`<script>var ytInitialData = ${JSON.stringify(data).replace(/</g, "\\u003c")};</script>`);
  });
  return { url: await listen(server), asked, close: () => { server.closeAllConnections(); server.close(); } };
}
