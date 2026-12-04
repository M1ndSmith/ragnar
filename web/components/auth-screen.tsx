"use client";

import { useRouter } from "next/navigation";
import { useEffect, useState, type FormEvent } from "react";
import { Button } from "@/components/ui/button";
import { Field } from "@/components/ui/field";
import { Panel } from "@/components/ui/panel";
import { Wordmark } from "@/components/wordmark";
import { ApiError, explain, login, register } from "@/lib/api";
import { getUserToken, setUserToken } from "@/lib/storage";

export function AuthScreen() {
  const router = useRouter();
  const [mode, setMode] = useState<"sign-in" | "create">("sign-in");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [username, setUsername] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [pending, setPending] = useState(false);

  useEffect(() => {
    if (getUserToken()) router.replace("/desk");
  }, [router]);

  async function onSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError(null);
    setPending(true);
    try {
      const token =
        mode === "sign-in" ? await login(email, password) : await register(email, password, username);
      setUserToken(token);
      router.replace("/desk");
    } catch (caught) {
      if (caught instanceof ApiError && caught.status === 401) {
        setError("Incorrect email or password.");
      } else {
        setError(explain(caught));
      }
    } finally {
      setPending(false);
    }
  }

  return (
    <main className="flex min-h-dvh items-center justify-center px-4 py-16">
      <Panel title="Account" className="w-full max-w-md">
        <form onSubmit={onSubmit} className="flex flex-col gap-5 px-5 py-6">
          <Wordmark />
          <p className="text-sm text-muted-foreground">
            {mode === "sign-in" ? "Sign in" : "Create account"}
          </p>
          <Field
            label="Email"
            type="email"
            autoComplete="email"
            required
            value={email}
            onChange={(event) => setEmail(event.target.value)}
          />
          {mode === "create" ? (
            <Field
              label="Username"
              autoComplete="username"
              maxLength={50}
              value={username}
              onChange={(event) => setUsername(event.target.value)}
            />
          ) : null}
          <Field
            label="Password"
            type="password"
            autoComplete={mode === "sign-in" ? "current-password" : "new-password"}
            required
            minLength={8}
            maxLength={64}
            value={password}
            onChange={(event) => setPassword(event.target.value)}
          />
          {mode === "create" ? (
            <p className="text-sm text-muted-foreground">
              8 or more characters, with upper, lower, a number, and a symbol.
            </p>
          ) : null}
          {error ? (
            <p role="alert" className="text-sm text-destructive">
              {error}
            </p>
          ) : null}
          <Button type="submit" disabled={pending}>
            {pending ? "Please wait" : mode === "sign-in" ? "Sign in" : "Create account"}
          </Button>
          <Button
            variant="ghost"
            onClick={() => {
              setMode(mode === "sign-in" ? "create" : "sign-in");
              setError(null);
            }}
          >
            {mode === "sign-in" ? "Create account" : "Sign in"}
          </Button>
        </form>
      </Panel>
    </main>
  );
}
