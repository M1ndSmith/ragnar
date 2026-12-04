import type { ReactNode } from "react";
import { cn } from "@/lib/cn";

type PanelProps = {
  children: ReactNode;
  className?: string;
  title?: string;
  variant?: "card" | "terminal" | "holographic";
};

export function Panel({ children, className, title, variant = "card" }: PanelProps) {
  return (
    <section className={cn("rounded-lg border border-border bg-background", className)}>
      {title ? <p className="border-b border-border px-5 py-3 text-sm text-muted-foreground">{title}</p> : null}
      {variant === "holographic" ? <div className="bg-card">{children}</div> : children}
    </section>
  );
}
