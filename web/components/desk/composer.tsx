"use client";

import { type FormEvent, type KeyboardEvent } from "react";
import { Button } from "@/components/ui/button";
import { PromptArea } from "@/components/ui/field";
import { MAX_MESSAGE_CHARS } from "@/lib/types";

type ComposerProps = {
  value: string;
  disabled: boolean;
  onChange: (value: string) => void;
  onSend: () => void;
};

export function Composer({ value, disabled, onChange, onSend }: ComposerProps) {
  const over = value.length > MAX_MESSAGE_CHARS;
  const empty = value.trim().length === 0;

  function submit(event?: FormEvent) {
    event?.preventDefault();
    if (disabled || over || empty) return;
    onSend();
  }

  function onKeyDown(event: KeyboardEvent<HTMLTextAreaElement>) {
    if (event.key === "Enter" && !event.shiftKey) {
      event.preventDefault();
      submit();
    }
  }

  return (
    <form onSubmit={submit} className="border-t border-border p-4">
      <PromptArea
        label="Message"
        value={value}
        maxLength={MAX_MESSAGE_CHARS}
        placeholder="Ask about your files"
        disabled={disabled}
        onChange={(event) => onChange(event.target.value)}
        onKeyDown={onKeyDown}
      />
      <div className="mt-3 flex items-center justify-between gap-3">
        <p className={`text-xs ${over ? "text-destructive" : "text-muted-foreground"}`}>
          {value.length}/{MAX_MESSAGE_CHARS}
        </p>
        <Button type="submit" disabled={disabled || over || empty}>
          Send
        </Button>
      </div>
    </form>
  );
}
