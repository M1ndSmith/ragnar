import { cn } from "@/lib/cn";

type WordmarkProps = {
  className?: string;
  glitch?: boolean;
};

export function Wordmark({ className }: WordmarkProps) {
  return (
    <img
      src="/ragnar-logo.jpg"
      alt="RAGNAR. A RAG that narrows, answers, and replies."
      className={cn("h-auto w-full max-w-56", className)}
    />
  );
}
