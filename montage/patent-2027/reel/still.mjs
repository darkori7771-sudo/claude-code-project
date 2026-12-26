// quick stills: node still.mjs f1 f2 ...   (BUNDLE=path to reuse a bundle)
import {bundle} from "@remotion/bundler"; import {renderStill, selectComposition, openBrowser} from "@remotion/renderer"; import path from "path"; import fs from "fs";
const fr = process.argv.slice(2).map(Number); const exe = "/opt/pw-browsers/chromium"; const T = Date.now();
const loc = process.env.BUNDLE || await bundle({entryPoint: path.resolve("src/index.ts"), publicDir: path.resolve("public"), symlinkPublicDir: true}); fs.writeFileSync("bundle.txt", loc); console.log("bundle", ((Date.now() - T) / 1000).toFixed(1));
const browser = await openBrowser("chrome", {browserExecutable: exe, chromeMode: "chrome-for-testing"});
const comp = await selectComposition({serveUrl: loc, id: "Main", puppeteerInstance: browser, timeoutInMilliseconds: 40000});
const OD = process.env.OD || "out/still"; fs.mkdirSync(OD, {recursive: true}); let i = 0; const t = Date.now();
await Promise.all([0, 1, 2].map(async () => {while (i < fr.length) {const f = fr[i++]; try {await renderStill({serveUrl: loc, composition: comp, frame: f, output: `${OD}/${String(f).padStart(5, "0")}.jpg`, imageFormat: "jpeg", jpegQuality: 90, puppeteerInstance: browser, timeoutInMilliseconds: 40000});} catch (e) {console.log("ERR", f, String(e).slice(0, 500));}}}));
console.log("stills", fr.length, ((Date.now() - t) / 1000).toFixed(1) + "s"); await browser.close({silent: true}); process.exit(0);
