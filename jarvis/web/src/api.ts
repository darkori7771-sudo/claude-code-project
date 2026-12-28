export class ApiError extends Error { constructor(readonly status: number, readonly code: string, message: string) { super(message); } }

export async function api<T = any>(method: string, url: string, body?: unknown): Promise<T> {
  const form = body instanceof FormData;
  let r: Response;
  try {
    r = await fetch(url, { method, credentials: "same-origin", headers: body && !form ? { "content-type": "application/json" } : undefined, body: form ? body : body ? JSON.stringify(body) : undefined });
  } catch { throw new ApiError(0, "server_offline", "The JARVIS server does not answer"); }
  const data = await r.json().catch(() => ({}));
  if (!r.ok) {
    if (r.status === 401) window.dispatchEvent(new Event("jarvis:signed-out"));
    throw new ApiError(r.status, data.code ?? "internal", data.message ?? r.statusText);
  }
  return data as T;
}

export interface Settings {
  ownerName: string; address: string; city: string; timezone: string; autoTimezone: boolean; uiLanguage: "tg" | "ru" | "en"; replyLanguage: "tg" | "ru" | "en" | "auto";
  model: string; voiceEffort: string; textEffort: string; sttProvider: string; ttsProvider: string; voiceId: string; voiceStability: number;
  humor: string; wakeWord: boolean; bargeIn: boolean; autoMemory: boolean; screenControl: boolean;
}
export interface Attachment { id: string; name: string; kind: string }
export interface Msg { key: string; role: "user" | "assistant"; text: string; attachments?: Attachment[]; sources?: { url: string; title: string }[]; tools?: { name: string; state: string }[]; interrupted?: boolean; live?: boolean; channel?: "voice" | "text"; note?: string }
export interface KeyInfo { configured: boolean; source: "env" | "vault" | null; hint: string | null }
export interface ServicesInfo {
  keys: Record<"anthropic" | "elevenlabs" | "youtube" | "telegram", KeyInfo>; localSpeech: { configured: boolean }; mac: { available: boolean };
  push: { publicKey: string; devices: number; secureOrigin: boolean };
  automations: { id: number; name: string; description: string; url: string; needs_confirm: boolean; enabled: boolean; has_auth: boolean }[];
}
