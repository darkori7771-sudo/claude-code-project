import assert from "node:assert/strict";
import { test } from "node:test";
import { SentenceSplitter, TagStripper, guessLang, isEcho, isStopCommand, matchWake, normalizeTajik, parseConsent, speakable, tajikNumber, tajikOrdinal } from "../src/speech/text.ts";
import { Vad } from "../src/speech/vad.ts";
import { parseBattery, parseMemory } from "../src/system.ts";
import { fromLocal, nextOccurrence, toLocal } from "../src/time.ts";

test("Tajik numbers", () => {
  const cases: [number, string][] = [
    [0, "сифр"], [7, "ҳафт"], [11, "ёздаҳ"], [20, "бист"], [21, "бисту як"], [30, "сӣ"], [32, "сиву ду"], [45, "чилу панҷ"], [58, "панҷоҳу ҳашт"],
    [100, "сад"], [102, "саду ду"], [235, "дусаду сиву панҷ"], [1000, "ҳазор"], [1991, "ҳазору нӯҳсаду наваду як"], [2026, "ду ҳазору бисту шаш"],
    [30000, "сӣ ҳазор"], [1_250_000, "як миллиону дусаду панҷоҳ ҳазор"], [-5, "минус панҷ"],
  ];
  for (const [n, w] of cases) assert.equal(tajikNumber(n), w);
  assert.equal(tajikOrdinal(3), "сеюм");
  assert.equal(tajikOrdinal(2), "дуюм");
  assert.equal(tajikOrdinal(30), "сиюм");
  assert.equal(tajikOrdinal(15), "понздаҳум");
});

test("Tajik text is made speakable", () => {
  assert.equal(normalizeTajik("Вохӯрӣ соати 09:30"), "Вохӯрӣ соати нӯҳу сӣ дақиқа");
  assert.equal(normalizeTajik("9.09.1991"), "нӯҳуми сентябри соли ҳазору нӯҳсаду наваду як");
  assert.equal(normalizeTajik("25% афзоиш"), "бисту панҷ фоиз афзоиш");
  assert.equal(normalizeTajik("нархаш $50"), "нархаш панҷоҳ доллар");
  assert.equal(normalizeTajik("1 250 000 сомонӣ"), "як миллиону дусаду панҷоҳ ҳазор сомонӣ");
  assert.equal(normalizeTajik("3,5 км"), "сеу панҷ даҳум километр");
  assert.equal(speakable("**Салом!** Инро [бинед](https://a.tj) 😀 [laughs] хуб", "tg", false), "Салом! Инро бинед хуб");
  assert.equal(speakable("[laughs] Хуб", "tg", true), "[laughs] Хуб");
});

test("language guess", () => {
  assert.equal(guessLang("Салом, чӣ хел шумо?"), "tg");
  assert.equal(guessLang("Ман омадам"), "tg");
  assert.equal(guessLang("Сегодня хорошая погода, и солнце светит"), "ru");
  assert.equal(guessLang("Sure, I can do that."), "en");
});

test("wake word in the spellings recognisers produce", () => {
  for (const s of ["Ҷарвис", "Джарвис", "Жарвис", "чарвис", "Jarvis", "Ҷервис", "ҷарвиз", "Джарвиз", "ҷарвес", "ҷарлис"]) assert.equal(matchWake(`${s}, соат чанд?`), "соат чанд?", s);
  assert.equal(matchWake("Ҷарвис!"), "");
  assert.equal(matchWake("салом Ҷарвис обу ҳаво чӣ хел"), "салом обу ҳаво чӣ хел");
  for (const s of ["салом, чӣ хел", "чор нафар омад", "сервис хуб аст", "дар хизмат", "чарх зад"]) assert.equal(matchWake(s), null, s);
});

test("commands also work when the recogniser writes Tajik in Persian script", () => {
  assert.equal(matchWake("جارویس، ساعت چند شد؟"), "ساعت چند شد؟"); // real Scribe output
  assert.equal(matchWake("جارvis، خبرهای امروزه رو گوی."), "خبرهای امروزه رو گوی."); // real Scribe output
  assert.equal(matchWake("سلام جناب. امروز هوا خوب است."), null);
  assert.equal(parseConsent("بله."), true);
  assert.equal(parseConsent("نه"), false);
  assert.equal(parseConsent("بله، ولی بعدا"), null);
  assert.ok(isStopCommand("جارویس، بس کن"));
  assert.ok(isEcho("سلام جناب. امروز هوا خوب است.", "Салом, ҷаноб! Имрӯз ҳаво хуб аст, пагоҳ бошад борон меборад."));
  assert.ok(!isEcho("ساعت چند شد؟", "Салом, ҷаноб! Имрӯз ҳаво хуб аст, пагоҳ бошад борон меборад."));
});

test("consent needs an unambiguous whole answer", () => {
  for (const s of ["Бале", "ҳа", "Ҷарвис, тасдиқ мекунам", "да", "Yes."]) assert.equal(parseConsent(s), true, s);
  for (const s of ["не", "Лозим не", "нет", "бекор кун"]) assert.equal(parseConsent(s), false, s);
  for (const s of ["ҳа, лекин баъдтар", "бале, балки не", "чӣ?", "хуб мешуд агар"]) assert.equal(parseConsent(s), null, s);
});

test("stop commands and echo", () => {
  assert.ok(isStopCommand("Бас кун!"));
  assert.ok(isStopCommand("Ҷарвис, ист"));
  assert.ok(isStopCommand("Баскун.")); // real Scribe output
  assert.ok(!isStopCommand("бас, акнун дигар чизро гӯй"));
  const spoken = "Имрӯз дар Душанбе ҳаво гарм аст, то сӣ дараҷа.";
  assert.ok(isEcho("имруз дар душанбе хаво гарм", spoken));
  assert.ok(!isEcho("Ҷарвис кифоя, дигар чизро гӯй", spoken));
});

test("sentences are released as soon as they are complete", () => {
  const s = new SentenceSplitter();
  const out: string[] = [];
  for (const ch of "Салом, ҷаноб. Ҳарорат 3.5 дараҷа аст! Сомона mmk.tj кушода шуд") out.push(...s.push(ch));
  assert.deepEqual(out, ["Салом, ҷаноб.", "Ҳарорат 3.5 дараҷа аст!"]);
  assert.deepEqual(s.flush(), ["Сомона mmk.tj кушода шуд"]);
});

test("audio tags never reach the screen, other brackets do", () => {
  const t = new TagStripper();
  let shown = "";
  for (const ch of "[laughs] Хуб [1] ва [whispers]сир [дигар] массив[") shown += t.push(ch);
  shown += t.flush();
  assert.equal(shown, "Хуб [1] ва сир [дигар] массив[");
});

test("VAD finds speech between silences", () => {
  const segs: number[] = [];
  const v = new Vad({ segment: (p) => segs.push(p.length / 32000) });
  const make = (sec: number, amp: number) => { const b = Buffer.alloc(Math.round(sec * 16000) * 2); for (let i = 0; i < b.length / 2; i++) b.writeInt16LE(Math.round(amp * Math.sin(i / 8) + (Math.random() - 0.5) * 60), i * 2); return b; };
  v.push(Buffer.concat([make(1, 0), make(1.5, 4000), make(1, 0), make(0.04, 8000), make(1, 0)]));
  assert.equal(segs.length, 1);
  assert.ok(segs[0]! > 1.5 && segs[0]! < 2.8, String(segs[0]));
});

test("local time, DST and repeats", () => {
  assert.equal(fromLocal("2026-12-28T09:30", "Asia/Dushanbe").toISOString(), "2026-12-28T04:30:00.000Z");
  assert.equal(fromLocal("2026-07-01T09:00", "Europe/Berlin").toISOString(), "2026-07-01T07:00:00.000Z");
  assert.throws(() => fromLocal("2026-02-30T09:00", "Asia/Dushanbe"));
  assert.deepEqual(toLocal(new Date("2026-12-27T19:30:00Z"), "Asia/Dushanbe"), { date: "2026-12-28", time: "00:30", weekday: "Monday" });
  const next = (d: string, r: any, tz = "Asia/Dushanbe") => { const due = fromLocal(d, tz); const n = nextOccurrence(due, r, tz, due)!; const l = toLocal(n, tz); return `${l.date} ${l.time}`; };
  assert.equal(next("2026-03-28T09:00", "daily", "Europe/Berlin"), "2026-03-29 09:00"); // clocks change that night
  assert.equal(next("2026-12-25T09:00", "weekdays"), "2026-12-28 09:00");
  assert.equal(next("2027-01-31T09:00", "monthly"), "2027-02-28 09:00");
  assert.equal(nextOccurrence(new Date(), "none", "Asia/Dushanbe", new Date()), null);
});

test("macOS readings", () => {
  assert.deepEqual(parseBattery("Now drawing from 'Battery Power'\n -InternalBattery-0 (id=1)\t69%; discharging; 5:12 remaining present: true"), { percent: 69, charging: false });
  assert.deepEqual(parseBattery("Now drawing from 'AC Power'\n -InternalBattery-0 (id=1)\t100%; charged; 0:00 remaining present: true"), { percent: 100, charging: true });
  assert.equal(parseBattery("Now drawing from 'AC Power'"), null);
  assert.equal(parseMemory("System-wide memory free percentage: 62%")!.toFixed(2), "0.38");
});

test("recognition starts at a short pause and survives a longer sentence", async () => {
  const { listenBySegments } = await import("../src/speech/types.ts");
  const tone = (sec: number, amp: number) => { const b = Buffer.alloc(Math.round(sec * 16000) * 2); for (let i = 0; i < b.length / 2; i++) b.writeInt16LE(Math.round(amp * Math.sin(i / 8)), i * 2); return b; };
  const calls: { sec: number; aborted: () => boolean }[] = [], finals: string[] = [], errors: Error[] = [];
  const s = listenBySegments(async (pcm, signal) => { calls.push({ sec: pcm.length / 32000, aborted: () => !!signal?.aborted }); if (calls.length === 1) throw new Error("dropped attempt"); return `t${calls.length}`; }, { partial() {}, final: (t) => finals.push(t), error: (e) => errors.push(e) });
  s.push(Buffer.concat([tone(0.5, 0), tone(1, 4000), tone(0.5, 0)]));
  assert.equal(calls.length, 1, "asked before the pause is over");
  s.push(Buffer.concat([tone(1, 4000), tone(0.45, 0)]));
  assert.ok(calls[0]!.aborted(), "the owner went on: the first attempt is dropped");
  assert.equal(calls.length, 2);
  s.push(tone(0.6, 0));
  await new Promise((r) => setTimeout(r, 5));
  assert.deepEqual([finals, errors.length, calls.length], [["t2"], 0, 2]);
  assert.ok(calls[1]!.sec > 2.5);
});

test("a command is cut out of a noisy room", () => {
  const segs: [number, number][] = [];
  let at = 0;
  const v = new Vad({ segment: (p) => segs.push([at - p.length / 32000, at]) }, { silenceMs: 900 });
  // Steady background, and four "words" 15 dB louder from the 6th to the 8th second.
  for (let t = 0; t < 11; t += 0.02) {
    const f = Buffer.alloc(640), word = t >= 6 && t < 8 && t % 0.5 < 0.38;
    for (let i = 0; i < 320; i++) f.writeInt16LE(Math.round((Math.random() - 0.5) * 2400 + (word ? 5500 * Math.sin(i / 6) : 0)), i * 2);
    at = t + 0.02;
    v.push(f);
  }
  const hit = segs.find(([a, b]) => a <= 6 && b >= 7.8);
  assert.ok(hit && hit[0] > 4.5 && hit[1] < 9.3, JSON.stringify(segs));
});

test("an order that repeats JARVIS's words is not an echo", () => {
  assert.equal(isEcho("Ютубро кушо", "Ютубро кушоям, ҷаноб?"), false);
  assert.equal(isEcho("Ҳа", "Ҳа, албатта мекунам"), false);
  assert.equal(isEcho("ҳаво гарм ва офтобӣ аст", "Имрӯз ҳаво гарм ва офтобӣ аст"), true);
  assert.equal(parseConsent("Ҳа, фирист"), true);
  assert.equal(parseConsent("Нафирист"), false);
});

test("instant orders: whole phrases only", async () => {
  const { matchQuick } = await import("../src/quick.ts");
  const is = (t: string, q: object | null) => assert.deepEqual(matchQuick(t), q, t);
  is("Ҷарвис, Телеграмро кушо", { do: "app", app: "Telegram", name: "Telegram" });
  is("Ютуба кшо", { do: "site", url: "https://www.youtube.com", name: "YouTube" });
  for (const t of ["мегум дар ютуб клипро мон тамошо кунам", "Дар Ютуб клипро ман тамошо кунам.", "Дар Ютуб клипҳомон тамошо кунам."]) is(t, { do: "play", query: "клипҳои нави тоҷикӣ", any: true });
  is("Дар Ютуб як суруди Мадина Акназарова мон.", { do: "play", query: "суруди Мадина Акназарова", any: false });
  is("включи песню Шабнами Сурайё", { do: "play", query: "песню Шабнами Сурайё", any: false });
  is("Садояшро паст кун.", { do: "volume", change: -20 });
  for (const t of ["Телеграмро кушо ва ба Алӣ навис", "Ба Алӣ дар Ватсап навис, ки ман дер мекунам.", "Чаро Ютубро кушодан намешавад?", "Ин клипро ман дирӯз тамошо кардам", "гузор бошад", "видео барои канал тайёр кун", "Барои Reels сенарияи сисониягӣ навис", "Ютубро накушо", "Паёмро кушо"]) is(t, null);
});
