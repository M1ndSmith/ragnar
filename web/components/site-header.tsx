"use client";

import Link from "next/link";
import { Menu, X } from "lucide-react";
import { useState } from "react";

const links = [
  { href: "/#how", label: "How it works" },
  { href: "/sign-in", label: "Sign in" },
];

export function SiteHeader() {
  const [open, setOpen] = useState(false);

  return (
    <header className="border-b border-border">
      <div className="mx-auto flex min-h-16 w-full max-w-[1200px] items-center justify-between px-6">
        <Link href="/" className="focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent">
          <img src="/ragnar-logo.jpg" alt="RAGNAR" className="h-14 w-auto" />
        </Link>
        <nav className="hidden items-center gap-6 md:flex" aria-label="Site">
          {links.map((link) => (
            <Link key={link.href} href={link.href} className="text-sm text-foreground underline-offset-4 hover:underline focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent">
              {link.label}
            </Link>
          ))}
          <Link
            href="/desk"
            className="inline-flex min-h-11 items-center rounded-full bg-accent px-5 text-sm font-medium text-inverse-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent focus-visible:ring-offset-2"
          >
            Open the desk
          </Link>
        </nav>
        <button
          type="button"
          className="inline-flex min-h-11 min-w-11 items-center justify-center rounded-full text-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent md:hidden"
          aria-expanded={open}
          aria-label={open ? "Close menu" : "Open menu"}
          onClick={() => setOpen((value) => !value)}
        >
          {open ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
        </button>
      </div>
      {open ? (
        <nav className="flex flex-col gap-1 border-t border-border px-6 py-4 md:hidden" aria-label="Site">
          {links.map((link) => (
            <Link key={link.href} href={link.href} className="inline-flex min-h-11 items-center text-sm" onClick={() => setOpen(false)}>
              {link.label}
            </Link>
          ))}
          <Link href="/desk" className="inline-flex min-h-11 items-center text-sm font-medium text-accent" onClick={() => setOpen(false)}>
            Open the desk
          </Link>
        </nav>
      ) : null}
    </header>
  );
}
