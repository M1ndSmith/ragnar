"use client";

import { LogOut, Pencil, Plus, Trash2 } from "lucide-react";
import { useState } from "react";
import { Button } from "@/components/ui/button";
import { Wordmark } from "@/components/wordmark";
import { cn } from "@/lib/cn";
import type { SessionRecord } from "@/lib/types";

type SessionListProps = {
  sessions: SessionRecord[];
  activeId: string | null;
  pending: boolean;
  onCreate: () => void;
  onOpen: (session: SessionRecord) => void;
  onRename: (session: SessionRecord, name: string) => Promise<boolean>;
  onDelete: (session: SessionRecord) => Promise<boolean>;
  onSignOut: () => void;
};

export function SessionList({
  sessions,
  activeId,
  pending,
  onCreate,
  onOpen,
  onRename,
  onDelete,
  onSignOut,
}: SessionListProps) {
  const [editingId, setEditingId] = useState<string | null>(null);
  const [draft, setDraft] = useState("");
  const [confirmId, setConfirmId] = useState<string | null>(null);

  return (
    <div className="flex h-full min-h-0 flex-col gap-4 p-4">
      <Wordmark />
      <Button onClick={onCreate} disabled={pending}>
        <Plus strokeWidth={1.5} className="h-5 w-5" aria-hidden="true" />
        New session
      </Button>
      <ul className="flex min-h-0 flex-1 flex-col gap-2 overflow-y-auto">
        {sessions.map((session) => {
          const active = session.sessionId === activeId;
          const title = session.name.trim() || "Untitled";
          return (
            <li key={session.sessionId}>
              {editingId === session.sessionId ? (
                <form
                  className="flex flex-col gap-2"
                  onSubmit={(event) => {
                    event.preventDefault();
                    const name = draft.trim();
                    if (!name) return;
                    void onRename(session, name).then((saved) => {
                      if (saved) setEditingId(null);
                    });
                  }}
                >
                  <label className="sr-only" htmlFor={`rename-${session.sessionId}`}>
                    Session name
                  </label>
                  <input
                    id={`rename-${session.sessionId}`}
                    value={draft}
                    maxLength={100}
                    onChange={(event) => setDraft(event.target.value)}
                    className="min-h-11 rounded-lg border border-border bg-input px-3 text-sm text-foreground focus:outline-none focus-visible:ring-2 focus-visible:ring-accent"
                  />
                  <div className="flex gap-2">
                    <Button type="submit" className="flex-1">
                      Save
                    </Button>
                    <Button variant="ghost" className="flex-1" onClick={() => setEditingId(null)}>
                      Cancel
                    </Button>
                  </div>
                </form>
              ) : (
                <div
                  className={cn(
                    "rounded-lg border px-2 py-2",
                    active ? "border-accent bg-card" : "border-border",
                  )}
                >
                  <button
                    type="button"
                    onClick={() => onOpen(session)}
                    className="w-full truncate rounded-md text-left text-sm text-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent"
                  >
                    {title}
                  </button>
                  {confirmId === session.sessionId ? (
                    <div className="mt-2 flex gap-2">
                      <Button
                        variant="secondary"
                        className="flex-1"
                        onClick={() => {
                          void onDelete(session).then((removed) => {
                            if (removed) setConfirmId(null);
                          });
                        }}
                      >
                        Delete
                      </Button>
                      <Button variant="ghost" className="flex-1" onClick={() => setConfirmId(null)}>
                        Keep
                      </Button>
                    </div>
                  ) : (
                    <div className="mt-1 flex gap-1">
                      <button
                        type="button"
                        aria-label={`Rename ${title}`}
                        className="inline-flex min-h-11 min-w-11 items-center justify-center text-muted-foreground hover:text-accent focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent"
                        onClick={() => {
                          setEditingId(session.sessionId);
                          setDraft(session.name);
                          setConfirmId(null);
                        }}
                      >
                        <Pencil strokeWidth={1.5} className="h-4 w-4" />
                      </button>
                      <button
                        type="button"
                        aria-label={`Delete ${title}`}
                        className="inline-flex min-h-11 min-w-11 items-center justify-center text-muted-foreground hover:text-destructive focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent"
                        onClick={() => setConfirmId(session.sessionId)}
                      >
                        <Trash2 strokeWidth={1.5} className="h-4 w-4" />
                      </button>
                    </div>
                  )}
                </div>
              )}
            </li>
          );
        })}
      </ul>
      <Button variant="outline" onClick={onSignOut}>
        <LogOut strokeWidth={1.5} className="h-5 w-5" aria-hidden="true" />
        Sign out
      </Button>
    </div>
  );
}
