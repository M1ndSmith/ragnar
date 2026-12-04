import Link from "next/link";
import { SiteHeader } from "@/components/site-header";

const shots = [
  { src: "/login-sign-in.png", alt: "Sign-in screen", caption: "Sign in" },
  {
    src: "/desk-upload.png",
    alt: "field-guide.md indexed as 4 chunks and keyboard-shortcuts-linux.pdf indexed as 10 chunks",
    caption: "field-guide.md · 4 chunks, keyboard-shortcuts-linux.pdf · 10 chunks",
  },
  { src: "/desk-signed-in.png", alt: "A new session with the composer open", caption: "Ask" },
];

const steps = [
  { name: "Sign in", text: "Open an account. Each person only sees their own sessions." },
  { name: "Upload", text: "Add a file from the shelf. The limit is 20 MB." },
  { name: "Index", text: "The file is split into chunks and stored for that account." },
  { name: "Ask", text: "Send a question. The reply is streamed from those chunks." },
];

export default function HomePage() {
  return (
    <div className="bg-background text-foreground">
      <SiteHeader />
      <main>
        <section className="mx-auto w-full max-w-[1200px] px-6 pt-16 pb-12 md:pt-24 md:pb-16">
          <img
            src="/ragnar-logo.jpg"
            alt="RAGNAR. A RAG that narrows, answers, and replies."
            className="h-auto w-full max-w-xl"
          />
          <h1 className="mt-10 max-w-3xl text-[36px] leading-tight font-medium md:text-[48px]">
            Upload a file. Ask it a question.
          </h1>
          <p className="mt-6 max-w-xl text-base leading-7 text-muted-foreground">
            Sign in, open a session, and the desk searches the files on that account.
          </p>
          <div className="mt-10 flex flex-wrap gap-3">
            <Link
              href="/desk"
              className="inline-flex min-h-11 items-center rounded-full bg-accent px-5 text-sm font-medium text-inverse-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent focus-visible:ring-offset-2"
            >
              Open the desk
            </Link>
            <Link
              href="/sign-in"
              className="inline-flex min-h-11 items-center rounded-full border border-border px-5 text-sm font-medium text-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent focus-visible:ring-offset-2"
            >
              Sign in
            </Link>
          </div>
          <p className="mt-8 text-sm text-[#606060]">Files stay on that account. Limit 20 MB.</p>
        </section>

        <section id="product" className="mx-auto w-full max-w-[1200px] px-6 pt-16 pb-12 md:pt-24 md:pb-16">
          <h2 className="text-2xl font-medium">The desk</h2>
          <img src="/desk-chat.png" alt="Replies quoting beacon code NW-4419 and the Command Palette shortcut Ctrl+Shift+P" className="mt-8 w-full rounded-lg border border-border" />
          <ul className="mt-6 grid gap-4 md:grid-cols-3">
            {shots.map((shot) => (
              <li key={shot.src}>
                <img src={shot.src} alt={shot.alt} className="w-full rounded-lg border border-border" />
                <p className="mt-3 text-sm text-muted-foreground">{shot.caption}</p>
              </li>
            ))}
          </ul>
        </section>

        <section className="mx-auto w-full max-w-[1200px] px-6 pt-16 pb-12 text-center md:pt-24 md:pb-16">
          <p className="text-sm text-muted-foreground">A reply from field-guide.md</p>
          <p className="mx-auto mt-6 max-w-3xl text-[36px] leading-tight font-medium md:text-[48px]">
            The warehouse beacon code is NW-4419.
          </p>
        </section>

        <section id="how" className="mx-auto w-full max-w-[1200px] px-6 pt-16 pb-12 md:pt-24 md:pb-16">
          <h2 className="text-2xl font-medium">How it works</h2>
          <ol className="mt-8 grid gap-6 md:grid-cols-4">
            {steps.map((step, index) => (
              <li key={step.name} className="rounded-lg bg-card p-5">
                <p className="text-sm text-muted-foreground">{index + 1}</p>
                <h3 className="mt-2 text-lg font-medium">{step.name}</h3>
                <p className="mt-2 text-sm leading-6 text-muted-foreground">{step.text}</p>
              </li>
            ))}
          </ol>
        </section>

        <section className="mx-auto grid w-full max-w-[1200px] items-center gap-8 px-6 pt-16 pb-12 md:grid-cols-2 md:pt-24 md:pb-16">
          <div>
            <h2 className="text-[36px] leading-tight font-medium md:text-[48px]">Index the file, then ask.</h2>
            <p className="mt-6 max-w-md text-base leading-7 text-muted-foreground">
              The shelf shows the filename and the chunk count when the file is ready.
            </p>
            <div className="mt-8 flex flex-wrap gap-3">
              <Link
                href="/desk"
                className="inline-flex min-h-11 items-center rounded-full bg-accent px-5 text-sm font-medium text-inverse-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent focus-visible:ring-offset-2"
              >
                Open the desk
              </Link>
              <Link
                href="/sign-in"
                className="inline-flex min-h-11 items-center rounded-full border border-border px-5 text-sm font-medium focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent focus-visible:ring-offset-2"
              >
                Sign in
              </Link>
            </div>
          </div>
          <img src="/desk-upload.png" alt="field-guide.md indexed as 4 chunks and keyboard-shortcuts-linux.pdf indexed as 10 chunks" className="w-full rounded-lg border border-border" />
        </section>
      </main>
      <footer className="border-t border-border">
        <div className="mx-auto w-full max-w-[1200px] px-6 py-12">
          <img src="/ragnar-logo.jpg" alt="RAGNAR. A RAG that narrows, answers, and replies." className="h-auto w-full max-w-sm" />
          <div className="mt-8 grid gap-8 sm:grid-cols-3">
            <div>
              <p className="text-sm font-medium">Product</p>
              <ul className="mt-3 space-y-2 text-sm text-muted-foreground">
                <li><a className="underline-offset-4 hover:underline" href="#how">How it works</a></li>
                <li><a className="underline-offset-4 hover:underline" href="#product">The desk</a></li>
              </ul>
            </div>
            <div>
              <p className="text-sm font-medium">Account</p>
              <ul className="mt-3 space-y-2 text-sm text-muted-foreground">
                <li><Link className="underline-offset-4 hover:underline" href="/sign-in">Sign in</Link></li>
                <li><Link className="underline-offset-4 hover:underline" href="/desk">Open the desk</Link></li>
              </ul>
            </div>
            <div>
              <p className="text-sm font-medium">Run</p>
              <ul className="mt-3 space-y-2 text-sm text-muted-foreground">
                <li>API on port 8000</li>
                <li>Desk on port 3000</li>
              </ul>
            </div>
          </div>
          <p className="mt-10 text-sm text-[#606060]">RAGnar. Files stay on the account that uploaded them.</p>
        </div>
      </footer>
    </div>
  );
}
