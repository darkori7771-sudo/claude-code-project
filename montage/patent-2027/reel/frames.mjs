// node frames.mjs from to [concurrency]   -> out/fr/f-00000.jpg ...
import {bundle} from "@remotion/bundler"; import {renderFrames, selectComposition, openBrowser} from "@remotion/renderer"; import path from "path"; import fs from "fs";
const [a, b, c = "4"] = process.argv.slice(2); const T = Date.now(); const od = path.resolve(process.env.OD || "out/fr"); fs.mkdirSync(od, {recursive: true});
const loc = process.env.BUNDLE || await bundle({entryPoint: path.resolve("src/index.ts"), publicDir: path.resolve("public"), symlinkPublicDir: true}); fs.writeFileSync("bundle.txt", loc);
const browser = await openBrowser("chrome", {browserExecutable: "/opt/pw-browsers/chromium", chromeMode: "chrome-for-testing"});
const comp = await selectComposition({serveUrl: loc, id: "Main", puppeteerInstance: browser});
let last = 0; await renderFrames({serveUrl: loc, composition: comp, outputDir: od, imageFormat: "jpeg", jpegQuality: 98, concurrency: Number(c), frameRange: [Number(a), Number(b)], inputProps: {}, puppeteerInstance: browser, timeoutInMilliseconds: 60000, muted: true, imageSequencePattern: "f-[frame].[ext]", onStart: () => {}, onFrameUpdate: (n) => {if (n - last >= 100) {last = n; console.log(n, ((Date.now() - T) / 1000).toFixed(0) + "s");}}});
console.log("DONE", a, b, ((Date.now() - T) / 1000).toFixed(1) + "s"); await browser.close({silent: true}); process.exit(0);
