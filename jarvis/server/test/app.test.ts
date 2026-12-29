import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { after, describe, test } from "node:test";
import WebSocket from "ws";
import { type App, buildApp } from "../src/app.ts";
import { Computer } from "../src/computer.ts";
import { Mac } from "../src/mac.ts";
import { claudeStub, elevenStub, hookStub, telegramStub, youtubeStub, type Reply } from "./stubs.ts";

const PASSWORD = "a-long-password";
const cleanups: (() => unknown)[] = [];
after(async () => { for (const c of cleanups.reverse()) await c(); });

async function start(script: (b: any, n: number) => Reply, opts: { eleven?: boolean; noKey?: boolean; https?: boolean; telegram?: string; youtube?: string } = {}) {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), "jarvis-test-"));
  const claude = await claudeStub(script);
  const eleven = await elevenStub();
  const env = { ...(opts.noKey ? {} : { ANTHROPIC_API_KEY: "sk-test-claude" }), ...(opts.eleven ? { ELEVENLABS_API_KEY: "el-test-key" } : {}) };
  const app = await buildApp({ host: "127.0.0.1", port: 0, dataDir: dir, webDir: "/nonexistent", publicUrl: null, masterKey: null, setupToken: "setup", speechUrl: null, elevenBase: eleven.url, elevenWebSocket: !opts.https, anthropicBase: claude.url, youtubeBase: "http://127.0.0.1:1", telegramBase: opts.telegram ?? "http://127.0.0.1:1", youtubeSite: opts.youtube ?? "http://127.0.0.1:1", computerControl: false }, env);
  const base = await app.server.listen({ host: "127.0.0.1", port: 0 });
  cleanups.push(async () => { await app.close(); claude.close(); eleven.close(); fs.rmSync(dir, { recursive: true, force: true }); });
  const setup = await fetch(`${base}/api/setup`, { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify({ token: "setup", password: PASSWORD }) });
  const cookie = setup.headers.get("set-cookie")!.split(";")[0]!;
  const api = async (method: string, url: string, body?: unknown) => {
    const r = await fetch(base + url, { method, headers: { cookie, ...(body ? { "content-type": "application/json" } : {}) }, body: body ? JSON.stringify(body) : undefined });
    return { status: r.status, body: (await r.json()) as any };
  };
  return { app, base, cookie, claude, eleven, api, dir };
}

class Client {
  events: any[] = [];
  audio: Buffer[] = [];
  private waiters: (() => void)[] = [];
  private constructor(readonly ws: WebSocket) {
    ws.on("message", (d: Buffer, bin) => { if (bin) this.audio.push(d); else this.events.push(JSON.parse(d.toString())); this.waiters.splice(0).forEach((w) => w()); });
  }
  static async open(base: string, cookie: string): Promise<Client> {
    const c = new Client(new WebSocket(`${base.replace("http", "ws")}/ws`, { headers: { cookie } }));
    await new Promise((r, j) => { c.ws.once("open", r); c.ws.once("error", j); });
    cleanups.push(() => c.ws.terminate());
    return c;
  }
  send(m: object): void { this.ws.send(JSON.stringify(m)); }
  async wait(pred: (e: any) => boolean, from = 0, ms = 4000): Promise<any> {
    const until = Date.now() + ms;
    for (;;) {
      const hit = this.events.slice(from).find(pred);
      if (hit) return hit;
      if (Date.now() > until) throw new Error(`timeout; got ${JSON.stringify(this.events.slice(-12))}`);
      await Promise.race([new Promise<void>((r) => this.waiters.push(r)), new Promise((r) => setTimeout(r, 100))]);
    }
  }
  text(): string { return this.events.filter((e) => e.type === "delta").map((e) => e.text).join(""); }
}

describe("access", () => {
  test("only the owner gets in", async () => {
    const { base, cookie, app } = await start(() => ({ text: "x" }));
    assert.equal((await fetch(`${base}/api/settings`)).status, 401);
    const again = await fetch(`${base}/api/setup`, { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify({ token: "setup", password: "another-password" }) });
    assert.equal(again.status, 403);
    await assert.rejects(Client.open(base, "jarvis_session=nope"));
    const evil = new WebSocket(`${base.replace("http", "ws")}/ws`, { headers: { cookie, origin: "https://evil.example" } });
    await new Promise<void>((r) => { evil.on("error", () => r()); evil.on("open", () => { throw new Error("foreign origin accepted"); }); });
    const csrf = await fetch(`${base}/api/memories`, { method: "DELETE", headers: { cookie, origin: "https://evil.example" } });
    assert.equal(csrf.status, 403);
    assert.ok(!JSON.stringify(app.services.db.all("SELECT * FROM sessions")).includes(cookie.split("=")[1]!), "session token must be stored hashed");
  });

  test("password guessing is rate limited", async () => {
    const { base } = await start(() => ({ text: "x" }));
    const codes: number[] = [];
    for (let i = 0; i < 10; i++) codes.push((await fetch(`${base}/api/login`, { method: "POST", headers: { "content-type": "application/json" }, body: '{"password":"wrong"}' })).status);
    assert.equal(codes[0], 403);
    assert.equal(codes.at(-1), 429);
  });

  test("API keys are encrypted at rest and never returned", async () => {
    const { api, dir, app } = await start(() => ({ text: "x" }), { noKey: true });
    const secret = "sk-ant-very-secret-value-1234";
    assert.equal((await api("PUT", "/api/services/keys/anthropic", { value: secret })).body.hint, "…1234");
    assert.ok(!JSON.stringify((await api("GET", "/api/services")).body).includes(secret));
    app.services.db.raw.exec("PRAGMA wal_checkpoint(TRUNCATE)");
    assert.ok(!fs.readFileSync(path.join(dir, "jarvis.db")).includes(secret));
    assert.equal(app.services.vault.get("anthropic"), secret);
  });
});

describe("conversation", () => {
  test("answers, keeps an append-only transcript and shows sources", async () => {
    const { base, cookie, claude, api } = await start((_b, n) => ({ text: n === 1 ? "Салом, ҷаноб!" : "Бале.", cite: { url: "https://khovar.tj/x", title: "Ховар" } }));
    const c = await Client.open(base, cookie);
    c.send({ type: "text", text: "Салом" });
    await c.wait((e) => e.type === "turn_end");
    assert.equal(c.text(), "Салом, ҷаноб!");
    assert.deepEqual((await c.wait((e) => e.type === "sources")).sources, [{ url: "https://khovar.tj/x", title: "Ховар" }]);
    const n = c.events.length;
    c.send({ type: "text", text: "Боз" });
    await c.wait((e) => e.type === "turn_end", n);
    const [a, b] = claude.requests;
    assert.deepEqual(b.messages.slice(0, a.messages.length), a.messages, "earlier messages must be replayed byte for byte");
    assert.deepEqual([b.system, b.tools], [a.system, a.tools]);
    assert.equal(b.messages[1].content[0].type, "thinking");
    assert.equal(b.messages[1].content[0].signature, "sig-1");
    assert.equal(a.model, "claude-opus-5-6");
    assert.equal(a.fallbacks, "default");
    assert.match(a.betaHeader, /server-side-fallback/);
    assert.match(a.messages[0].content[0].text, /Reply language: Tajik/);
    const list = (await api("GET", "/api/conversations")).body;
    assert.equal(list[0].title, "Салом");
    assert.equal((await api("GET", `/api/conversations/${list[0].id}`)).body.length, 4);
    assert.equal((await api("GET", "/api/conversations?q=ҷаноб")).body.length, 1);
  });

  test("says plainly that a key is missing instead of answering", async () => {
    const { base, cookie, app } = await start(() => ({ text: "x" }), { noKey: true });
    const c = await Client.open(base, cookie);
    c.send({ type: "text", text: "Салом" });
    assert.equal((await c.wait((e) => e.type === "error")).code, "no_anthropic_key");
    assert.equal(app.services.db.get<{ n: number }>("SELECT count(*) n FROM conversations")!.n, 0);
  });

  test("memory survives into the next conversation", async () => {
    const { base, cookie, claude } = await start((_b, n) => n === 1 ? { tools: [{ name: "remember", input: { category: "preference", content: "Чойи кабудро дӯст медорад" } }] } : { text: "Дар хотир гирифтам." });
    const c = await Client.open(base, cookie);
    c.send({ type: "text", text: "Ман чойи кабудро дӯст медорам" });
    await c.wait((e) => e.type === "turn_end");
    assert.equal(JSON.parse(claude.requests[1].messages.at(-1).content[0].content).saved, true);
    c.send({ type: "open", conversationId: null });
    const n = c.events.length;
    c.send({ type: "text", text: "Салом" });
    await c.wait((e) => e.type === "turn_end", n);
    assert.match(claude.requests[2].system[0].text, /Чойи кабудро дӯст медорад/);
    assert.equal(claude.requests[2].messages.length, 1);
  });

  test("bad tool input is returned to Claude, not executed", async () => {
    const { base, cookie, claude, app } = await start((_b, n) => n === 1 ? { tools: [{ name: "create_reminder", input: { text: "x", local_time: "пагоҳ" } }] } : { text: "Кай?" });
    const c = await Client.open(base, cookie);
    c.send({ type: "text", text: "Ёд кун" });
    await c.wait((e) => e.type === "turn_end");
    assert.equal(claude.requests[1].messages.at(-1).content[0].is_error, true);
    assert.equal(app.services.db.all("SELECT * FROM reminders").length, 0);
  });

  test("an action cut off by max_tokens is not performed and the chat stays usable", async () => {
    const { base, cookie, app } = await start((_b, n) => n === 1 ? { text: "Менависам", tools: [{ name: "add_tasks", input: { tasks: [{ title: "a" }] } }], stop: "max_tokens" } : { text: "Хуб." });
    const c = await Client.open(base, cookie);
    c.send({ type: "text", text: "Нақша" });
    assert.equal((await c.wait((e) => e.type === "error")).code, "truncated");
    assert.equal(app.services.db.all("SELECT * FROM tasks").length, 0);
    const n = c.events.length;
    c.send({ type: "text", text: "Боз" });
    assert.ok(!(await c.wait((e) => e.type === "turn_end", n)).failed);
  });

  test("a call left open by a crash is repaired", async () => {
    const { base, cookie, app } = await start(() => ({ text: "Хуб." }));
    const id = app.agent.createConversation();
    const put = (role: string, content: object[]) => app.services.db.run("INSERT INTO messages(conversation_id,role,content,created_at) VALUES(?,?,?,?)", id, role, JSON.stringify(content), "2026-01-01");
    put("user", [{ type: "text", text: "a" }]);
    put("assistant", [{ type: "tool_use", id: "toolu_dead", name: "list_tasks", input: {} }]);
    const c = await Client.open(base, cookie);
    c.send({ type: "open", conversationId: id });
    c.send({ type: "text", text: "Боз" });
    assert.ok(!(await c.wait((e) => e.type === "turn_end")).failed);
  });
});

describe("actions in the outside world", () => {
  const script = (_b: any, n: number): Reply => n % 2 === 1 ? { text: "Як лаҳза.", tools: [{ name: "run_automation", input: { name: "telegram", data: { to: "Алӣ", text: "Салом" }, summary: "Ба Алӣ паёми «Салом» фиристода мешавад" } }] } : { text: "Анҷом." };
  const prepare = async (status = 200) => {
    const hook = await hookStub(status);
    cleanups.push(hook.close);
    const x = await start(script);
    const r = await x.api("POST", "/api/automations", { name: "telegram", description: "Send a Telegram message. data: {to, text}", url: hook.url, auth_header: "X-Token: s3cret" });
    assert.equal(r.status, 200);
    return { ...x, hook, c: await Client.open(x.base, x.cookie) };
  };
  const result = (x: { claude: { requests: any[] } }) => x.claude.requests[1].messages.at(-1).content[0];

  test("runs only after approval, with the secret header", async () => {
    const x = await prepare();
    x.c.send({ type: "text", text: "Ба Алӣ салом гӯй" });
    const ask = await x.c.wait((e) => e.type === "confirm");
    assert.match(ask.title, /Алӣ/);
    assert.equal(x.hook.calls.length, 0);
    x.c.send({ type: "confirm", id: ask.id, approve: true });
    await x.c.wait((e) => e.type === "turn_end");
    assert.deepEqual(x.hook.calls[0]!.body, { to: "Алӣ", text: "Салом" });
    assert.equal(x.hook.calls[0]!.headers["x-token"], "s3cret");
    assert.equal(result(x).is_error, false);
  });

  test("a refusal reaches Claude as not performed", async () => {
    const x = await prepare();
    x.c.send({ type: "text", text: "Ба Алӣ салом гӯй" });
    x.c.send({ type: "confirm", id: (await x.c.wait((e) => e.type === "confirm")).id, approve: false });
    await x.c.wait((e) => e.type === "turn_end");
    assert.equal(x.hook.calls.length, 0);
    assert.match(result(x).content, /NOT performed/);
    assert.equal((await x.api("GET", "/api/actions")).body[0].outcome, "declined");
  });

  test("a failing webhook is reported as a failure", async () => {
    const x = await prepare(500);
    x.c.send({ type: "text", text: "Ба Алӣ салом гӯй" });
    x.c.send({ type: "confirm", id: (await x.c.wait((e) => e.type === "confirm")).id, approve: true });
    await x.c.wait((e) => e.type === "turn_end");
    assert.equal(result(x).is_error, true);
    assert.match(result(x).content, /HTTP 500/);
  });

  test("losing the connection counts as a refusal", async () => {
    const x = await prepare();
    x.c.send({ type: "text", text: "Ба Алӣ салом гӯй" });
    await x.c.wait((e) => e.type === "confirm");
    x.c.ws.terminate();
    await new Promise((r) => setTimeout(r, 150));
    assert.equal(x.hook.calls.length, 0);
  });
});

describe("the owner's Mac", () => {
  const act = async (name: string, input: object) => {
    const x = await start((_b, n) => (n === 1 ? { tools: [{ name, input }] } : { text: "Шуд." }));
    const ran: string[][] = [];
    x.app.services.computer = new Computer(true, async (f, a) => { ran.push([f, ...a]); });
    const c = await Client.open(x.base, x.cookie);
    c.send({ type: "text", text: "кушо" });
    return { ...x, c, ran, result: () => x.claude.requests[1].messages.at(-1).content[0] };
  };

  test("opens a familiar site at once, an unfamiliar one only after approval", async () => {
    const a = await act("open_website", { url: "youtube.com", summary: "Ютуб" });
    await a.c.wait((e) => e.type === "turn_end");
    assert.deepEqual(a.ran, [["/usr/bin/open", "https://youtube.com/"]]);
    assert.ok(!a.c.events.some((e) => e.type === "confirm"));

    const b = await act("open_website", { url: "https://youtube.com.evil.example/x", summary: "Сомона" });
    const ask = await b.c.wait((e) => e.type === "confirm");
    assert.equal(ask.detail, "https://youtube.com.evil.example/x");
    b.c.send({ type: "confirm", id: ask.id, approve: false });
    await b.c.wait((e) => e.type === "turn_end");
    assert.equal(b.ran.length, 0);
  });

  test("refuses local files, scripts and option-like names", async () => {
    for (const [tool, input] of [["open_website", { url: "file:///etc/passwd", summary: "файл" }], ["open_website", { url: "javascript:alert(1)", summary: "x1" }], ["open_app", { name: "-R /" }], ["open_app", { name: "../../x.command" }]] as const) {
      const x = await act(tool, input);
      await x.c.wait((e) => e.type === "turn_end");
      assert.equal(x.result().is_error, true, JSON.stringify(input));
      assert.equal(x.ran.length, 0);
    }
  });

  test("says so when it does not run on the owner's Mac", async () => {
    const x = await start((_b, n) => (n === 1 ? { tools: [{ name: "open_app", input: { name: "Telegram" } }] } : { text: "Не." }));
    const c = await Client.open(x.base, x.cookie);
    c.send({ type: "text", text: "Телеграмро кушо" });
    await c.wait((e) => e.type === "turn_end");
    assert.match(x.claude.requests[1].messages.at(-1).content[0].content, /only when JARVIS itself runs/);
  });
});

describe("operating the Mac", () => {
  /** The main chat asks for a screen task; `steps` are the operator's replies. */
  const operate = async (steps: Reply[], opts: { front?: () => { bundle: string; app: string; title: string }; on?: boolean } = {}) => {
    let k = 0;
    const isOperator = (b: any) => b.tools.some((t: any) => t.type === "computer_toolset_20260801");
    const x = await start((b) => {
      if (isOperator(b)) return steps[k++] ?? { text: "Тамом." };
      return b.messages.at(-1).content.some((c: any) => c.type === "tool_result") ? { text: "Шуд." } : { tools: [{ name: "operate_mac", input: { task: "Ба Алӣ дар Telegram салом навис" } }] };
    });
    const ran: string[][] = [];
    x.app.services.mac = new Mac(true, x.dir, async (file, args) => {
      if (file.endsWith("screencapture")) { fs.writeFileSync(args.at(-1)!, "jpeg"); return ""; }
      if (!file.includes("mac-helper")) return "";
      if (args[0] === "info") return JSON.stringify({ width: 3136, height: 2000, screenRecording: true, accessibility: true });
      if (args[0] === "front") return JSON.stringify(opts.front?.() ?? { bundle: "ru.keepcoder.Telegram", app: "Telegram", title: "Алӣ" });
      ran.push(args);
      return "";
    });
    x.app.services.computer = new Computer(true, async () => {});
    if (opts.on !== false) await x.api("PATCH", "/api/settings", { screenControl: true });
    const c = await Client.open(x.base, x.cookie);
    c.send({ type: "text", text: "Ба Алӣ салом гӯй" });
    const operatorRequests = () => x.claude.requests.filter(isOperator);
    const lastResults = (n: number) => operatorRequests()[n].messages.at(-1).content;
    return { ...x, c, ran, operatorRequests, lastResults };
  };
  const pc = (name: string, input: object = {}) => ({ name, input, toolset: "computer" });

  test("without permission the right macOS list opens, and Terminal is never mentioned", async () => {
    const x = await start((b) => b.messages.at(-1).content[0].type === "tool_result" ? { text: "Рӯйхатро кушодам." } : { tools: [{ name: "operate_mac", input: { task: "Ба Алӣ салом навис" } }] });
    const ran: string[] = [];
    x.app.services.mac = new Mac(true, x.dir, async (_f, args) => (args[0] === "info" ? JSON.stringify({ width: 100, height: 100, screenRecording: true, accessibility: false }) : ""));
    x.app.services.computer = new Computer(true, async (_f, a) => { ran.push(a.join(" ")); });
    await x.api("PATCH", "/api/settings", { screenControl: true });
    const c = await Client.open(x.base, x.cookie);
    c.send({ type: "text", text: "Ба Алӣ салом навис" });
    await c.wait((e) => e.type === "turn_end");
    assert.deepEqual(ran, ["x-apple.systempreferences:com.apple.preference.security?Privacy_Accessibility"]);
    const told = x.claude.requests[1].messages.at(-1).content[0];
    assert.equal(told.is_error, true);
    assert.match(told.content, /not allowed TajJarvis to click and type/);
    assert.doesNotMatch(told.content, /Terminal/);
  });

  test("sees, clicks at the right place, types, and asks before sending", async () => {
    const x = await operate([
      { tools: [pc("screenshot")] },
      { tools: [pc("left_click", { coordinate: [100, 50] }), pc("type", { text: "Салом, Алӣ!" }), pc("screenshot")] },
      { text: "Паём тайёр аст.", tools: [{ name: "ask_owner", input: { question: "Ба Алӣ «Салом, Алӣ!» фиристам?", detail: "Салом, Алӣ!" } }] },
      { tools: [pc("key", { text: "Return" }), pc("screenshot")] },
      { text: "Паём фиристода шуд, дар чат намоён аст." },
    ]);
    const ask = await x.c.wait((e) => e.type === "confirm");
    assert.match(ask.title, /Алӣ/);
    assert.ok(!x.ran.some((r) => r[0] === "key"), "nothing is sent before approval");
    x.c.send({ type: "confirm", id: ask.id, approve: true });
    await x.c.wait((e) => e.type === "turn_end");
    // The 3136-point screen is shown at half size, so coordinates double.
    assert.deepEqual(x.ran, [["click", "200", "100", "left", "1", ""], ["type", "Салом, Алӣ!"], ["key", "Return", "1"]]);
    assert.equal(x.lastResults(1)[0].content[0].type, "image");
    assert.ok(x.c.events.some((e) => e.type === "progress" && /тайёр/.test(e.text)));
    const main = x.claude.requests.at(-1);
    assert.match(main.messages.at(-1).content[0].content, /Паём фиристода шуд/);
    assert.ok(!JSON.stringify(main).includes('"image"'), "screenshots stay out of the main chat");
  });

  test("a declined step is not done, and later actions in a failed batch are skipped", async () => {
    const x = await operate([
      { tools: [pc("screenshot")] },
      { tools: [pc("left_click", { coordinate: [9999, 1] }), pc("type", { text: "x" })] },
      { tools: [{ name: "ask_owner", input: { question: "Фиристам?", detail: "x" } }] },
      { text: "Нафиристодам." },
    ]);
    x.c.send({ type: "confirm", id: (await x.c.wait((e) => e.type === "confirm")).id, approve: false });
    await x.c.wait((e) => e.type === "turn_end");
    assert.equal(x.ran.length, 0);
    assert.match(x.lastResults(2)[0].content, /outside the 1568x1000 screenshot/);
    assert.equal(x.lastResults(2)[1].content, "Not executed: an earlier computer action in this turn failed.");
    assert.match(x.lastResults(3)[0].content[0].text, /declined/);
  });

  test("never acts in a shell, a password manager or the TajJarvis window", async () => {
    for (const front of [{ bundle: "com.apple.Terminal", app: "Terminal", title: "zsh" }, { bundle: "com.apple.Passwords", app: "Passwords", title: "" }, { bundle: "com.apple.systempreferences", app: "System Settings", title: "" }, { bundle: "com.apple.Safari", app: "Safari", title: "TajJarvis" }]) {
      const x = await operate([{ tools: [pc("screenshot")] }, { tools: [pc("type", { text: "rm -rf" })] }, { text: "Наметавонам." }], { front: () => front });
      await x.c.wait((e) => e.type === "turn_end");
      assert.equal(x.ran.length, 0, front.app);
      assert.equal(x.lastResults(2)[0].is_error, true);
    }
  });

  test("is off until the owner turns it on", async () => {
    const x = await operate([], { on: false });
    await x.c.wait((e) => e.type === "turn_end");
    assert.equal(x.operatorRequests().length, 0);
    assert.match(x.claude.requests.at(-1).messages.at(-1).content[0].content, /switched off/);
  });

  test("stops at once when interrupted", async () => {
    const x = await operate([{ tools: [pc("screenshot")] }, { tools: [pc("wait", { duration: 1 }), pc("type", { text: "x" })] }]);
    await x.c.wait((e) => e.type === "tool" && e.name === "operate_mac");
    await new Promise((r) => setTimeout(r, 300));
    x.c.send({ type: "interrupt" });
    await x.c.wait((e) => e.type === "turn_end");
    await new Promise((r) => setTimeout(r, 900));
    assert.equal(x.ran.length, 0);
  });
});

describe("learning the owner's speech", () => {
  test("a correction is applied to the next identical mishearing, hinted to the recogniser and shown to Claude", async () => {
    const { base, cookie, eleven, claude, api } = await start(() => ({ text: "Хуб." }), { eleven: true, https: true });
    assert.equal((await api("POST", "/api/corrections", { heard: "Ягон суручамон?", meant: "Ягон суруд мон" })).status, 200);
    await api("POST", "/api/corrections", { meant: "Ёсамин Давлатова" });
    eleven.batchText = "ягон суруча мон";
    const c = await Client.open(base, cookie);
    c.send({ type: "mic_on" });
    await c.wait((e) => e.type === "state" && e.state === "listening");
    const b = Buffer.alloc(32000 * 3);
    for (let i = 16000; i < 32000; i++) b.writeInt16LE(Math.round(6000 * Math.sin(i / 7)), i * 2);
    c.ws.send(b.subarray(0, 48000)); c.ws.send(b.subarray(48000));
    assert.equal((await c.wait((e) => e.type === "stt_final")).text, "Ягон суруд мон");
    await c.wait((e) => e.type === "turn_end");
    assert.match(eleven.lastUpload, /Ёсамин Давлатова/);
    assert.match(eleven.lastUpload, /Ягон суруд мон/);
    assert.match(claude.requests[0].system[0].text, /«Ягон суручамон\?» = «Ягон суруд мон»/);
    const [first] = (await api("GET", "/api/corrections")).body;
    await api("DELETE", `/api/corrections/${first.id}`);
    assert.equal((await api("GET", "/api/corrections")).body.length, 1);
  });
});

describe("voice", () => {
  test("without a speech provider the microphone is switched off again", async () => {
    const { base, cookie } = await start(() => ({ text: "x" }));
    const c = await Client.open(base, cookie);
    c.send({ type: "mic_on" });
    assert.equal((await c.wait((e) => e.type === "error")).code, "no_eleven_key");
    assert.ok(c.events.some((e) => e.type === "mic_stopped"));
  });

  const mic = (c: Client) => { for (let i = 0; i < 10; i++) c.ws.send(Buffer.alloc(3200)); };

  test("speech in, speech out, sentence by sentence, in Tajik", async () => {
    const { base, cookie, claude, eleven } = await start(() => ({ text: "[chuckles] Салом, ҷаноб. Имрӯз 25 дараҷа гарм аст." }), { eleven: true });
    const c = await Client.open(base, cookie);
    c.send({ type: "mic_on" });
    await c.wait((e) => e.type === "state" && e.state === "listening");
    await new Promise((r) => setTimeout(r, 100));
    mic(c);
    eleven.partial("обу ҳаво");
    eleven.commit("Обу ҳаво чӣ хел?");
    await c.wait((e) => e.type === "audio_end");
    assert.deepEqual(eleven.said, ["[chuckles] Салом, ҷаноб.", "Имрӯз бисту панҷ дараҷа гарм аст."]);
    assert.equal(c.text(), "Салом, ҷаноб. Имрӯз 25 дараҷа гарм аст.");
    assert.equal(c.audio[0]!.readUInt32LE(4), 24000);
    assert.equal(eleven.ttsQueries[0]!.get("model_id"), "eleven_v4_turbo");
    assert.equal(eleven.ttsQueries[0]!.get("language_code"), "tg");
    assert.equal(eleven.sttQueries[0]!.get("model_id"), "scribe_v3_live");
    assert.equal(eleven.sttQueries[0]!.get("language_code"), "tg");
    assert.ok(eleven.audioBytes > 0);
    assert.match(claude.requests[0].messages[0].content[0].text, /Channel: voice/);
    assert.equal(claude.requests[0].output_config.effort, "low");
  });

  test("by default speech uses the measured HTTPS models, and silence from the voice service is reported", async () => {
    const { base, cookie, eleven } = await start(() => ({ text: "Салом, ҷаноб." }), { eleven: true, https: true });
    eleven.batchText = "Салом";
    const c = await Client.open(base, cookie);
    c.send({ type: "mic_on" });
    await c.wait((e) => e.type === "state" && e.state === "listening");
    const b = Buffer.alloc(32000 * 3);
    for (let i = 16000; i < 32000; i++) b.writeInt16LE(Math.round(6000 * Math.sin(i / 7)), i * 2);
    c.ws.send(b.subarray(0, 48000)); c.ws.send(b.subarray(48000));
    await c.wait((e) => e.type === "stt_partial" && e.text === "…");
    assert.equal((await c.wait((e) => e.type === "stt_final")).text, "Салом");
    assert.equal(eleven.sttQueries.length, 0, "no live recogniser");
    assert.equal((await c.wait((e) => e.type === "error")).code, "no_audio");
  });

  test("the owner can interrupt; echo of JARVIS's own voice cannot", async () => {
    const long = "Имрӯз дар Душанбе ҳаво гарм ва офтобӣ аст. " + "Пагоҳ бошад борони сабук меборад ва шамол мевазад. ".repeat(20);
    const { base, cookie, claude, eleven } = await start((_b, n) => (n === 1 ? { text: long, delayMs: 15 } : { text: "Хуб." }), { eleven: true });
    const c = await Client.open(base, cookie);
    c.send({ type: "mic_on" });
    await c.wait((e) => e.type === "state" && e.state === "listening");
    await new Promise((r) => setTimeout(r, 100));
    eleven.commit("Обу ҳаво?");
    await c.wait((e) => e.type === "state" && e.state === "speaking");
    eleven.partial("имруз дар душанбе хаво гарм");
    await new Promise((r) => setTimeout(r, 150));
    assert.ok(!c.events.some((e) => e.type === "stop_audio"), "echo must not interrupt");
    eleven.partial("не ҷарвис дигар чиз");
    await c.wait((e) => e.type === "stop_audio");
    eleven.commit("Не, Ҷарвис, хабарҳоро гӯй");
    await c.wait((e) => e.type === "turn_end" && !e.interrupted);
    const m = claude.requests[1].messages;
    assert.equal(m[1].role, "assistant");
    assert.ok(m[1].content[0].text.length < long.length);
    assert.match(m[2].content[0].text, /cut off your previous reply/);
    assert.equal(m[2].content[1].text, "Не, хабарҳоро гӯй");
  });

  test("standby reacts only to the wake word", async () => {
    const { base, cookie, claude, eleven, api } = await start(() => ({ text: "Соат нӯҳ." }), { eleven: true });
    await api("PATCH", "/api/settings", { wakeWord: true });
    const c = await Client.open(base, cookie);
    const utter = () => { const b = Buffer.alloc(32000 * 3); for (let i = 16000; i < 32000; i++) b.writeInt16LE(Math.round(6000 * Math.sin(i / 7)), i * 2); for (let i = 0; i < b.length; i += 3200) c.ws.send(b.subarray(i, i + 3200)); };
    c.send({ type: "mic_on", standby: true });
    await c.wait((e) => e.type === "state" && e.state === "standby");
    eleven.batchText = "мо дар бораи дигар чиз гап мезанем";
    utter();
    await new Promise((r) => setTimeout(r, 300));
    assert.equal(claude.requests.length, 0);
    assert.ok(!JSON.stringify(c.events).includes("дигар чиз"), "overheard speech must not be shown or kept");
    eleven.batchText = "Ҷарвис, соат чанд шуд?";
    utter();
    await c.wait((e) => e.type === "wake");
    await c.wait((e) => e.type === "turn_end");
    assert.equal(claude.requests[0].messages[0].content[1].text, "соат чанд шуд?");
  });

  test("Persian-script recognition is understood, and shown to the owner in Cyrillic", async () => {
    const { base, cookie, claude, eleven, api } = await start((b) => ({ text: b.model.includes("haiku") ? "Соат чанд шуд?" : "Соат нӯҳ." }), { eleven: true });
    const c = await Client.open(base, cookie);
    c.send({ type: "mic_on" });
    await c.wait((e) => e.type === "state" && e.state === "listening");
    await new Promise((r) => setTimeout(r, 100));
    eleven.commit("جارویس، ساعت چند شد؟");
    assert.equal((await c.wait((e) => e.type === "user_text")).text, "Соат чанд шуд?");
    await c.wait((e) => e.type === "audio_end");
    assert.equal(claude.requests.find((r) => r.model.includes("opus")).messages[0].content[1].text, "ساعت چند شد؟", "Claude gets what was recognised, unaltered");
    const [conv] = (await api("GET", "/api/conversations")).body;
    assert.equal(conv.title, "Соат чанд шуд?");
    assert.equal((await api("GET", `/api/conversations/${conv.id}`)).body[0].text, "Соат чанд шуд?");
  });

  test("a spoken yes approves, anything unclear does not", async () => {
    const hook = await hookStub();
    cleanups.push(hook.close);
    const { base, cookie, eleven, api } = await start((b) => b.messages.at(-1).content[0].type === "tool_result" ? { text: "Шуд." } : { tools: [{ name: "run_automation", input: { name: "a", data: {}, summary: "Паём меравад" } }] }, { eleven: true });
    await api("POST", "/api/automations", { name: "a", description: "test hook", url: hook.url });
    const c = await Client.open(base, cookie);
    c.send({ type: "mic_on" });
    await c.wait((e) => e.type === "state" && e.state === "listening");
    await new Promise((r) => setTimeout(r, 100));
    eleven.commit("Паём фирист");
    await c.wait((e) => e.type === "confirm");
    eleven.commit("Бале");
    assert.equal((await c.wait((e) => e.type === "confirm_done")).approved, true);
    await c.wait((e) => e.type === "turn_end");
    assert.equal(hook.calls.length, 1);
    assert.ok(eleven.said.some((s) => s.includes("Тасдиқ мекунед?")), "the question must be spoken");
    const n = c.events.length;
    await new Promise((r) => setTimeout(r, 1300));
    eleven.commit("Боз як паёми дигар фирист");
    await c.wait((e) => e.type === "confirm", n);
    eleven.commit("ҳа, лекин аввал матнашро иваз кун");
    assert.equal((await c.wait((e) => e.type === "confirm_done", n)).approved, false);
    assert.equal(hook.calls.length, 1);
  });
});

describe("reminders and files", () => {
  test("a due reminder reaches the client, a repeating one moves on, a missed one is shown later", async () => {
    const { base, cookie, app } = await start(() => ({ text: "x" }));
    const due = new Date(Date.now() - 1000).toISOString();
    app.services.db.run("INSERT INTO reminders(text,due_at,repeat,created_at) VALUES('missed one',?,'none',?)", due, due);
    await app.scheduler.tick();
    assert.equal(app.services.db.get("SELECT delivery FROM reminders WHERE id=1")!.delivery, "missed");
    const c = await Client.open(base, cookie);
    assert.equal((await c.wait((e) => e.type === "reminder")).missed, true);
    app.services.db.run("INSERT INTO reminders(text,due_at,repeat,created_at) VALUES('дору',?,'daily',?)", due, due);
    await app.scheduler.tick();
    await c.wait((e) => e.type === "reminder" && e.text === "дору");
    const r = app.services.db.get("SELECT * FROM reminders WHERE id=2")!;
    assert.equal(r.status, "pending");
    assert.ok(r.due_at > new Date().toISOString());
    assert.equal(r.delivery, "app:1 push:0");
  });

  const upload = async (base: string, cookie: string, name: string, type: string, data: Buffer) => {
    const f = new FormData();
    f.set("file", new Blob([new Uint8Array(data)], { type }), name);
    const r = await fetch(`${base}/api/files`, { method: "POST", headers: { cookie }, body: f });
    return { status: r.status, body: (await r.json()) as any };
  };

  test("files reach Claude as content; unsupported ones are refused", async () => {
    const { base, cookie, claude } = await start(() => ({ text: "Дидам." }));
    const png = Buffer.from("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg==", "base64");
    const img = await upload(base, cookie, "a.png", "image/png", png);
    const txt = await upload(base, cookie, "нақша.txt", "text/plain", Buffer.from("Нақшаи рӯз"));
    assert.equal(img.body.kind, "image");
    assert.equal((await upload(base, cookie, "x.exe", "application/octet-stream", Buffer.from("MZ"))).body.code, "unsupported_file");
    assert.equal((await fetch(`${base}/api/files/${img.body.id}`)).status, 401);
    const c = await Client.open(base, cookie);
    c.send({ type: "text", text: "Ин чист?", attachments: [img.body.id, txt.body.id] });
    await c.wait((e) => e.type === "turn_end");
    const kinds = claude.requests[0].messages[0].content.map((b: any) => b.type);
    assert.deepEqual(kinds, ["text", "text", "image", "text", "text"]);
    assert.match(claude.requests[0].messages[0].content[3].text, /Нақшаи рӯз/);
  });

  test("video becomes frames plus a transcript", async () => {
    const { base, cookie, app, eleven } = await start(() => ({ text: "x" }), { eleven: true });
    eleven.batchText = "Салом ба ҳама";
    const file = path.join(os.tmpdir(), `jv-${process.pid}.mp4`);
    execFileSync("ffmpeg", ["-v", "error", "-y", "-f", "lavfi", "-i", "testsrc=d=4:s=320x240", "-f", "lavfi", "-i", "sine=d=4", "-shortest", file]);
    const v = await upload(base, cookie, "v.mp4", "video/mp4", fs.readFileSync(file));
    fs.rmSync(file);
    assert.equal(v.body.kind, "video", JSON.stringify(v.body));
    const parts = JSON.parse(app.services.db.get("SELECT parts FROM attachments WHERE id=?", v.body.id)!.parts);
    assert.equal(parts.filter((p: any) => p.t === "image").length, 4);
    assert.match(parts[0].text, /Салом ба ҳама/);
  });
});

describe("Telegram through the owner's bot", () => {
  const TOKEN = "123456:AAtest-token-for-the-stub-only";
  const added = (id: number, title: string, username?: string, can = true) => ({ my_chat_member: { chat: { id, title, username, type: "channel" }, new_chat_member: { status: "administrator", can_post_messages: can } } });
  const setup = async (input: object) => {
    const tg = await telegramStub(TOKEN);
    cleanups.push(tg.close);
    const x = await start((b) => b.messages.at(-1).content[0].type === "tool_result" ? { text: "Анҷом." } : { tools: [{ name: "send_telegram", input }] }, { telegram: tg.url });
    assert.equal((await x.api("PUT", "/api/services/keys/telegram", { value: TOKEN })).status, 200);
    return { ...x, tg, c: await Client.open(x.base, x.cookie) };
  };
  const result = (x: { claude: { requests: any[] } }) => x.claude.requests[1].messages.at(-1).content[0];

  test("finds the channel by itself and posts only after approval", async () => {
    const x = await setup({ to: "канали ман", text: "Нарх <5 & *нав*_" });
    assert.deepEqual((await x.api("GET", "/api/telegram")).body, { bot: "@taj_jarvis_bot", chats: [] });
    x.tg.push(added(-1001, "Канали ман", "kanali_man"));
    x.tg.push(added(-1002, "Бе ҳуқуқ", undefined, false));
    assert.deepEqual((await x.api("GET", "/api/telegram")).body.chats.map((c: any) => c.title), ["Канали ман"]);
    x.c.send({ type: "text", text: "Ба канал навис" });
    const ask = await x.c.wait((e) => e.type === "confirm");
    assert.match(ask.title, /Канали ман \(@kanali_man\).*Нарх <5/);
    assert.equal(x.tg.sent.length, 0);
    x.c.send({ type: "confirm", id: ask.id, approve: true });
    await x.c.wait((e) => e.type === "turn_end");
    assert.deepEqual(x.tg.sent, [{ chat_id: "-1001", text: "Нарх <5 & *нав*_" }]);
    assert.match(result(x).content, /t\.me\/kanali_man\/1/);
  });

  test("a refusal, an unknown name and a removed bot send nothing", async () => {
    const x = await setup({ to: "Канал", text: "Салом" });
    x.tg.push(added(-1001, "Канал"));
    x.c.send({ type: "text", text: "Навис" });
    const ask = await x.c.wait((e) => e.type === "confirm");
    x.c.send({ type: "confirm", id: ask.id, approve: false });
    await x.c.wait((e) => e.type === "turn_end");
    assert.match(result(x).content, /NOT performed/);
    const y = await setup({ to: "Кана", text: "Салом" });
    y.tg.push(added(-1001, "Канал"));
    y.c.send({ type: "text", text: "Навис" });
    await y.c.wait((e) => e.type === "turn_end");
    assert.match(result(y).content, /no single chat/);
    y.tg.push({ my_chat_member: { chat: { id: -1001, title: "Канал", type: "channel" }, new_chat_member: { status: "left" } } });
    assert.deepEqual((await y.api("GET", "/api/telegram")).body.chats, []);
    assert.equal(x.tg.sent.length + y.tg.sent.length, 0);
  });

  test("errors are explained and never show the key", async () => {
    const x = await setup({});
    x.tg.push(added(-1009, "Баста"));
    await x.api("GET", "/api/telegram");
    const r = await x.api("POST", "/api/telegram/chats/-1009/test");
    assert.equal(r.status, 400);
    assert.match(r.body.message, /not a member/);
    await x.api("PUT", "/api/services/keys/telegram", { value: "999:wrong-key-wrong-key" });
    const bad = await x.api("POST", "/api/services/check/telegram");
    assert.deepEqual([bad.body.ok, bad.body.code], [false, "telegram_key"]);
    assert.equal((await x.api("GET", "/api/telegram")).body.code, "telegram_key");
    x.tg.close();
    const down = await x.api("POST", "/api/services/check/telegram");
    assert.equal(down.body.code, "telegram_net");
    assert.ok(!JSON.stringify([r, bad, down]).includes("wrong-key"));
  });
});

describe("hearing and doing the right thing", () => {
  const phrase = () => { const b = Buffer.alloc(32000 * 3); for (let i = 16000; i < 32000; i++) b.writeInt16LE(Math.round(6000 * Math.sin(i / 7)), i * 2); return b; };
  const say = (c: Client) => { const b = phrase(); c.ws.send(b.subarray(0, 48000)); c.ws.send(b.subarray(48000)); };
  const listening = async (script: (b: any, n: number) => Reply, opts: object = {}) => {
    const x = await start(script, { eleven: true, https: true, ...opts });
    const c = await Client.open(x.base, x.cookie);
    c.send({ type: "mic_on" });
    await c.wait((e) => e.type === "state" && e.state === "listening");
    return { ...x, c };
  };
  const context = (r: any) => r.messages.at(-1).content[0].text as string;

  test("talk by others in the room is not taken for a request", async () => {
    const { c, eleven, claude } = await listening(() => ({ text: "Хуб." }));
    eleven.batchText = "моро шудед ҳамин ҳол"; eleven.batchSure = -1.1;
    say(c);
    await c.wait((e) => e.type === "unclear");
    assert.equal(claude.requests.length, 0);
    say(c); // never deaf twice in a row
    await c.wait((e) => e.type === "turn_end");
    assert.match(context(claude.requests[0]), /unsure about this phrase/);
    eleven.batchText = "Ютубро кушо"; eleven.batchSure = -0.45;
    say(c);
    await c.wait(() => c.events.filter((e) => e.type === "turn_end").length === 2);
    assert.match(context(claude.requests[1]), /unsure about this phrase/);
  });

  test("a short «ҳа» approves although the recogniser is never sure about such words", async () => {
    const hook = await hookStub();
    cleanups.push(hook.close);
    const { c, eleven, api } = await listening((b) => b.messages.at(-1).content[0].type === "tool_result" ? { text: "Рафт." } : { tools: [{ name: "run_automation", input: { name: "a", data: {}, summary: "Паём меравад" } }] });
    await api("POST", "/api/automations", { name: "a", description: "test hook", url: hook.url });
    c.send({ type: "text", text: "Паём фирист" });
    await c.wait((e) => e.type === "confirm");
    eleven.batchText = "Ҳа."; eleven.batchSure = -1.3;
    say(c);
    assert.equal((await c.wait((e) => e.type === "confirm_done")).approved, true);
    await c.wait(() => hook.calls.length === 1);
  });

  test("a sentence split by a pause is put together again", async () => {
    const { c, eleven, claude } = await listening((b) => ({ text: "Хуб шуд, иҷро мекунам.", delayMs: JSON.stringify(b.messages.at(-1)).includes("тамошо") ? 0 : 400 }));
    eleven.batchText = "Дар Ютуб клипро";
    say(c);
    await c.wait((e) => e.type === "turn_start");
    eleven.batchText = "мон тамошо кунам";
    say(c);
    await c.wait((e) => e.type === "joined");
    await c.wait((e) => e.type === "turn_start" && e.text === "Дар Ютуб клипро мон тамошо кунам");
  });

  test("a clip starts without any permission, then only the wake word counts, and «бас» closes it", async () => {
    const yt = await youtubeStub();
    cleanups.push(yt.close);
    const { app, c, eleven, claude } = await listening((b) => b.messages.at(-1).content[0].type === "tool_result" ? { text: "Мондам." } : { tools: [{ name: "play_youtube", input: { query: "клипи тоҷикӣ" } }] }, { youtube: yt.url });
    const ran: string[][] = [];
    app.services.computer = new Computer(true, async (f, a) => { ran.push([f, ...a]); return { stdout: f.endsWith("osascript") ? "1\n" : "" }; });
    eleven.batchText = "Барои ҳамсарам чизи хандаовар ёфта мон";
    say(c);
    await c.wait((e) => e.type === "state" && e.state === "standby");
    assert.deepEqual(yt.asked, ["клипи тоҷикӣ"]);
    assert.deepEqual(ran, [["/usr/bin/open", "https://www.youtube.com/watch?v=clip0000001&autoplay=1"]]);
    const result = JSON.parse(claude.requests[1].messages.at(-1).content[0].content);
    assert.equal(result.started.seconds, 189);
    assert.equal(result.others.length, 2);
    const before = claude.requests.length;
    eleven.batchText = "ту маро ёр будӣ";
    say(c);
    await new Promise((r) => setTimeout(r, 400));
    assert.equal(claude.requests.length, before, "the song is not a command");
    assert.ok(c.events.some((e) => e.type === "need_wake"), "and the owner is told why");
    eleven.batchText = "Ҷарвис, бас кун";
    say(c);
    await c.wait(() => ran.length > 1);
    assert.match(ran[1]!.join(" "), /osascript.*watch\?v=clip0000001/);
  });

  test("everyday orders are done at once, without Claude, and Claude knows about them later", async () => {
    const yt = await youtubeStub();
    cleanups.push(yt.close);
    const x = await start(() => ({ text: "Хуб." }), { youtube: yt.url });
    const ran: string[] = [];
    x.app.services.computer = new Computer(true, async (f, a) => { ran.push(a.join(" ")); if (a.includes("Telegram")) throw new Error("missing"); return { stdout: "40" }; });
    const c = await Client.open(x.base, x.cookie);
    const order = async (text: string) => { const n = c.events.filter((e) => e.type === "turn_end").length; c.send({ type: "text", text }); await c.wait(() => c.events.filter((e) => e.type === "turn_end").length > n); return c.events.findLast((e) => e.type === "delta").text as string; };
    assert.equal(await order("Ютубро кушо"), "Кушодам.");
    assert.match(await order("Дар Ютуб суруди Ёсамин мон"), /мондам\. «Клипи тоҷикӣ/);
    assert.deepEqual(yt.asked, ["суруди Ёсамин"]);
    assert.match(await order("дигарашро мон"), /«Дигар»/);
    await order("садоро баланд кун");
    assert.match(await order("Соат чанд аст?"), /^Соати \d\d:\d\d\.$/);
    assert.deepEqual(ran.slice(0, 3), ["https://www.youtube.com/", "https://www.youtube.com/watch?v=clip0000001&autoplay=1", "https://www.youtube.com/watch?v=clip0000002&autoplay=1"]);
    assert.ok(ran.some((r) => r.includes("set volume output volume 60")));
    assert.equal(x.claude.requests.length, 0);
    assert.equal(await order("Телеграмро кушо"), "Хуб.", "a failed order goes to Claude");
    assert.match(JSON.stringify(x.claude.requests[0].messages), /суруди Ёсамин.*мондам/);
    const list = (await x.api("GET", "/api/conversations")).body;
    assert.equal((list.items ?? list)[0].title, "Ютубро кушо");
  });

  test("without YouTube's answer the search page opens instead of a refusal", async () => {
    const x = await start((b) => b.messages.at(-1).content[0].type === "tool_result" ? { text: "Хуб." } : { tools: [{ name: "play_youtube", input: { query: "суруд" } }] });
    const ran: string[][] = [];
    x.app.services.computer = new Computer(true, async (f, a) => { ran.push([f, ...a]); });
    const c = await Client.open(x.base, x.cookie);
    c.send({ type: "text", text: "барои рақс чизе ёфта мон" });
    await c.wait((e) => e.type === "turn_end");
    assert.match(ran[0]![1]!, /results\?search_query=/);
  });

  test("a switched-on ability is known at once in a running conversation", async () => {
    const x = await start(() => ({ text: "Хуб." }));
    x.app.services.computer = new Computer(true, async () => {});
    const c = await Client.open(x.base, x.cookie);
    c.send({ type: "text", text: "Як" });
    await c.wait((e) => e.type === "turn_end");
    assert.match(context(x.claude.requests[0]), /operate_mac\): off/);
    await x.api("PATCH", "/api/settings", { screenControl: true });
    c.send({ type: "text", text: "Ду" });
    await c.wait((e) => e.type === "turn_end" && x.claude.requests.length === 2);
    assert.match(context(x.claude.requests[1]), /operate_mac\): on/);
  });

  test("one outdated setting does not reset the others", async () => {
    const x = await start(() => ({ text: "Хуб." }));
    x.app.services.db.setMeta("settings", JSON.stringify({ ownerName: "Ҳусейн", model: "a-model-that-is-gone" }));
    const s = (await x.api("GET", "/api/settings")).body;
    assert.deepEqual([s.ownerName, s.model], ["Ҳусейн", "claude-opus-5-6"]);
  });
});
