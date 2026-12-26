"use client";

import { Eye, EyeOff } from "lucide-react";
import { useRouter, useSearchParams } from "next/navigation";
import { useState } from "react";

import { ThemeToggle } from "@/components/layout/theme-toggle";
import { Button } from "@/components/ui/button";
import { Field, Input } from "@/components/ui/field";

export function LoginForm() {
  const router = useRouter();
  const params = useSearchParams();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [show, setShow] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError(null);
    try {
      const res = await fetch("/api/auth/login", {
        method: "POST",
        headers: { "content-type": "application/json" },
        body: JSON.stringify({ email: email.trim(), password }),
      });
      if (!res.ok) {
        const data = await res.json().catch(() => null);
        const code = data?.error?.code;
        setError(
          code === "INVALID_CREDENTIALS" || code === "VALIDATION_ERROR"
            ? "The email or password is not right."
            : (data?.error?.message ?? "Sign-in failed. Please try again."),
        );
        return;
      }
      const next = params.get("next");
      router.replace(next && next.startsWith("/") && !next.startsWith("//") ? next : "/");
      router.refresh();
    } catch {
      setError("Could not reach the admin server.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="w-full max-w-md">
      <div className="mb-8 flex items-center justify-between lg:justify-end">
        <span className="flex items-center gap-2 lg:hidden">
          <span className="grid size-8 place-items-center rounded-[9px] bg-primary font-display text-lg text-on-primary">R</span>
          <span className="font-display text-lg text-ink">ReCraft Admin</span>
        </span>
        <ThemeToggle />
      </div>
      <div className="rounded-[20px] bg-surface p-6 text-text shadow-card sm:p-8">
      <h2 className="font-display text-[26px] text-text">Sign in</h2>
      <p className="mt-1.5 text-sm text-muted">Use your ReCraft account. Only admin accounts can open the panel.</p>
      <form onSubmit={submit} className="mt-7 space-y-5" noValidate>
        <Field label="Email" htmlFor="email">
          <Input id="email" type="email" autoComplete="username" required value={email} onChange={(e) => setEmail(e.target.value)} placeholder="admin@recraft.pk" />
        </Field>
        <Field label="Password" htmlFor="password">
          <div className="relative">
            <Input id="password" type={show ? "text" : "password"} autoComplete="current-password" required value={password} onChange={(e) => setPassword(e.target.value)} className="pr-10" />
            <button type="button" onClick={() => setShow((s) => !s)} className="absolute top-1/2 right-2 -translate-y-1/2 rounded-lg p-1.5 text-subtle hover:text-text" aria-label={show ? "Hide password" : "Show password"}>
              {show ? <EyeOff className="size-4" /> : <Eye className="size-4" />}
            </button>
          </div>
        </Field>
        {error ? (
          <p className="rounded-[var(--radius-panel)] bg-danger-deep px-4 py-3 text-sm text-text" role="alert">
            {error}
          </p>
        ) : null}
        <Button type="submit" variant="primary" loading={busy} disabled={!email || !password} className="w-full">
          Sign in
        </Button>
      </form>
      </div>
    </div>
  );
}
