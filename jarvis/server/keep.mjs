// Runs the built server apart from the terminal window and starts it again if it ever fails.
//   node keep.mjs --detach <log file>
import { spawn } from "node:child_process";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const self = fileURLToPath(import.meta.url), here = path.dirname(self);
if (process.argv[2] === "--detach") {
  const file = process.argv[3];
  if (fs.existsSync(file) && fs.statSync(file).size > 1_000_000) fs.renameSync(file, `${file}.old`);
  const log = fs.openSync(file, "a", 0o600);
  spawn(process.execPath, [self], { cwd: here, detached: true, stdio: ["ignore", log, log] }).unref();
} else {
  process.on("SIGHUP", () => {});
  let quick = 0;
  const run = () => {
    const started = Date.now();
    console.log(`--- ${new Date().toISOString()} start`);
    const child = spawn(process.execPath, ["--disable-warning=ExperimentalWarning", "dist/index.js"], { cwd: here, stdio: "inherit" });
    const stop = () => child.kill("SIGTERM");
    process.once("SIGTERM", stop);
    child.on("exit", (code, signal) => {
      process.off("SIGTERM", stop);
      console.log(`--- ${new Date().toISOString()} exit code=${code} signal=${signal}`);
      if (code === 0) process.exit(0); // stopped on purpose
      quick = Date.now() - started < 10_000 ? quick + 1 : 0;
      if (quick >= 4) process.exit(1); // it cannot start; the log says why
      setTimeout(run, 1000);
    });
  };
  run();
}
