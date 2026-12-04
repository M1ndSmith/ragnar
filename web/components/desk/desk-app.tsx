"use client";

import { Files, Menu, X } from "lucide-react";
import { useRouter } from "next/navigation";
import { useCallback, useEffect, useRef, useState } from "react";
import { Composer } from "@/components/desk/composer";
import { FileShelf } from "@/components/desk/file-shelf";
import { SessionList } from "@/components/desk/session-list";
import { Transcript } from "@/components/desk/transcript";
import {
  ApiError,
  clearMessages,
  createSession,
  deleteSession,
  explain,
  getMessages,
  listSessions,
  renameSession,
  streamChat,
  uploadDocument,
} from "@/lib/api";
import {
  clearActiveSession,
  clearAuth,
  getActiveSession,
  getUploads,
  getUserToken,
  saveUploads,
  setActiveSession,
} from "@/lib/storage";
import { MAX_UPLOAD_BYTES, type ChatMessage, type SessionRecord, type UploadRecord } from "@/lib/types";

type Drawer = "sessions" | "files" | null;

export function DeskApp() {
  const router = useRouter();
  const [ready, setReady] = useState(false);
  const [sessions, setSessions] = useState<SessionRecord[]>([]);
  const [active, setActive] = useState<SessionRecord | null>(null);
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [uploads, setUploads] = useState<UploadRecord[]>([]);
  const [draft, setDraft] = useState("");
  const [streaming, setStreaming] = useState(false);
  const [pending, setPending] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [fileStatus, setFileStatus] = useState<{ text: string; error: boolean } | null>(null);
  const [drawer, setDrawer] = useState<Drawer>(null);
  const [confirmClear, setConfirmClear] = useState(false);
  const userToken = useRef<string | null>(null);
  const abortRef = useRef<AbortController | null>(null);
  const closeDrawerRef = useRef<HTMLButtonElement>(null);

  const signOut = useCallback(() => {
    abortRef.current?.abort();
    clearAuth();
    router.replace("/");
  }, [router]);

  const fail = useCallback(
    (caught: unknown) => {
      if (caught instanceof ApiError && caught.status === 401) {
        signOut();
        return;
      }
      setError(explain(caught));
    },
    [signOut],
  );

  const refreshSessions = useCallback(async (sessionId: string) => {
    const token = userToken.current;
    if (!token) return;
    const list = await listSessions(token);
    setSessions(list);
    const match = list.find((session) => session.sessionId === sessionId);
    if (!match) return;
    setActiveSession(match.sessionId, match.token);
    setActive(match);
  }, []);

  useEffect(() => {
    const token = getUserToken();
    if (!token) {
      router.replace("/sign-in");
      return;
    }
    userToken.current = token;
    let cancelled = false;
    (async () => {
      try {
        const list = await listSessions(token);
        if (cancelled) return;
        setSessions(list);
        const stored = getActiveSession();
        const match = stored ? list.find((session) => session.sessionId === stored.id) : undefined;
        if (match) {
          setActive(match);
          setActiveSession(match.sessionId, match.token);
          setMessages(await getMessages(match.token));
        } else {
          clearActiveSession();
        }
      } catch (caught) {
        if (!cancelled) fail(caught);
      } finally {
        if (!cancelled) {
          setUploads(getUploads(token));
          setReady(true);
        }
      }
    })();
    return () => {
      cancelled = true;
      abortRef.current?.abort();
    };
  }, [fail, router]);

  async function openSession(session: SessionRecord) {
    setError(null);
    setConfirmClear(false);
    setActive(session);
    setActiveSession(session.sessionId, session.token);
    setDrawer(null);
    try {
      setMessages(await getMessages(session.token));
    } catch (caught) {
      fail(caught);
    }
  }

  async function onCreate() {
    const token = userToken.current;
    if (!token) return;
    setPending(true);
    setError(null);
    try {
      const created = await createSession(token);
      setSessions((current) => [created, ...current.filter((session) => session.sessionId !== created.sessionId)]);
      setActive(created);
      setActiveSession(created.sessionId, created.token);
      setMessages([]);
      setDrawer(null);
    } catch (caught) {
      fail(caught);
    } finally {
      setPending(false);
    }
  }

  async function onRename(session: SessionRecord, name: string): Promise<boolean> {
    setError(null);
    try {
      const updated = await renameSession(session, name);
      setSessions((current) => current.map((item) => (item.sessionId === updated.sessionId ? updated : item)));
      if (active?.sessionId === updated.sessionId) {
        setActive(updated);
        setActiveSession(updated.sessionId, updated.token);
      }
      return true;
    } catch (caught) {
      fail(caught);
      return false;
    }
  }

  async function onDelete(session: SessionRecord): Promise<boolean> {
    setError(null);
    try {
      await deleteSession(session);
      const token = userToken.current;
      const list = token ? await listSessions(token) : [];
      setSessions(list);
      if (active?.sessionId === session.sessionId) {
        clearActiveSession();
        setActive(null);
        setMessages([]);
      }
      return true;
    } catch (caught) {
      fail(caught);
      return false;
    }
  }

  async function onClear() {
    if (!active) return;
    setError(null);
    try {
      await clearMessages(active.token);
      setMessages([]);
      setConfirmClear(false);
    } catch (caught) {
      fail(caught);
    }
  }

  async function onSend() {
    if (!active || streaming) return;
    const content = draft.trim();
    if (!content) return;
    const wasEmpty = messages.length === 0 || !active.name.trim();
    setDraft("");
    setError(null);
    setMessages((current) => [...current, { role: "user", content }, { role: "assistant", content: "" }]);
    setStreaming(true);
    const controller = new AbortController();
    abortRef.current = controller;
    try {
      await streamChat(
        active.token,
        content,
        (text, mode) => {
          setMessages((current) => {
            const next = [...current];
            const last = next[next.length - 1];
            if (!last || last.role !== "assistant") return current;
            next[next.length - 1] = {
              role: "assistant",
              content: mode === "append" ? last.content + text : text,
            };
            return next;
          });
        },
        controller.signal,
      );
      if (wasEmpty) {
        await refreshSessions(active.sessionId);
        window.setTimeout(() => {
          void refreshSessions(active.sessionId).catch(() => undefined);
        }, 1500);
      }
    } catch (caught) {
      if (caught instanceof DOMException && caught.name === "AbortError") return;
      const message = explain(caught);
      setMessages((current) => {
        const next = [...current];
        const last = next[next.length - 1];
        if (last?.role === "assistant") next[next.length - 1] = { role: "assistant", content: message };
        return next;
      });
      if (caught instanceof ApiError && caught.status === 401) signOut();
    } finally {
      setStreaming(false);
    }
  }

  async function onUpload(file: File) {
    if (!active) return;
    setFileStatus(null);
    if (file.size === 0) {
      setFileStatus({ text: "Empty file.", error: true });
      return;
    }
    if (file.size > MAX_UPLOAD_BYTES) {
      setFileStatus({ text: "File exceeds the 20 MB upload limit.", error: true });
      return;
    }
    setFileStatus({ text: `Indexing ${file.name}`, error: false });
    try {
      const uploaded = await uploadDocument(active.token, file);
      const token = userToken.current;
      if (token) {
        const next = [uploaded, ...getUploads(token)];
        saveUploads(token, next);
        setUploads(next);
      }
      setFileStatus({ text: `Indexed ${uploaded.filename} · ${uploaded.chunks} chunks`, error: false });
    } catch (caught) {
      if (caught instanceof ApiError && caught.status === 401) {
        signOut();
        return;
      }
      setFileStatus({ text: explain(caught), error: true });
    }
  }

  useEffect(() => {
    if (drawer) closeDrawerRef.current?.focus();
  }, [drawer]);

  if (!ready) {
    return (
      <main className="flex min-h-dvh items-center justify-center">
        <p className="text-sm text-muted-foreground">Opening the desk</p>
      </main>
    );
  }

  const shelf = (
    <FileShelf uploads={uploads} enabled={Boolean(active) && !streaming} status={fileStatus} onUpload={(file) => void onUpload(file)} />
  );
  const sessionsPanel = (
    <SessionList
      sessions={sessions}
      activeId={active?.sessionId ?? null}
      pending={pending || streaming}
      onCreate={() => void onCreate()}
      onOpen={(session) => void openSession(session)}
      onRename={onRename}
      onDelete={onDelete}
      onSignOut={signOut}
    />
  );

  return (
    <div className="flex h-dvh flex-col lg:grid lg:grid-cols-[240px_minmax(0,1fr)_280px]">
      <aside className="hidden min-h-0 border-r border-border lg:block">{sessionsPanel}</aside>
      <main className="flex min-h-0 min-w-0 flex-1 flex-col">
        <header className="flex min-h-14 items-center justify-between border-b border-border px-3 lg:hidden">
          <button
            type="button"
            aria-label="Sessions"
            className="inline-flex min-h-11 min-w-11 items-center justify-center rounded-full text-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent"
            onClick={() => setDrawer("sessions")}
          >
            <Menu strokeWidth={1.5} className="h-5 w-5" />
          </button>
          <img src="/ragnar-logo.jpg" alt="RAGNAR" className="h-10 w-auto" />
          <button
            type="button"
            aria-label="Files"
            className="inline-flex min-h-11 min-w-11 items-center justify-center rounded-full text-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent"
            onClick={() => setDrawer("files")}
          >
            <Files strokeWidth={1.5} className="h-5 w-5" />
          </button>
        </header>
        {error ? (
          <p role="alert" className="border-b border-destructive/40 px-4 py-2 text-sm text-destructive">
            {error}
          </p>
        ) : null}
        <Transcript
          messages={messages}
          streaming={streaming}
          hasSession={Boolean(active)}
          canClear={Boolean(active) && messages.length > 0 && !streaming}
          confirmingClear={confirmClear}
          onClear={() => setConfirmClear(true)}
          onConfirmClear={() => void onClear()}
          onCancelClear={() => setConfirmClear(false)}
        />
        <Composer value={draft} disabled={!active || streaming} onChange={setDraft} onSend={() => void onSend()} />
      </main>
      <aside className="hidden min-h-0 border-l border-border lg:block">{shelf}</aside>
      {drawer ? (
        <div className="fixed inset-0 z-40 lg:hidden">
          <button type="button" aria-label="Close" className="absolute inset-0 bg-inverse/40" onClick={() => setDrawer(null)} />
          <div
            role="dialog"
            aria-modal="true"
            aria-label={drawer === "sessions" ? "Sessions" : "Files"}
            className={
              drawer === "sessions"
                ? "absolute inset-y-0 left-0 flex w-[min(100%,280px)] flex-col border-r border-border bg-background"
                : "absolute inset-x-0 bottom-0 max-h-[70dvh] overflow-y-auto rounded-t-lg border-t border-border bg-background"
            }
          >
            <div className="flex justify-end px-2 pt-2">
              <button
                ref={closeDrawerRef}
                type="button"
                aria-label="Close panel"
                className="inline-flex min-h-11 min-w-11 items-center justify-center text-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent"
                onClick={() => setDrawer(null)}
              >
                <X strokeWidth={1.5} className="h-5 w-5" />
              </button>
            </div>
            {drawer === "sessions" ? sessionsPanel : shelf}
          </div>
        </div>
      ) : null}
    </div>
  );
}
