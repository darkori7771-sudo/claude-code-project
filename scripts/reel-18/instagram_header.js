const { chromium } = require('playwright'); const fs = require('fs');
(async () => {
  const b = await chromium.launch(); const w = 372;
  const ctx = await b.newContext({ viewport: { width: w, height: 400 }, deviceScaleFactor: 6, locale: 'ru-RU', timezoneId: 'Europe/Moscow' }); const p = await ctx.newPage();
  await p.route(/cdninstagram\.com\/v\//, r => /t51\.\d+-19/.test(r.request().url()) ? r.fulfill({ path: 'avatar.jpg', contentType: 'image/jpeg' }) : r.abort());
  const r = await p.goto('https://www.instagram.com/muhojiritojik/embed/', { waitUntil: 'domcontentloaded', timeout: 25000 }); await p.waitForTimeout(3000);
  const boxes = await p.evaluate(() => { const o = [], it = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT); let n; while (n = it.nextNode()) { const t = n.textContent.trim(); if (!t) continue; const g = document.createRange(); g.selectNodeContents(n); const q = g.getBoundingClientRect(); if (q.y < 170 && q.width) o.push([t.slice(0, 40), +q.x.toFixed(1), +q.y.toFixed(1), +q.width.toFixed(1), +q.height.toFixed(1)]); } return o; });
  console.log(r.status(), new Date().toISOString(), JSON.stringify(boxes)); fs.writeFileSync('boxes.json', JSON.stringify(boxes));
  await p.screenshot({ path: 'card_raw.png', clip: { x: 0, y: 0, width: w, height: 160 } }); await b.close();
})();
