"use client";

import { useState } from "react";

import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { ApiRequestError } from "@/lib/api/client";
import { signIn } from "@/services/auth";

export function LoginForm() {
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [needsCode, setNeedsCode] = useState(false);

  async function submit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    setBusy(true);
    setError("");
    try {
      const me = await signIn(
        String(form.get("identifier")),
        String(form.get("password")),
        String(form.get("code") ?? ""),
      );
      const next = me.must_change_password
        ? "/portal/change-password"
        : me.must_set_up_two_factor
          ? "/portal/security"
          : "/portal";
      // Full load, so the server renders with the new session.
      window.location.assign(next);
    } catch (caught) {
      if (caught instanceof ApiRequestError && caught.detail.code === "two_factor_required") {
        setNeedsCode(true);
        setBusy(false);
        return;
      }
      setError(caught instanceof ApiRequestError ? caught.detail.message : "The server could not be reached.");
      setBusy(false);
    }
  }

  return (
    // method="post" keeps the password out of the address bar if scripts have not loaded.
    <form method="post" onSubmit={submit} className="mt-6 space-y-4">
      <Input label="Email address or phone number" name="identifier" autoComplete="username" required />
      <Input label="Password" name="password" type="password" autoComplete="current-password" required />
      {needsCode && (
        <Input
          label="Code from your authenticator app"
          name="code"
          autoComplete="one-time-code"
          hint="Or one of your recovery codes."
          autoFocus
          required
        />
      )}
      {error && (
        <p role="alert" className="text-danger text-sm">
          {error}
        </p>
      )}
      <Button type="submit" disabled={busy} className="w-full">
        {busy ? "Signing in…" : "Sign in"}
      </Button>
      <p className="text-secondary text-sm">Forgot your password? Ask an administrator for a temporary one.</p>
    </form>
  );
}
