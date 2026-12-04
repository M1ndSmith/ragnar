import type { ButtonHTMLAttributes } from "react";
import { cn } from "@/lib/cn";

type Variant = "default" | "secondary" | "outline" | "ghost" | "glitch";

const variants: Record<Variant, string> = {
  default: "border border-accent bg-accent text-inverse-foreground hover:brightness-110",
  secondary: "border border-destructive text-destructive hover:bg-destructive/10",
  outline: "border border-border bg-background text-foreground hover:border-foreground",
  ghost: "border border-transparent text-foreground hover:bg-card",
  glitch: "border border-accent bg-accent text-inverse-foreground hover:brightness-110",
};

type ButtonProps = ButtonHTMLAttributes<HTMLButtonElement> & {
  variant?: Variant;
};

export function Button({ variant = "default", className, type = "button", ...props }: ButtonProps) {
  return (
    <button
      type={type}
      className={cn(
        "inline-flex min-h-11 items-center justify-center gap-2 rounded-full px-5 text-sm font-medium transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent focus-visible:ring-offset-2 focus-visible:ring-offset-background disabled:cursor-not-allowed disabled:opacity-40",
        variants[variant],
        className,
      )}
      {...props}
    />
  );
}
