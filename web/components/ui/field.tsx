import type { InputHTMLAttributes, TextareaHTMLAttributes } from "react";
import { cn } from "@/lib/cn";

const control =
  "w-full min-h-11 rounded-lg border border-border bg-input px-3 py-2 text-sm text-foreground placeholder:text-muted-foreground focus:border-accent focus:outline-none focus-visible:ring-2 focus-visible:ring-accent";

type FieldProps = InputHTMLAttributes<HTMLInputElement> & {
  label: string;
};

export function Field({ label, id, className, ...props }: FieldProps) {
  const fieldId = id ?? label.toLowerCase().replace(/\s+/g, "-");
  return (
    <label htmlFor={fieldId} className="block">
      <span className="text-sm text-muted-foreground">{label}</span>
      <input id={fieldId} className={cn(control, "mt-2", className)} {...props} />
    </label>
  );
}

type PromptAreaProps = TextareaHTMLAttributes<HTMLTextAreaElement> & {
  label: string;
};

export function PromptArea({ label, id, className, ...props }: PromptAreaProps) {
  const fieldId = id ?? "prompt";
  return (
    <label htmlFor={fieldId} className="block">
      <span className="sr-only">{label}</span>
      <textarea id={fieldId} className={cn(control, "min-h-24 resize-none py-3", className)} {...props} />
    </label>
  );
}
