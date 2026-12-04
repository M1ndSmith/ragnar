"use client";

import { Upload } from "lucide-react";
import { useRef, useState, type DragEvent } from "react";
import { MAX_UPLOAD_BYTES, type UploadRecord } from "@/lib/types";

type FileShelfProps = {
  uploads: UploadRecord[];
  enabled: boolean;
  status: { text: string; error: boolean } | null;
  onUpload: (file: File) => void;
};

export function FileShelf({ uploads, enabled, status, onUpload }: FileShelfProps) {
  const inputRef = useRef<HTMLInputElement>(null);
  const [over, setOver] = useState(false);

  function take(file: File | undefined) {
    if (!file || !enabled) return;
    onUpload(file);
  }

  function onDrop(event: DragEvent<HTMLButtonElement>) {
    event.preventDefault();
    setOver(false);
    take(event.dataTransfer.files[0]);
  }

  return (
    <div className="flex h-full min-h-0 flex-col gap-4 p-4">
      <p className="text-sm font-medium text-foreground">Indexed for your account</p>
      <p className="text-sm text-muted-foreground">
        Files indexed from this browser. The server does not list them. Limit {Math.round(MAX_UPLOAD_BYTES / (1024 * 1024))} MB.
      </p>
      <button
        type="button"
        disabled={!enabled}
        onClick={() => inputRef.current?.click()}
        onDragOver={(event) => {
          event.preventDefault();
          if (enabled) setOver(true);
        }}
        onDragLeave={() => setOver(false)}
        onDrop={onDrop}
        className={`flex min-h-24 flex-col items-center justify-center gap-2 rounded-lg border border-dashed px-3 py-4 text-sm focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent disabled:opacity-40 ${over ? "border-accent text-accent" : "border-border text-muted-foreground"}`}
      >
        <Upload strokeWidth={1.5} className="h-5 w-5" aria-hidden="true" />
        {enabled ? "Drop a file" : "Open a session to index a file"}
      </button>
      <input
        ref={inputRef}
        type="file"
        className="sr-only"
        accept=".pdf,.doc,.docx,.ppt,.pptx,.xls,.xlsx,.txt,.md,.csv,.html,.htm"
        onChange={(event) => {
          take(event.target.files?.[0]);
          event.target.value = "";
        }}
      />
      {status ? (
        <p role="status" className={`text-sm ${status.error ? "text-destructive" : "text-foreground"}`}>
          {status.text}
        </p>
      ) : null}
      <ul className="flex min-h-0 flex-1 flex-wrap content-start gap-3 overflow-y-auto">
        {uploads.map((upload, index) => (
          <li
            key={`${upload.filename}-${index}`}
            title={`${upload.filename} · ${upload.chunks} chunks`}
            className="flex h-44 w-14 shrink-0 flex-col items-center justify-between rounded-lg border border-border bg-card px-1 py-2"
          >
            <span className="max-h-32 overflow-hidden text-[10px] text-foreground [writing-mode:vertical-rl]">
              {upload.filename}
            </span>
            <span className="text-[10px] text-muted-foreground">{upload.chunks}</span>
          </li>
        ))}
      </ul>
    </div>
  );
}
