export interface Video { id: string; title: string; channel: string; seconds: number | null; views: string }

const clock = (s: string | undefined): number | null => (s && /^[\d:]+$/.test(s) ? s.split(":").reduce((t, x) => t * 60 + Number(x), 0) : null);

/** Reads the videos out of a YouTube search page, in the order YouTube shows them. */
export function parseResults(html: string): Video[] {
  const m = /var ytInitialData = (\{.*?\});<\/script>/s.exec(html);
  if (!m) return [];
  const out: Video[] = [], seen = new Set<string>();
  const walk = (o: any): void => {
    if (!o || typeof o !== "object") return;
    const v = o.videoRenderer;
    if (v && /^[\w-]{11}$/.test(v.videoId ?? "") && !seen.has(v.videoId)) {
      seen.add(v.videoId);
      out.push({ id: v.videoId, title: (v.title?.runs ?? []).map((r: any) => r.text).join(""), channel: v.ownerText?.runs?.[0]?.text ?? "", seconds: clock(v.lengthText?.simpleText), views: v.viewCountText?.simpleText ?? "" });
    }
    for (const x of Array.isArray(o) ? o : Object.values(o)) walk(x);
  };
  walk(JSON.parse(m[1]!));
  return out;
}

/** An ordinary YouTube search, without an API key. */
export async function search(base: string, query: string, signal: AbortSignal): Promise<Video[]> {
  const res = await fetch(`${base}/results?${new URLSearchParams({ search_query: query, hl: "en" })}`, {
    headers: { "accept-language": "en", cookie: "SOCS=CAI", "user-agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.0 Safari/605.1.15" },
    signal: AbortSignal.any([signal, AbortSignal.timeout(12_000)]),
  });
  if (!res.ok) throw new Error(`YouTube answered HTTP ${res.status}`);
  return parseResults(await res.text());
}
