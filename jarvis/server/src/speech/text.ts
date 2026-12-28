/** Text preparation for speech: Markdown removal, audio tags, sentence splitting, Tajik numbers, language guess. */

export type Lang = "tg" | "ru" | "en";
const TAGS = "laughs|chuckles|sighs|whispers|excited|curious";
const TAG = new RegExp(`\\[(?:${TAGS})\\]\\s?`, "gi");
export const stripTags = (s: string): string => s.replace(TAG, "");

/** Removes audio tags from a stream without ever flashing half a tag on screen. */
export class TagStripper {
  private held = "";
  private eatSpace = false;
  push(delta: string): string {
    const out = this.scan(this.eatSpace ? delta.trimStart() : delta);
    if (delta.trim()) this.eatSpace = !out && !this.held;
    return out;
  }
  private scan(delta: string): string {
    const s = this.held + delta;
    const open = s.lastIndexOf("[");
    // Hold back only something that could still become a known tag.
    if (open >= 0 && !s.includes("]", open) && s.length - open < 12 && /^\[[a-z]*$/i.test(s.slice(open))) {
      this.held = s.slice(open);
      return stripTags(s.slice(0, open));
    }
    this.held = "";
    return stripTags(s);
  }
  flush(): string {
    const h = this.held;
    this.held = "";
    return h;
  }
}

export function guessLang(text: string, fallback: Lang = "tg"): Lang {
  const s = stripTags(text).toLowerCase();
  if (/[ғӣқӯҳҷ]/.test(s)) return "tg";
  const cyr = (s.match(/[а-яё]/g) ?? []).length, lat = (s.match(/[a-z]/g) ?? []).length;
  if (lat > cyr * 2) return lat > 3 ? "en" : fallback;
  if (/[ыщ]|ь/.test(s)) return "ru"; // not used in modern Tajik
  if (/(^|\s)(и|в|не|на|что|это|как|вы|для|с|есть|уже)(?=\s|[.,!?]|$)/.test(s)) return "ru";
  return cyr ? "tg" : fallback;
}

const ONES = ["", "як", "ду", "се", "чор", "панҷ", "шаш", "ҳафт", "ҳашт", "нӯҳ"];
const TEENS = ["даҳ", "ёздаҳ", "дувоздаҳ", "сездаҳ", "чордаҳ", "понздаҳ", "шонздаҳ", "ҳабдаҳ", "ҳаждаҳ", "нуздаҳ"];
const TENS = ["", "", "бист", "сӣ", "чил", "панҷоҳ", "шаст", "ҳафтод", "ҳаштод", "навад"];
const HUNDREDS = ["", "сад", "дусад", "сесад", "чорсад", "панҷсад", "шашсад", "ҳафтсад", "ҳаштсад", "нӯҳсад"];
const VOWEL_END = /[аоуиеэёюяӣӯ]$/;

/** Tajik joins number groups with the enclitic «-у» / «-ю»: бисту панҷ, сиву ду, панҷоҳу як. */
function join(parts: string[]): string {
  return parts.map((p, i) => {
    if (i === parts.length - 1) return p;
    if (p.endsWith("сӣ")) return p.slice(0, -1) + "иву"; // сӣ + у = сиву
    return p + (VOWEL_END.test(p) ? "ю" : "у");
  }).join(" ");
}

export function tajikNumber(n: number): string {
  if (!Number.isSafeInteger(n) || Math.abs(n) >= 1e15) return String(n);
  if (n === 0) return "сифр";
  if (n < 0) return `минус ${tajikNumber(-n)}`;
  const triple = (x: number): string[] => {
    const out: string[] = [];
    if (x >= 100) out.push(HUNDREDS[Math.floor(x / 100)]!);
    x %= 100;
    if (x >= 10 && x < 20) out.push(TEENS[x - 10]!);
    else {
      if (x >= 20) out.push(TENS[Math.floor(x / 10)]!);
      if (x % 10) out.push(ONES[x % 10]!);
    }
    return out;
  };
  const groups: string[] = [];
  for (const [size, word] of [[1e12, "триллион"], [1e9, "миллиард"], [1e6, "миллион"], [1e3, "ҳазор"]] as const) {
    const q = Math.floor(n / size) % 1000;
    if (q) groups.push(q === 1 && size === 1e3 ? word : `${join(triple(q))} ${word}`);
  }
  return join([...groups, ...triple(n % 1000)]);
}

export const tajikOrdinal = (n: number): string => {
  const w = tajikNumber(n);
  if (w.endsWith("сӣ")) return w.slice(0, -1) + "июм";
  if (/(^|\s)се$/.test(w)) return w.slice(0, -2) + "сеюм";
  if (/(^|\s)ду$/.test(w)) return w + "юм";
  return w + "ум";
};

const MONTHS = ["январ", "феврал", "март", "апрел", "май", "июн", "июл", "август", "сентябр", "октябр", "ноябр", "декабр"];
const UNITS: Record<string, string> = { "%": "фоиз", "$": "доллар", "€": "евро", "₽": "рубл", "км": "километр", "кг": "килограмм", "°c": "дараҷа", "°": "дараҷа" };

/** Speakable Tajik. Claude is told to write numbers in words; this catches the ones it leaves as digits. */
export function normalizeTajik(text: string): string {
  return text
    .replace(/\b(\d{1,2})\.(\d{1,2})\.(\d{4})\b/g, (m, d, mo, y) => (MONTHS[mo - 1] ? `${tajikOrdinal(+d)}и ${MONTHS[mo - 1]}и соли ${tajikNumber(+y)}` : m))
    .replace(/(?<!\d)([01]?\d|2[0-3]):([0-5]\d)(?!\d)/g, (_, h, m) => `соати ${tajikNumber(+h)}${+m ? `у ${tajikNumber(+m)} дақиқа` : ""}`)
    .replace(/соати соати/g, "соати")
    .replace(/([$€₽])\s?(\d[\d\s]*(?:[.,]\d+)?)/g, "$2 $1")
    .replace(/(\d)[\s\u00a0](?=\d{3}(?!\d))/g, "$1")
    .replace(/(\d+)[.,](\d{1,2})(?!\d)/g, (_, a, b) => `${tajikNumber(+a)}у ${tajikNumber(+b)} ${b.length === 1 ? "даҳум" : "садум"}`)
    .replace(/(\d+)-?(ум|юм)(?!\p{L})/gu, (_, n) => tajikOrdinal(+n))
    .replace(/\d+/g, (d) => (d.length > 1 && d[0] === "0" ? [...d].map((x) => tajikNumber(+x)).join(" ") : tajikNumber(+d)))
    .replace(/(\s?)(%|\$|€|₽|°c|°)/gi, (_, sp, u) => ` ${UNITS[u.toLowerCase()]}`)
    .replace(/(?<=\s)(км|кг)(?!\p{L})/gu, (u) => UNITS[u]!)
    .replace(/№\s?/g, "рақами ");
}

/** Markdown and URLs do not belong in speech. */
export function speakable(text: string, lang: Lang, keepTags: boolean): string {
  let s = text
    .replace(/```[\s\S]*?(```|$)/g, " ")
    .replace(/!?\[([^\]]*)\]\([^)]*\)/g, "$1")
    .replace(/https?:\/\/\S+/g, "")
    .replace(/^\s*(?:#{1,6}|[-*+•]|>)\s+/gm, "")
    .replace(/[*_`~|#]+/g, "")
    .replace(/\p{Extended_Pictographic}|\uFE0F/gu, "");
  if (!keepTags) s = stripTags(s);
  if (lang === "tg") s = normalizeTajik(s);
  return s.replace(/\s+/g, " ").trim();
}

/** Cuts a token stream into sentences, so speech can start before the reply is finished. */
export class SentenceSplitter {
  private buf = "";
  private first = true;
  push(delta: string): string[] {
    this.buf += delta;
    const out: string[] = [];
    for (;;) {
      // A terminator counts only when followed by whitespace: "3.5" and "mmk.tj" stay whole.
      const m = /[.!?…]+["»”)\]]*\s+|\n+/g;
      let cut = -1;
      for (let r = m.exec(this.buf); r; r = m.exec(this.buf)) {
        if (this.buf.slice(0, r.index).trim().length >= 12 || r[0].includes("\n")) { cut = m.lastIndex; break; }
      }
      // A long first clause may start at a comma to cut the initial silence.
      if (cut < 0 && this.first && this.buf.length > 60) {
        const c = this.buf.slice(25).search(/[,;:—]\s/);
        if (c >= 0) cut = 25 + c + 2;
      }
      if (cut < 0) return out;
      const s = this.buf.slice(0, cut).trim();
      this.buf = this.buf.slice(cut);
      if (s) { out.push(s); this.first = false; }
    }
  }
  flush(): string[] {
    const s = this.buf.trim();
    this.buf = "";
    return s ? [s] : [];
  }
}

const norm = (s: string) => stripTags(s).toLowerCase().normalize("NFC")
  .replace(/ӣ/g, "и").replace(/ӯ/g, "у").replace(/қ/g, "к").replace(/ҳ/g, "х").replace(/ҷ/g, "ч").replace(/ғ/g, "г").replace(/ё/g, "е");
const tokens = (s: string) => norm(s).match(/[\p{L}\p{N}]+/gu) ?? [];

/**
 * Scribe sometimes writes Tajik speech in Persian script even with language_code=tg (measured, see README).
 * Commands must work either way, so both scripts are reduced to the same consonant skeleton.
 */
export const isPersianScript = (s: string): boolean => (s.match(/[\u0600-\u06FF]/g)?.length ?? 0) > (s.match(/[\u0400-\u04FF]/g)?.length ?? 0);
const FA: Record<string, string> = {
  ب: "б", پ: "п", ت: "т", ط: "т", ث: "с", س: "с", ص: "с", ج: "ч", چ: "ч", ح: "х", ه: "х", خ: "х", د: "д", ذ: "з", ز: "з", ض: "з", ظ: "з",
  ر: "р", ژ: "ж", ش: "ш", غ: "г", گ: "г", ف: "ф", ق: "к", ک: "к", ك: "к", ل: "л", م: "м", ن: "н", و: "в", v: "в", r: "р", s: "с", j: "ч",
};
const skeleton = (word: string): string => /[\u0600-\u06FF]/.test(word)
  ? [...word.replace(/(?<=.)ه$/, "")].map((c) => FA[c] ?? "").join("").replace(/(?!^)в/g, "")
  : norm(word).replace(/[аеиоуэюяъйы]/g, "").replace(/х$/, "").replace(/(?!^)в/g, "");

const FA_WAKE = /(?<!\p{L})(?:[جچژ]|دژ)ا?ر(?:و|ب|v)[یيi]?[سزصs](?!\p{L})/iu;
const FA_YES = /^(?:بله|بلی|آره|ها|باشه|تأیید|تایید|تأیید می.?کنم|تایید می.?کنم|اجرا کن)$/u;
const FA_NO = /^(?:نه|نی|لازم نیست|لازم نه|نکن|بیکار کن)$/u;
const FA_STOP = /^(?:بس|بس کن|بس است|ایست|خاموش|خاموش شو|کفایت|استاپ)$/u;
const bare = (s: string) => s.replace(/[^\p{L}\p{M}\u200c\s]/gu, " ").replace(/\s+/g, " ").trim();

/** Spellings that recognisers produce for «Джарвис» in Tajik, Russian and English. Matched after `norm`. */
const WAKE = /(?<![\p{L}])(?:д?ж|ч|дз|з)[аеэоя]+р+[вубл]+[иеыэ]*[сз]+(?:и|е|а|у|чон|ака)?(?![\p{L}])|\bj[ae]rvis\b/iu;

/** Returns the command after the wake word ("" if the word stood alone), or null when it was not said. */
export function matchWake(text: string): string | null {
  const n = norm(text), m = WAKE.exec(n) ?? FA_WAKE.exec(text.normalize("NFC"));
  if (!m) return null;
  const t = text.normalize("NFC"); // `norm` maps characters one to one, so offsets carry over
  const rest = `${t.slice(0, m.index)} ${t.slice(m.index + m[0].length)}`.replace(/^[\s,،.!?—-]+|[\s,،—-]+$/g, "").replace(/([,.!?])[\s,]+(?=[,.!?])/g, "").replace(/\s+/g, " ").replace(/\s+([,.!?])/g, "$1");
  return /[\p{L}\p{N}]/u.test(rest) ? rest : "";
}

/** Recognisers split and merge short words at will («Бас кун» came back as «Баскун»), so spaces are ignored. */
export const glue = (s: string) => tokens(s).join("");
const STOP = new Set(["бас", "бас кун", "бас аст", "ист", "исто", "хомуш", "хомуш шав", "кифоя", "стоп", "хватит", "замолчи", "тихо", "stop", "quiet", "enough", "bas", "bas kun"].map(glue));
export const isStopCommand = (text: string): boolean => {
  const s = matchWake(text) ?? text;
  return STOP.has(glue(s)) || FA_STOP.test(bare(s));
};

const YES = new Set(["ха", "бале", "оре", "майли", "хуб", "розиам", "тасдик", "тасдик мекунам", "ичро кун", "ха ичро кун", "бале ичро кун", "ха тасдик", "бале тасдик мекунам", "ха майли", "равон кун", "майлаш", "ха майлаш", "ха ха", "хо", "фирист", "ха фирист", "бале фирист", "фиристон", "ха кун", "иҷозат медиҳам", "ҳа иҷозат медиҳам", "бале иҷозат медиҳам", "иҷозат метм", "дуруст", "ха дуруст", "дуруст аст", "ок", "окей", "хорошо", "отправляй", "отправь", "да отправь", "разрешаю", "конечно", "да", "давай", "подтверждаю", "да подтверждаю", "yes", "confirm", "go ahead", "bale", "ha"].map(glue));
const NO = new Set(["не", "на", "лозим не", "не лозим не", "бекор кун", "не бекор кун", "накун", "не накун", "нафирист", "не нафирист", "лозим нест", "не лозим нест", "даркор не", "не отправляй", "не разрешаю", "нет", "отмена", "не надо", "no", "cancel"].map(glue));

/** Only a whole-utterance yes counts as approval; anything else is not consent. */
export function parseConsent(text: string): boolean | null {
  const s = matchWake(text) || text, t = glue(s);
  if (FA_YES.test(bare(s))) return true;
  if (FA_NO.test(bare(s))) return false;
  return YES.has(t) ? true : NO.has(t) ? false : null;
}

/** True when the microphone probably picked up JARVIS's own voice. */
export function isEcho(heard: string, spoken: string): boolean {
  const h = tokens(heard);
  if (!h.length) return true;
  const s = new Set(tokens(spoken));
  if (isPersianScript(heard)) {
    const sk = new Set([...s].map(skeleton));
    const known = bare(heard).split(/[\s\u200c]+/).map(skeleton).filter(Boolean);
    return known.length > 0 && known.filter((w) => sk.has(w)).length / known.length >= 0.6;
  }
  const close = (w: string) => s.has(w) || (w.length >= 5 && [...s].some((x) => x.startsWith(w.slice(0, 4))));
  // «Ютубро кушо» right after «Ютубро кушоям?» is an order, not an echo: short phrases must repeat a run of words.
  if (h.length < 4) return ` ${tokens(spoken).join(" ")} `.includes(` ${h.join(" ")} `) && h.length > 1;
  return h.filter(close).length / h.length >= 0.75;
}
export const wordCount = (s: string): number => tokens(s).length;
