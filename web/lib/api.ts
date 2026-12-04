import type { ChatMessage, SessionRecord, UploadRecord } from "@/lib/types";

const API_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

export class ApiError extends Error {
  status: number;

  constructor(status: number, message: string) {
    super(message);
    this.status = status;
  }
}

type ErrorBody = {
  detail?: string | { errors?: Array<{ message?: string }> };
  errors?: Array<{ message?: string }>;
};

async function readError(response: Response): Promise<string> {
  try {
    const body = (await response.json()) as ErrorBody;
    if (typeof body.detail === "string" && body.detail) {
      if (body.errors?.length) {
        const messages = body.errors.map((item) => item.message).filter(Boolean);
        if (messages.length) return messages.join(" ");
      }
      return body.detail;
    }
    if (body.detail && typeof body.detail === "object" && body.detail.errors?.length) {
      return body.detail.errors.map((item) => item.message).filter(Boolean).join(" ");
    }
  } catch {
    return response.statusText || "Request failed";
  }
  return response.statusText || "Request failed";
}

async function request<T>(path: string, init: RequestInit, token?: string): Promise<T> {
  const headers = new Headers(init.headers);
  const body = init.body;
  if (body && !(body instanceof FormData) && !(body instanceof URLSearchParams) && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }
  if (token) headers.set("Authorization", `Bearer ${token}`);
  let response: Response;
  try {
    response = await fetch(`${API_URL}${path}`, {
      ...init,
      headers,
    });
  } catch {
    throw new ApiError(0, "The API is not reachable.");
  }
  if (!response.ok) throw new ApiError(response.status, await readError(response));
  if (response.status === 204) return undefined as T;
  const text = await response.text();
  if (!text) return undefined as T;
  return JSON.parse(text) as T;
}

export function explain(error: unknown): string {
  if (error instanceof ApiError) {
    if (error.status === 429) return "Wait a moment, then try again.";
    if (error.status === 0) return error.message;
    return error.message || "Request failed.";
  }
  return "Request failed.";
}

type TokenPayload = {
  access_token: string;
};

type LoginResponse = TokenPayload;

type RegisterResponse = {
  token: TokenPayload;
};

type SessionResponse = {
  session_id: string;
  name: string;
  token: TokenPayload;
};

type ChatResponse = {
  messages: ChatMessage[];
};

type StreamEvent = {
  content?: string;
  done?: boolean;
};

function toSession(session: SessionResponse): SessionRecord {
  return {
    sessionId: session.session_id,
    name: session.name,
    token: session.token.access_token,
  };
}

export async function login(email: string, password: string): Promise<string> {
  const body = new URLSearchParams();
  body.set("email", email);
  body.set("password", password);
  body.set("grant_type", "password");
  const data = await request<LoginResponse>("/api/v1/auth/login", {
    method: "POST",
    headers: { "Content-Type": "application/x-www-form-urlencoded" },
    body,
  });
  return data.access_token;
}

export async function register(email: string, password: string, username: string): Promise<string> {
  const data = await request<RegisterResponse>("/api/v1/auth/register", {
    method: "POST",
    body: JSON.stringify({
      email,
      password,
      username: username.trim() || null,
    }),
  });
  return data.token.access_token;
}

export async function listSessions(userToken: string): Promise<SessionRecord[]> {
  const data = await request<SessionResponse[]>("/api/v1/auth/sessions", { method: "GET" }, userToken);
  return data.map(toSession);
}

export async function createSession(userToken: string): Promise<SessionRecord> {
  const data = await request<SessionResponse>("/api/v1/auth/session", { method: "POST" }, userToken);
  return toSession(data);
}

export async function renameSession(session: SessionRecord, name: string): Promise<SessionRecord> {
  const body = new FormData();
  body.set("name", name);
  const data = await request<SessionResponse>(
    `/api/v1/auth/session/${session.sessionId}/name`,
    { method: "PATCH", body },
    session.token,
  );
  return toSession(data);
}

export async function deleteSession(session: SessionRecord): Promise<void> {
  await request<unknown>(`/api/v1/auth/session/${session.sessionId}`, { method: "DELETE" }, session.token);
}

export async function getMessages(sessionToken: string): Promise<ChatMessage[]> {
  const data = await request<ChatResponse>("/api/v1/chatbot/messages", { method: "GET" }, sessionToken);
  return (data.messages ?? []).filter((message) => message.role === "user" || message.role === "assistant");
}

export async function clearMessages(sessionToken: string): Promise<void> {
  await request<unknown>("/api/v1/chatbot/messages", { method: "DELETE" }, sessionToken);
}

export async function uploadDocument(sessionToken: string, file: File): Promise<UploadRecord> {
  const body = new FormData();
  body.set("file", file);
  const data = await request<{ filename: string; chunks: number }>(
    "/api/v1/documents",
    { method: "POST", body },
    sessionToken,
  );
  return { filename: data.filename, chunks: data.chunks };
}

export async function streamChat(
  sessionToken: string,
  content: string,
  onChunk: (text: string, mode: "append" | "replace") => void,
  signal?: AbortSignal,
): Promise<void> {
  let response: Response;
  try {
    response = await fetch(`${API_URL}/api/v1/chatbot/chat/stream`, {
      method: "POST",
      signal,
      headers: {
        Authorization: `Bearer ${sessionToken}`,
        "Content-Type": "application/json",
        Accept: "text/event-stream",
      },
      body: JSON.stringify({ messages: [{ role: "user", content }] }),
    });
  } catch {
    throw new ApiError(0, "The API is not reachable.");
  }
  if (!response.ok) throw new ApiError(response.status, await readError(response));
  if (!response.body) throw new ApiError(500, "The stream was empty.");

  const reader = response.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";

  const consume = (block: string): boolean => {
    const line = block
      .split("\n")
      .map((item) => item.trim())
      .find((item) => item.startsWith("data:"));
    if (!line) return false;
    let event: StreamEvent;
    try {
      event = JSON.parse(line.slice(5).trim()) as StreamEvent;
    } catch {
      return false;
    }
    if (event.done) {
      if (event.content) onChunk(event.content, "replace");
      return true;
    }
    if (event.content) onChunk(event.content, "append");
    return false;
  };

  while (true) {
    const { value, done } = await reader.read();
    if (done) break;
    buffer += decoder.decode(value, { stream: true }).replace(/\r\n/g, "\n");
    const blocks = buffer.split("\n\n");
    buffer = blocks.pop() ?? "";
    for (const block of blocks) {
      if (consume(block)) return;
    }
  }
  if (buffer.trim()) consume(buffer);
}
