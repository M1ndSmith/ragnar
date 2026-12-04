"use client";

import { useEffect, useRef } from "react";
import { Button } from "@/components/ui/button";
import { Panel } from "@/components/ui/panel";
import type { ChatMessage } from "@/lib/types";

type TranscriptProps = {
  messages: ChatMessage[];
  streaming: boolean;
  hasSession: boolean;
  canClear: boolean;
  onClear: () => void;
  confirmingClear: boolean;
  onConfirmClear: () => void;
  onCancelClear: () => void;
};

export function Transcript({
  messages,
  streaming,
  hasSession,
  canClear,
  onClear,
  confirmingClear,
  onConfirmClear,
  onCancelClear,
}: TranscriptProps) {
  const endRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    endRef.current?.scrollIntoView({ block: "end" });
  }, [messages, streaming]);

  return (
    <div className="flex min-h-0 flex-1 flex-col">
      <div className="flex min-h-14 items-center justify-end gap-2 border-b border-border px-4">
        {confirmingClear ? (
          <>
            <Button variant="secondary" onClick={onConfirmClear}>
              Clear
            </Button>
            <Button variant="ghost" onClick={onCancelClear}>
              Keep
            </Button>
          </>
        ) : (
          <Button variant="outline" onClick={onClear} disabled={!canClear}>
            Clear messages
          </Button>
        )}
      </div>
      <div className="min-h-0 flex-1 overflow-y-auto px-4 py-6" aria-live="polite">
        {messages.length === 0 ? (
          <p className="text-sm text-muted-foreground">
            {hasSession ? "Ask about your files, or upload one." : "Open a session."}
          </p>
        ) : (
          <ol className="flex flex-col gap-4">
            {messages.map((message, index) => {
              const last = index === messages.length - 1;
              if (message.role === "user") {
                return (
                  <li key={`${index}-user`} className="text-sm whitespace-pre-wrap text-foreground">
                    {message.content}
                  </li>
                );
              }
              return (
                <li key={`${index}-assistant`}>
                  <Panel variant="holographic" className="px-4 py-3">
                    <p className="text-sm leading-relaxed whitespace-pre-wrap text-foreground">
                      {message.content}
                      {last && streaming ? <span className="caret text-accent">|</span> : null}
                    </p>
                  </Panel>
                </li>
              );
            })}
          </ol>
        )}
        <div ref={endRef} />
      </div>
    </div>
  );
}
