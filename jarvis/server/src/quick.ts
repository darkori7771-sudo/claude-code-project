import { matchWake } from "./speech/text.ts";

/**
 * Everyday orders that need no thinking are carried out at once, without a round trip to Claude. Only a phrase that is
 * an order from beginning to end matches; anything longer or less certain goes to Claude as before.
 */
export type Quick =
  | { do: "site"; url: string; name: string }
  | { do: "app"; app: string; name: string }
  | { do: "play"; query: string; any: boolean }
  | { do: "another" } | { do: "stop" } | { do: "time" }
  | { do: "volume"; change: number | "mute" };

// One character in, one character out, so positions in the simplified text are positions in the original.
const plain = (s: string): string => s.normalize("NFC").toLowerCase()
  .replace(/ӣ/g, "и").replace(/ӯ/g, "у").replace(/қ/g, "к").replace(/ҳ/g, "х").replace(/ҷ/g, "ч").replace(/ғ/g, "г").replace(/ё/g, "е").replace(/[^\p{L}\p{N}]/gu, " ");

const site = (url: string) => ({ site: `https://${url}` }), app = (name: string) => ({ app: name });
const PLACES: [RegExp, string, { site?: string; app?: string }][] = [
  [/^(?:ютю?уб|ю тю?б|ютю?б|ютап|youtube|you tube)$/, "YouTube", site("www.youtube.com")],
  [/^(?:инстаграмм?|инстаграм|инста|instagram)$/, "Instagram", site("www.instagram.com")],
  [/^(?:телеграмм?|телега|telegram)$/, "Telegram", app("Telegram")],
  [/^(?:ватсап|вацап|вотсап|вотсапп|ватсапп|whatsapp|whats app)$/, "WhatsApp", app("WhatsApp")],
  [/^(?:гугл|гугол|google)$/, "Google", site("www.google.com")],
  [/^(?:фейсбук|фейсбу|facebook)$/, "Facebook", site("www.facebook.com")],
  [/^(?:тик ?ток|tik ?tok)$/, "TikTok", site("www.tiktok.com")],
  [/^(?:почта|чимейл|гмейл|gmail)$/, "Gmail", site("mail.google.com")],
  [/^(?:сафари|safari)$/, "Safari", app("Safari")],
  [/^(?:хром|chrome|гугл хром)$/, "Chrome", app("Google Chrome")],
  [/^(?:калкулятор|калькулятор|calculator)$/, "Calculator", app("Calculator")],
  [/^(?:заметки|заметка|notes|кайдхо)$/, "Notes", app("Notes")],
  [/^(?:фото|фотохо|аксхо|photos)$/, "Photos", app("Photos")],
  [/^(?:файндер|finder)$/, "Finder", app("Finder")],
  [/^(?:капкат|кап кат|capcut)$/, "CapCut", app("CapCut")],
];
const YT = "(?:ютю?уб|ютю?б|ютап|youtube|you tube)";
const FILLER = /^(?:(?:лутфан|илтимос|пожалуйста|хуб|акнун|хозир|давай|слушай|ну|э|а|ман|мегум|мегуям|мегам|гуфтам|мехохам|мехом|мехум|бие|биё|барои ман|бра ман|бароям|ба ман)\s+)+/;
const TAIL = /\s+(?:лутфан|илтимос|пожалуйста|хозир|дига|дигар да|да|те|бте|а)$/;
const OPEN = "(?:кушо|кшо|кушой|кушоед|бикушо|бкшо|кушода те|кушода дех|боз кун|воз кун|воз кн|боз кн|дакун)";
const PLAY = "(?:мон|мони|монед|бимон|бмон|гузор|гузоред|пахш кун|пахш кн|чалон|ичро кун|кушо|кшо|бигзор|еб|ебед|нишон те|нишон дех|нишон бте|включи|поставь)";
const WATCH = /\s+(?:ман|мон|ки|то|те)?\s*(?:(?:тамошо|тамшо|томошо|гуш)\s+(?:кунам|кнам|кунем|кнем|мекунам|мекнам)|бубинам|бинам|бинем|шунавам|гуш кунам)$/;
const KIND = "(?:клип|суруд|мусик|музик|музык|песн|видео|кино|филм|фильм|мултфилм|мультфильм|тарона|рак?с)";

/** Endings and small words that belong to the order, not to what is searched for. */
function cleanQuery(original: string): { query: string; any: boolean } {
  let q = original.replace(/[.,!?«»"…]/g, " ").replace(/\s+/g, " ").trim();
  q = q.replace(/(клип|суруд|видео|мусиқӣ|кино|филм)(ҳо|хо)?(ро|ра|а)?(мон|ман)?(?=\s|$)/giu, "$1$2");
  for (let old = ""; old !== q;) {
    old = q;
    q = q.replace(/^(?:ягон|як|ягонта|якта|то|какой-нибудь|какую-нибудь|мне|ба ман|барои ман|нав)\s+/iu, "").replace(/\s+(?:ро|ра|мон|ман|мне)$/iu, "").trim();
  }
  if (!q || /^(?:клип|видео)(?:ҳо|хо)?$/iu.test(q)) return { query: "клипҳои нави тоҷикӣ", any: true };
  if (/^(?:суруд|мусиқӣ|мусики|музика|музыка|музыку|песня|песню)(?:ҳо|хо)?$/iu.test(q)) return { query: "сурудҳои нави тоҷикӣ", any: true };
  return { query: q, any: false };
}

export function matchQuick(raw: string): Quick | null {
  const command = matchWake(raw) || raw;
  let s = command.normalize("NFC"), p = plain(s);
  const cut = (from: number, to: number) => { s = s.slice(from, to); p = p.slice(from, to); };
  const trim = () => cut(p.length - p.trimStart().length, p.trimEnd().length);
  trim();
  const f = FILLER.exec(p);
  if (f && f[0].length < p.length) { cut(f[0].length, p.length); trim(); }
  const e = TAIL.exec(p);
  if (e) { cut(0, e.index); trim(); }
  const one = p.replace(/\s+/g, " ");
  if (!one || one.split(" ").length > 12 || /(?:^| )(?:ва|баъд|агар|накун|нест|чаро|барои чи|почему|зачем|если|потом)(?: |$)/.test(one)) return null;

  if (/^(?:хозир )?соат чанд(?: аст| шуд| шудай| шудаст)?$|^(?:сколько времени|который час|сколько время)$/.test(one)) return { do: "time" };

  const sound = "(?:садо|садоя|садои|овоз|овози|звук|громкость)(?:ро|ра|а|яшро|яшра|ашро|ашра|ша|шро)?";
  if (new RegExp(`^(?:${sound} )?(?:баландтар|баланд|зиедтар|зиед)(?: кун| кн| кунед| шавад)$|^(?:сделай )?(?:по)?громче$|^прибавь звук$`).test(one)) return { do: "volume", change: 20 };
  if (new RegExp(`^(?:${sound} )?(?:пасттар|паст|камтар|кам)(?: кун| кн| кунед)$|^(?:сделай )?(?:по)?тише$|^убавь звук$`).test(one)) return { do: "volume", change: -20 };
  if (new RegExp(`^${sound} (?:хомуш|гум|бардор|махкам)(?: кун| кн)?$|^выключи звук$`).test(one)) return { do: "volume", change: "mute" };

  if (new RegExp(`^${KIND}\\p{L}* (?:бас|бас кун|хомуш кун|хомуш кн|пуш|махкам кун|махкам кн|банд кун|кат кун|катъ кун|нигох дор|манъ кун)$|^(?:выключи|останови|закрой) ${KIND}\\p{L}*$`, "u").test(one)) return { do: "stop" };
  if (new RegExp(`^(?:дигар|дигара|дигарашро|дигарша|дигараш|дигарро|дига|дигаша|дигеша)(?: ${KIND}\\p{L}*)? ${PLAY}$|^(?:включи |давай )?(?:следующий|следующую|следующее|другой|другую|другое)(?: ${KIND}\\p{L}*)?$`, "u").test(one)) return { do: "another" };

  // «Телеграмро кушо», «барномаи Ватсапа кшо», «открой ютуб»
  const o = new RegExp(`^(?:барномаи |барномаа |сайти |программаи )?(.+?)(?: ро| ра)? ${OPEN}$`).exec(one) ?? /^(?:открой|запусти|открывай) (?:сайт |приложение |программу )?(.+)$/.exec(one);
  if (o) for (const [re, name, to] of PLACES) {
    const word = o[1]!;
    if ([word, word.replace(/(?:ро|ра|а|у)$/, "")].some((w) => re.test(w))) return to.app ? { do: "app", app: to.app, name } : { do: "site", url: to.site!, name };
  }

  // «Дар Ютуб … мон», «дар Ютуб … тамошо кунам», «суруди … мон», «включи песню …»
  const query = (from: number, to: number): Quick => ({ do: "play", ...cleanQuery(s.slice(from, to)) });
  const place = new RegExp(`^(?:дар|да|аз|а|в|на)\\s+${YT}(?:\\s*(?:ро|ра|е|а))?\\s+`).exec(p) ?? new RegExp(`^${YT}(?:да|а|ба)?\\s+`).exec(p);
  const from = place ? place[0].length : 0, rest = p.slice(from);
  const about = place !== null || new RegExp(`(?:^|\\s)${KIND}`).test(rest);
  if (about) {
    const watch = WATCH.exec(rest), verb = new RegExp(`(?:^|\\s+)${PLAY}$`).exec(watch ? rest.slice(0, watch.index) : rest);
    if (verb) return query(from, from + verb.index);
    if (watch && (place || new RegExp(`${KIND}(?:хо)?(?:ро|ра|а)?(?:мон|ман)?$`).test(rest.slice(0, watch.index)))) return query(from, from + watch.index);
  }
  const ru = new RegExp(`^(?:включи|поставь|найди|покажи)(?:\\s+мне)?(?:\\s+(?:на|в)\\s+${YT}е?)?\\s+`).exec(p);
  if (ru) {
    const end = new RegExp(`\\s+(?:на|в)\\s+${YT}е?$`).exec(p), body = p.slice(ru[0].length, end?.index);
    if (end || new RegExp(YT).test(ru[0]) || (/^(?:включи|поставь)/.test(p) && new RegExp(`(?:^|\\s)${KIND}`).test(body))) return query(ru[0].length, end?.index ?? p.length);
  }
  return null;
}

type Lang = "tg" | "ru" | "en";
/** What is said after the order was carried out. */
export const DONE: Record<Quick["do"], Record<Lang, string>> = {
  site: { tg: "Кушодам.", ru: "Открыл.", en: "Opened." }, app: { tg: "Кушодам.", ru: "Открыл.", en: "Opened." },
  play: { tg: "Марҳамат, мондам.", ru: "Включаю.", en: "Playing it." }, another: { tg: "Мана, дигараш.", ru: "Вот другое.", en: "Here is another." },
  stop: { tg: "Пӯшидам.", ru: "Закрыл.", en: "Stopped." }, volume: { tg: "Шуд.", ru: "Готово.", en: "Done." }, time: { tg: "Соат", ru: "Сейчас", en: "It is" },
};
