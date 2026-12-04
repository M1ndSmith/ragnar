export type ChatRole = "user" | "assistant";

export type ChatMessage = {
  role: ChatRole;
  content: string;
};

export type SessionRecord = {
  sessionId: string;
  name: string;
  token: string;
};

export type UploadRecord = {
  filename: string;
  chunks: number;
};

export const MAX_MESSAGE_CHARS = 3000;
export const MAX_UPLOAD_BYTES = 20 * 1024 * 1024;
