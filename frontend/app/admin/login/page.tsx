"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { Loader2, LockKeyhole } from "lucide-react";
import { Wordmark } from "@/components/logo";

export default function AdminLoginPage() {
  const router = useRouter();
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  async function onSubmit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    setLoading(true);
    setError("");
    try {
      const res = await fetch("/api/auth/login", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          email: String(form.get("email") || ""),
          password: String(form.get("password") || ""),
        }),
      });
      if (res.ok) {
        router.replace("/admin");
        router.refresh();
        return;
      }
      const body = await res.json().catch(() => ({}));
      setError(
        res.status === 429
          ? "Too many attempts. Wait a few minutes before trying again."
          : body.detail || "Invalid email or password.",
      );
    } catch {
      setError("Network error. Please try again.");
    }
    setLoading(false);
  }

  return (
    <div className="flex min-h-screen items-center justify-center bg-paper-2 px-4 py-12">
      <div className="w-full max-w-[420px]">
        <div className="flex justify-center">
          <Wordmark />
        </div>

        <div className="mt-8 border border-line bg-paper p-6 md:p-8">
          <div className="flex items-center gap-2 text-ink-soft">
            <LockKeyhole className="h-4 w-4" aria-hidden />
            <p className="text-xs font-medium uppercase tracking-[0.12em]">Administrator sign in</p>
          </div>
          <h1 className="mt-3 text-[1.5rem]">Manage the catalogue</h1>
          <p className="mt-2 text-sm text-ink-soft">
            Single administrator account. Customers never sign in — public pages are open to everyone.
          </p>

          <form onSubmit={onSubmit} className="mt-6 space-y-4" noValidate>
            <div>
              <label className="label" htmlFor="email">
                Email address
              </label>
              <input
                id="email"
                name="email"
                type="email"
                required
                autoComplete="username"
                className="field"
                autoFocus
              />
            </div>
            <div>
              <label className="label" htmlFor="password">
                Password
              </label>
              <input
                id="password"
                name="password"
                type="password"
                required
                autoComplete="current-password"
                className="field"
              />
            </div>

            {error && (
              <p role="alert" className="border border-danger/30 bg-danger/5 p-3 text-sm text-danger">
                {error}
              </p>
            )}

            <button type="submit" className="btn btn-primary w-full" disabled={loading}>
              {loading ? (
                <>
                  <Loader2 className="h-4 w-4 animate-spin" aria-hidden /> Signing in
                </>
              ) : (
                "Sign in"
              )}
            </button>
          </form>
        </div>

        <p className="mt-5 text-center text-xs text-ink-soft">
          There is no public registration. The administrator account is created by the deployment script.
        </p>
      </div>
    </div>
  );
}
