import { buildApp } from "./app.ts";
import { loadConfig } from "./config.ts";

const config = loadConfig();
const app = await buildApp(config);
app.scheduler.start();
await app.server.listen({ host: config.host, port: config.port });

const url = config.publicUrl ?? `http://localhost:${config.port}`;
console.log(`JARVIS is running: ${url}`);
if (!app.auth.initialized) console.log(`\n  First start. Open the address above and enter this setup code: ${app.auth.setupToken}\n`);
for (const [name, label] of [["anthropic", "Claude"], ["elevenlabs", "ElevenLabs"]] as const) {
  if (!app.services.vault.get(name)) console.log(`  ${label}: no API key yet (Settings -> Services, or .env)`);
}
if (!config.publicUrl) console.log("  Browsers allow the microphone only on localhost or HTTPS. For phones set JARVIS_PUBLIC_URL (see README).");

for (const sig of ["SIGINT", "SIGTERM"] as const) process.once(sig, () => void app.close().then(() => process.exit(0)));
