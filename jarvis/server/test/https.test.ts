import assert from "node:assert/strict";
import http from "node:http";
import type { AddressInfo } from "node:net";
import { test } from "node:test";
import { ElevenLabs, transport } from "../src/speech/elevenlabs.ts";

/** A network that answers every WebSocket upgrade with 404, as some proxies do. */
test("when WebSockets are blocked, speech switches to HTTPS and loses nothing", async () => {
  const said: any[] = [];
  let busy = true;
  const server = http.createServer(async (req, res) => {
    const parts: Buffer[] = [];
    for await (const c of req) parts.push(c as Buffer);
    if (req.url!.startsWith("/v1/text-to-dialogue/stream?")) {
      if (busy) { busy = false; res.statusCode = 429; return res.end(); } // plan limit: must be retried
      said.push(JSON.parse(Buffer.concat(parts).toString()));
      res.write(Buffer.alloc(1001)); // an odd split inside a 16-bit sample
      return res.end(Buffer.alloc(999));
    }
    if (req.url === "/v1/speech-to-text") { res.setHeader("content-type", "application/json"); return res.end('{"text":"Салом"}'); }
    res.statusCode = 404;
    res.end();
  });
  server.on("upgrade", (_q, sock) => sock.end("HTTP/1.1 404 Not Found\r\ncontent-length: 0\r\nconnection: close\r\n\r\n"));
  await new Promise<void>((r) => server.listen(0, "127.0.0.1", r));
  const e = new ElevenLabs("k", `http://127.0.0.1:${(server.address() as AddressInfo).port}`, { voiceId: "m1", stability: 0.5, webSocket: true });

  assert.equal(transport(), "websocket");
  const sizes: number[] = [];
  await new Promise<void>((resolve, reject) => {
    void e.speak("tg", { audio: (b) => sizes.push(b.length), done: resolve, error: reject }).then((s) => { s.say("Якум."); s.say("Дуюм."); s.end(); });
  });
  assert.equal(transport(), "https");
  assert.deepEqual(said.map((x) => x.inputs[0].text), ["Якум.", "Дуюм."]);
  assert.ok(sizes.every((n) => n % 2 === 0) && sizes.reduce((a, b) => a + b, 0) === 4000);

  const heard = await new Promise<string>((resolve, reject) => {
    const s = e.listen({ partial() {}, final: resolve, error: reject });
    const tone = Buffer.alloc(32000);
    for (let i = 0; i < 16000; i++) tone.writeInt16LE(Math.round(6000 * Math.sin(i / 7)), i * 2);
    s.push(Buffer.concat([tone, Buffer.alloc(48000)]));
  });
  assert.equal(heard, "Салом");
  server.closeAllConnections();
  server.close();
});
