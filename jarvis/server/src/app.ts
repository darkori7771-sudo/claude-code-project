import fs from "node:fs";
import path from "node:path";
import cookie from "@fastify/cookie";
import helmet from "@fastify/helmet";
import multipart from "@fastify/multipart";
import rateLimit from "@fastify/rate-limit";
import fstatic from "@fastify/static";
import websocket from "@fastify/websocket";
import Fastify, { type FastifyInstance } from "fastify";
import { z } from "zod";
import { Agent, UserError } from "./agent.ts";
import { Auth } from "./auth.ts";
import { Computer } from "./computer.ts";
import type { Config } from "./config.ts";
import { Db, now } from "./db.ts";
import { Dictionary } from "./dictionary.ts";
import { AttachmentStore } from "./files.ts";
import { Mac } from "./mac.ts";
import { CATEGORIES, MemoryStore } from "./memory.ts";
import { Push, Scheduler } from "./scheduler.ts";
import { Session } from "./session.ts";
import { SettingsStore } from "./settings.ts";
import { resample, synthesize } from "./selftest.ts";
import { Speech } from "./speech/index.ts";
import { Telegram, TelegramError } from "./telegram.ts";
import { Updater } from "./update.ts";
import { vitals } from "./system.ts";
import type { Automation, Services } from "./tools.ts";
import { SECRET_ENV, Vault, isSecretName } from "./vault.ts";

export interface App { server: FastifyInstance; services: Services; auth: Auth; agent: Agent; speech: Speech; scheduler: Scheduler; close(): Promise<void> }

const Id = z.object({ id: z.coerce.number().int() });
const password = z.string().min(10, "at least 10 characters").max(200);
const AutomationInput = z.object({
  name: z.string().trim().min(1).max(60),
  description: z.string().trim().min(5).max(1000),
  url: z.url({ protocol: /^https?$/ }),
  auth_header: z.string().max(2000).regex(/^[A-Za-z0-9-]+\s*:\s*[\x20-\x7e]+$/, "use the form  Header-Name: value").nullish(),
  needs_confirm: z.boolean().default(true),
  enabled: z.boolean().default(true),
});

export async function buildApp(config: Config, env: NodeJS.ProcessEnv = process.env): Promise<App> {
  const db = new Db(path.join(config.dataDir, "jarvis.db"));
  const vault = new Vault(db, config.dataDir, config.masterKey, env);
  const settings = new SettingsStore(db);
  const memory = new MemoryStore(db);
  const services: Services = { db, vault, config, settings, memory, computer: new Computer(config.computerControl), dictionary: new Dictionary(db), mac: new Mac(config.computerControl, config.dataDir), telegram: new Telegram(db, vault, config), claude: () => agent.client() };
  const speech = new Speech(services);
  const files = new AttachmentStore(db, config.dataDir, speech.transcribe);
  const agent = new Agent(services, files);
  const https = !!config.publicUrl?.startsWith("https://");
  const auth = new Auth(db, config.setupToken, https);
  const push = new Push(db, vault, https ? config.publicUrl! : "mailto:owner@example.com");
  const clients = new Set<{ session: Session; send(m: object): void }>();
  const scheduler = new Scheduler(db, settings, push, (m) => { for (const c of clients) c.send(m); return clients.size; });

  const app = Fastify({ logger: false, trustProxy: "loopback, linklocal, uniquelocal", bodyLimit: 2 << 20 });
  await app.register(helmet, {
    contentSecurityPolicy: { directives: {
      defaultSrc: ["'self'"], scriptSrc: ["'self'"], styleSrc: ["'self'", "'unsafe-inline'"], imgSrc: ["'self'", "blob:", "data:"],
      mediaSrc: ["'self'", "blob:", "https://storage.googleapis.com"], connectSrc: ["'self'", "ws:", "wss:"], workerSrc: ["'self'", "blob:"],
      objectSrc: ["'none'"], frameAncestors: ["'none'"], upgradeInsecureRequests: https ? [] : null,
    } },
    strictTransportSecurity: https,
  });
  await app.register(cookie);
  await app.register(rateLimit, { global: false });
  await app.register(multipart, { limits: { fileSize: 150 << 20, files: 1 } });
  await app.register(websocket, { options: { maxPayload: 1 << 20 } });

  app.setErrorHandler((e, _req, reply) => {
    if (e instanceof z.ZodError) return reply.code(400).send({ code: "invalid", message: z.prettifyError(e) });
    if (e instanceof UserError || e instanceof TelegramError) return reply.code(400).send({ code: e.code, message: e.message });
    const status = (e as { statusCode?: number }).statusCode ?? 500;
    if (status >= 500) console.error("[http]", e);
    return reply.code(status).send({ code: status === 429 ? "too_many_attempts" : status === 413 ? "file_too_large" : "internal", message: status < 500 ? (e as Error).message : "Internal error" });
  });

  /** Browsers always send Origin on WebSocket and cross-site writes; a foreign one is rejected. */
  const sameOrigin = (origin: string | undefined, host: string | undefined): boolean => {
    if (!origin) return true;
    if (config.publicUrl && origin === new URL(config.publicUrl).origin) return true;
    try { return new URL(origin).host === host; } catch { return false; }
  };
  const PUBLIC = new Set(["/api/health", "/api/status", "/api/setup", "/api/login"]);
  app.addHook("onRequest", async (req, reply) => {
    const url = req.url.split("?")[0]!;
    if (!url.startsWith("/api/") && url !== "/ws") return;
    if ((req.method !== "GET" || url === "/ws") && !sameOrigin(req.headers.origin, req.headers.host)) return reply.code(403).send({ code: "bad_origin", message: "Cross-origin request refused" });
    if (!PUBLIC.has(url) && !auth.check(req)) return reply.code(401).send({ code: "unauthorized", message: "Sign in first" });
  });

  // --- access ---------------------------------------------------------------
  const strict = { config: { rateLimit: { max: 8, timeWindow: "5 minutes" } } };
  app.get("/api/health", async () => ({ ok: true }));
  app.get("/api/status", async (req) => ({ initialized: auth.initialized, authenticated: auth.check(req), uiLanguage: settings.get().uiLanguage }));
  app.post("/api/setup", strict, async (req, reply) => {
    const b = z.object({ token: z.string().max(200), password }).parse(req.body);
    if (!auth.setup(b.token.trim(), b.password)) return reply.code(403).send({ code: "bad_setup_token", message: "Wrong setup code, or the owner is already set" });
    auth.login(reply, req.headers["user-agent"]);
    return { ok: true };
  });
  app.post("/api/login", strict, async (req, reply) => {
    const b = z.object({ password: z.string().max(200) }).parse(req.body);
    if (!auth.verify(b.password)) return reply.code(403).send({ code: "bad_password", message: "Wrong password" });
    auth.login(reply, req.headers["user-agent"]);
    return { ok: true };
  });
  app.post("/api/logout", async (req, reply) => { auth.logout(req, reply); return { ok: true }; });
  app.post("/api/password", strict, async (req, reply) => {
    const b = z.object({ current: z.string(), next: password }).parse(req.body);
    if (!auth.changePassword(b.current, b.next)) return reply.code(403).send({ code: "bad_password", message: "Wrong password" });
    auth.login(reply, req.headers["user-agent"]);
    return { ok: true };
  });

  // --- settings and services ------------------------------------------------
  app.get("/api/settings", async () => settings.get());
  app.patch("/api/settings", async (req) => settings.update(req.body));

  app.get("/api/services", async () => ({
    keys: Object.fromEntries((Object.keys(SECRET_ENV) as (keyof typeof SECRET_ENV)[]).map((n) => [n, vault.describe(n)])),
    localSpeech: { configured: !!config.speechUrl },
    mac: { available: services.mac.available },
    push: { publicKey: push.publicKey, devices: db.get<{ n: number }>("SELECT count(*) n FROM push_subscriptions")!.n, secureOrigin: https },
    automations: db.all<Automation>("SELECT * FROM automations ORDER BY name").map(({ auth_header, ...a }) => ({ ...a, needs_confirm: !!a.needs_confirm, enabled: !!a.enabled, has_auth: !!auth_header })),
  }));
  app.put("/api/services/keys/:name", async (req) => {
    const { name } = req.params as { name: string };
    if (!isSecretName(name)) throw new UserError("invalid", "unknown service");
    const { value } = z.object({ value: z.string().trim().min(8).max(500).regex(/^[\x21-\x7e]+$/, "the key has unexpected characters") }).parse(req.body);
    vault.set(name, value);
    if (name === "telegram") services.telegram.reset();
    return vault.describe(name);
  });
  app.delete("/api/services/keys/:name", async (req) => {
    const { name } = req.params as { name: string };
    if (isSecretName(name)) vault.delete(name);
    if (name === "telegram") services.telegram.reset();
    return { ok: true };
  });
  /** A real request to the service. Never reports success without one. */
  app.post("/api/services/check/:name", async (req) => {
    const { name } = req.params as { name: string };
    try {
      if (name === "anthropic") {
        const m = await agent.client().models.retrieve(settings.get().model);
        return { ok: true, detail: m.display_name };
      }
      if (name === "elevenlabs") {
        const e = speech.eleven();
        if (!e) throw new UserError("no_eleven_key", "ElevenLabs API key is not configured");
        const said = "Салом, ман омодаам.";
        const { pcm, rate } = await synthesize(e, said);
        if (!pcm.length) throw new UserError("no_audio", "The speech service returned no audio");
        return { ok: true, detail: `🔊 ${(pcm.length / 2 / rate).toFixed(1)} s, 🎤 «${await e.transcribe(resample(pcm, rate))}»` };
      }
      if (name === "mac") {
        await services.mac.requestPermissions();
        const i = await services.mac.info();
        return { ok: i.screenRecording && i.accessibility, detail: `${i.screenRecording ? "✓" : "✗"} Screen Recording, ${i.accessibility ? "✓" : "✗"} Accessibility` };
      }
      if (name === "local") {
        const l = speech.local();
        if (!l) throw new UserError("no_local_speech", "JARVIS_SPEECH_URL is not set");
        const h = await l.health();
        return { ok: true, detail: `${h.stt} / ${h.tts}` };
      }
      if (name === "telegram") return { ok: true, detail: await services.telegram.name() };
      if (name === "youtube") {
        const key = vault.get("youtube");
        if (!key) throw new UserError("no_youtube_key", "YouTube API key is not configured");
        const r = await fetch(`${config.youtubeBase}/videoCategories?part=snippet&regionCode=US`, { headers: { "x-goog-api-key": key }, signal: AbortSignal.timeout(15_000) });
        if (!r.ok) throw new UserError("youtube_error", `YouTube API: HTTP ${r.status}`);
        return { ok: true, detail: "YouTube Data API v3" };
      }
      throw new UserError("invalid", "unknown service");
    } catch (e) {
      return { ok: false, code: (e as { code?: string }).code, detail: (e as Error).message.slice(0, 300) };
    }
  });
  app.post("/api/mac/privacy/:pane", async (req) => {
    const { pane } = z.object({ pane: z.enum(["screen", "accessibility", "automation"]) }).parse(req.params);
    await services.computer.openPrivacy(pane);
    return { ok: true };
  });
  const updater = new Updater();
  app.get("/api/update", async () => {
    try { return await updater.check(); } catch (e) { console.error("[update]", (e as Error).message); return { available: updater.available, running: await updater.running, newer: 0, failed: true }; }
  });
  app.post("/api/update", async () => {
    if (!updater.available) throw new UserError("no_update", "This copy cannot update itself");
    updater.start(config.dataDir);
    return { ok: true };
  });
  app.get("/api/telegram", async () => ({ bot: await services.telegram.name(), chats: await services.telegram.discover() }));
  app.delete("/api/telegram/chats/:id", async (req) => { services.telegram.forget((req.params as { id: string }).id); return { ok: true }; });
  app.post("/api/telegram/chats/:id/test", async (req) => {
    const chat = services.telegram.chats().find((c) => c.id === (req.params as { id: string }).id);
    if (!chat) throw new UserError("not_found", "Unknown chat");
    return services.telegram.send(chat, "TajJarvis пайваст шуд ✅");
  });
  app.get("/api/system", async () => vitals());
  app.get("/api/voices", async () => (await speech.eleven()?.voices()) ?? []);

  app.post("/api/automations", async (req) => {
    const a = AutomationInput.parse(req.body);
    if (db.get("SELECT 1 FROM automations WHERE name=?", a.name)) throw new UserError("duplicate", "An automation with this name already exists");
    return { id: db.run("INSERT INTO automations(name,description,url,auth_header,needs_confirm,enabled,created_at) VALUES(?,?,?,?,?,?,?)",
      a.name, a.description, a.url, a.auth_header ? vault.encrypt(a.auth_header) : null, +a.needs_confirm, +a.enabled, now()).id };
  });
  app.patch("/api/automations/:id", async (req) => {
    const { id } = Id.parse(req.params);
    const b = z.object({ needs_confirm: z.boolean().optional(), enabled: z.boolean().optional() }).parse(req.body);
    if (b.needs_confirm !== undefined) db.run("UPDATE automations SET needs_confirm=? WHERE id=?", +b.needs_confirm, id);
    if (b.enabled !== undefined) db.run("UPDATE automations SET enabled=? WHERE id=?", +b.enabled, id);
    return { ok: true };
  });
  app.delete("/api/automations/:id", async (req) => { db.run("DELETE FROM automations WHERE id=?", Id.parse(req.params).id); return { ok: true }; });

  app.post("/api/push/subscribe", async (req) => {
    const sub = z.object({ endpoint: z.url({ protocol: /^https$/ }), keys: z.object({ p256dh: z.string(), auth: z.string() }) }).parse(req.body);
    push.subscribe(sub);
    return { ok: true };
  });
  app.post("/api/push/unsubscribe", async (req) => { push.unsubscribe(z.object({ endpoint: z.string() }).parse(req.body).endpoint); return { ok: true }; });
  app.post("/api/push/test", async () => ({ delivered: await push.send({ title: "TajJarvis", body: "Огоҳиномаҳо кор мекунанд.", tag: "test" }) }));

  // --- conversations -----------------------------------------------------------
  app.get("/api/conversations", async (req) => {
    const q = (req.query as { q?: string }).q?.trim();
    const all = db.all("SELECT id,title,created_at,updated_at FROM conversations ORDER BY updated_at DESC LIMIT 300");
    if (!q) return all;
    const needle = q.toLowerCase();
    const hits = new Set(db.all<{ conversation_id: string; display: string }>("SELECT conversation_id,display FROM messages WHERE display IS NOT NULL")
      .filter((m) => String(JSON.parse(m.display).text).toLowerCase().includes(needle)).map((m) => m.conversation_id));
    return all.filter((c) => c.title.toLowerCase().includes(needle) || hits.has(c.id));
  });
  app.get("/api/conversations/:id", async (req, reply) => {
    const { id } = req.params as { id: string };
    if (!db.get("SELECT 1 FROM conversations WHERE id=?", id)) return reply.code(404).send({ code: "no_conversation", message: "Not found" });
    const { stripTags } = await import("./speech/text.ts");
    return db.all("SELECT id,role,display,created_at FROM messages WHERE conversation_id=? AND display IS NOT NULL ORDER BY id", id)
      .map((m) => { const d = JSON.parse(m.display); return { id: m.id, role: m.role, at: m.created_at, ...d, text: stripTags(d.text) }; });
  });
  app.delete("/api/conversations/:id", async (req) => { db.run("DELETE FROM conversations WHERE id=?", (req.params as { id: string }).id); return { ok: true }; });

  // --- memory, plan, documents ---------------------------------------------------
  app.get("/api/memories", async () => memory.list());
  app.post("/api/memories", async (req) => { const b = z.object({ category: z.enum(CATEGORIES), content: z.string().trim().min(3).max(500) }).parse(req.body); return memory.add(b.category, b.content); });
  app.patch("/api/memories/:id", async (req) => ({ ok: memory.update(Id.parse(req.params).id, z.object({ content: z.string().trim().min(3).max(500) }).parse(req.body).content) }));
  app.delete("/api/memories/:id", async (req) => ({ ok: memory.remove(Id.parse(req.params).id) }));
  app.delete("/api/memories", async () => ({ deleted: memory.clear() }));

  app.get("/api/corrections", async () => services.dictionary.list());
  app.post("/api/corrections", async (req) => {
    const b = z.object({ heard: z.string().max(300).default(""), meant: z.string().trim().min(2).max(300) }).parse(req.body);
    return services.dictionary.add(b.heard, b.meant);
  });
  app.delete("/api/corrections/:id", async (req) => { services.dictionary.remove(Id.parse(req.params).id); return { ok: true }; });

  app.get("/api/plan", async () => ({
    tasks: db.all("SELECT * FROM tasks WHERE status='open' OR updated_at > ? ORDER BY day IS NULL, day, time IS NULL, time", new Date(Date.now() - 86400_000).toISOString()),
    reminders: db.all("SELECT * FROM reminders WHERE status='pending' OR (status='fired' AND last_fired_at > ?) ORDER BY due_at", new Date(Date.now() - 86400_000).toISOString()),
  }));
  app.post("/api/tasks/:id/status", async (req) => {
    const { status } = z.object({ status: z.enum(["open", "done", "dropped"]) }).parse(req.body);
    db.run("UPDATE tasks SET status=?,updated_at=? WHERE id=?", status, now(), Id.parse(req.params).id);
    return { ok: true };
  });
  app.delete("/api/reminders/:id", async (req) => { db.run("UPDATE reminders SET status='cancelled' WHERE id=?", Id.parse(req.params).id); return { ok: true }; });

  app.get("/api/documents", async () => db.all("SELECT id,title,kind,updated_at FROM documents ORDER BY updated_at DESC"));
  app.get("/api/documents/:id", async (req, reply) => db.get("SELECT * FROM documents WHERE id=?", Id.parse(req.params).id) ?? reply.code(404).send({ code: "no_document", message: "Not found" }));
  app.delete("/api/documents/:id", async (req) => { db.run("DELETE FROM documents WHERE id=?", Id.parse(req.params).id); return { ok: true }; });
  app.get("/api/actions", async () => db.all("SELECT id,tool,input,outcome,detail,created_at FROM actions ORDER BY id DESC LIMIT 100"));

  // --- files ------------------------------------------------------------------------
  app.post("/api/files", async (req) => {
    const f = await req.file();
    if (!f) throw new UserError("invalid", "no file");
    return files.add(f.filename, f.mimetype, await f.toBuffer());
  });
  app.get("/api/files/:id", async (req, reply) => {
    const p = files.preview((req.params as { id: string }).id);
    if (!p) return reply.code(404).send({ code: "no_file", message: "Not found" });
    return reply.type(p.mime).header("cache-control", "private, max-age=86400").header("content-security-policy", "sandbox").send(fs.createReadStream(p.file));
  });

  // --- live channel -------------------------------------------------------------------
  app.get("/ws", { websocket: true }, (socket) => {
    const send = (m: object) => { if (socket.readyState === 1) socket.send(JSON.stringify(m)); };
    const session = new Session(services, agent, speech, { json: send, binary: (b) => { if (socket.readyState === 1) socket.send(b); } });
    const client = { session, send };
    clients.add(client);
    let alive = true;
    const ping = setInterval(() => { if (!alive) return socket.terminate(); alive = false; socket.ping(); }, 25_000);
    socket.on("pong", () => { alive = true; });
    socket.on("message", (data: Buffer, binary: boolean) => {
      if (binary) return session.audio(data);
      let m: unknown;
      try { m = JSON.parse(data.toString()); } catch { return; }
      session.handle(m).catch((e) => { console.error("[ws]", e); send({ type: "error", code: "internal", message: "Internal error" }); });
    });
    socket.on("close", () => { clearInterval(ping); clients.delete(client); session.close(); });
    send({ type: "state", state: "idle" });
    void updater.running.then((v) => send({ type: "version", version: v?.commit ?? null }));
    // Reminders that came due while nothing could receive them.
    for (const r of db.all("SELECT id,text,due_at,last_fired_at FROM reminders WHERE delivery='missed'")) {
      send({ type: "reminder", id: r.id, text: r.text, due_at: r.last_fired_at, missed: true });
      db.run("UPDATE reminders SET delivery='app:late' WHERE id=?", r.id);
    }
  });

  if (fs.existsSync(path.join(config.webDir, "index.html"))) {
    await app.register(fstatic, { root: config.webDir, setHeaders: (reply, file) => { reply.header("cache-control", file.includes(`${path.sep}assets${path.sep}`) ? "public, max-age=31536000, immutable" : "no-cache"); } });
    app.setNotFoundHandler((req, reply) => req.method === "GET" && !req.url.startsWith("/api/") ? reply.sendFile("index.html") : reply.code(404).send({ code: "not_found", message: "Not found" }));
  }

  return {
    server: app, services, auth, agent, speech, scheduler,
    async close() { scheduler.stop(); for (const c of clients) c.session.close(); await app.close(); db.close(); },
  };
}
