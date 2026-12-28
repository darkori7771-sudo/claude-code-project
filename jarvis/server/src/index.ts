import { buildApp } from "./app.ts";
import { loadConfig } from "./config.ts";

const config = loadConfig();
const app = await buildApp(config);
app.scheduler.start();
try {
  await app.server.listen({ host: config.host, port: config.port });
} catch (e) {
  if ((e as NodeJS.ErrnoException).code !== "EADDRINUSE") throw e;
  console.error(`\nПорти ${config.port} банд аст: TajJarvis аллакай дар тирезаи дигар кор мекунад. Он тирезаро пӯшед ва аз нав сар кунед.\nPort ${config.port} is in use: TajJarvis is probably already running in another window. Close it and start again.\n`);
  process.exit(1);
}

const url = config.publicUrl ?? `http://localhost:${config.port}`;
console.log(`JARVIS is running: ${url}`);
if (!app.auth.initialized) console.log(`\n  First start. Open the address above and enter this setup code: ${app.auth.setupToken}\n`);
for (const [name, label] of [["anthropic", "Claude"], ["elevenlabs", "ElevenLabs"]] as const) {
  if (!app.services.vault.get(name)) console.log(`  ${label}: no API key yet (Settings -> Services, or .env)`);
}
if (!config.publicUrl) console.log("  Browsers allow the microphone only on localhost or HTTPS. For phones set JARVIS_PUBLIC_URL (see README).");

for (const sig of ["SIGINT", "SIGTERM"] as const) process.once(sig, () => {
  setTimeout(() => process.exit(0), 3000).unref(); // an open connection must not keep the old copy alive
  void app.close().then(() => process.exit(0), () => process.exit(0));
});
// One failed background job (a full disk, a lost network) must not take the assistant down.
process.on("unhandledRejection", (e) => console.error("[background]", e));
