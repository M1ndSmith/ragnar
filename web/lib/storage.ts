import type { UploadRecord } from "@/lib/types";

const USER_TOKEN = "ragnar.userToken";
const SESSION_ID = "ragnar.sessionId";
const SESSION_TOKEN = "ragnar.sessionToken";

export type StoredSession = {
  id: string;
  token: string;
};

function subject(token: string): string {
  try {
    const payload = token.split(".")[1];
    if (!payload) return "anon";
    const json = JSON.parse(atob(payload.replace(/-/g, "+").replace(/_/g, "/"))) as { sub?: string };
    return json.sub || "anon";
  } catch {
    return "anon";
  }
}

function uploadsKey(userToken: string): string {
  return `ragnar.uploads.${subject(userToken)}`;
}

export function getUserToken(): string | null {
  return localStorage.getItem(USER_TOKEN);
}

export function setUserToken(token: string): void {
  localStorage.setItem(USER_TOKEN, token);
}

export function clearAuth(): void {
  localStorage.removeItem(USER_TOKEN);
  clearActiveSession();
}

export function getActiveSession(): StoredSession | null {
  const id = localStorage.getItem(SESSION_ID);
  const token = localStorage.getItem(SESSION_TOKEN);
  if (!id || !token) return null;
  return { id, token };
}

export function setActiveSession(id: string, token: string): void {
  localStorage.setItem(SESSION_ID, id);
  localStorage.setItem(SESSION_TOKEN, token);
}

export function clearActiveSession(): void {
  localStorage.removeItem(SESSION_ID);
  localStorage.removeItem(SESSION_TOKEN);
}

export function getUploads(userToken: string): UploadRecord[] {
  const raw = localStorage.getItem(uploadsKey(userToken));
  if (!raw) return [];
  try {
    const parsed = JSON.parse(raw) as UploadRecord[];
    if (!Array.isArray(parsed)) return [];
    return parsed.filter((item) => typeof item.filename === "string" && typeof item.chunks === "number");
  } catch {
    return [];
  }
}

export function saveUploads(userToken: string, uploads: UploadRecord[]): void {
  localStorage.setItem(uploadsKey(userToken), JSON.stringify(uploads));
}
