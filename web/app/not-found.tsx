import Link from "next/link";

export default function NotFound() {
  return (
    <main className="flex min-h-dvh flex-col items-center justify-center gap-4 px-6">
      <p className="text-2xl font-medium">Page not found</p>
      <Link href="/" className="text-sm text-accent underline-offset-4 hover:underline">
        Back to RAGnar
      </Link>
    </main>
  );
}
