"use client";

import { useState } from "react";

import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { apiPost, failureText } from "@/lib/api/client";

type Setup = { secret: string; qr_svg: string };

export function TwoFactorPanel({
  enabled,
  required,
  codesLeft,
}: {
  enabled: boolean;
  required: boolean;
  codesLeft: number;
}) {
  const [setup, setSetup] = useState<Setup>();
  const [codes, setCodes] = useState<string[]>();
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  function handle(work: (form: FormData) => Promise<void>) {
    return async (event: React.FormEvent<HTMLFormElement>) => {
      event.preventDefault();
      const form = new FormData(event.currentTarget);
      setBusy(true);
      setError("");
      try {
        await work(form);
      } catch (caught) {
        setError(failureText(caught));
      }
      setBusy(false);
    };
  }
  const problem = error && (
    <p role="alert" className="text-danger text-sm">
      {error}
    </p>
  );

  if (codes) {
    return (
      <Card title="Save your recovery codes">
        <p className="text-sm">
          Each code works once if you lose your phone. They are shown only now. Write them down and keep them
          somewhere safe.
        </p>
        <ul className="my-3 grid grid-cols-2 gap-1 font-mono">
          {codes.map((code) => (
            <li key={code}>{code}</li>
          ))}
        </ul>
        <Button onClick={() => window.location.reload()}>I have saved them</Button>
      </Card>
    );
  }

  if (enabled) {
    return (
      <Card title="Two-step sign-in is on">
        <p className="text-sm">Recovery codes left: {codesLeft}</p>
        {required ? (
          <p className="text-secondary mt-2 text-sm">
            Your role requires it. If you lose your phone and codes, ask the super administrator to reset it.
          </p>
        ) : (
          <form
            method="post"
            className="mt-4 space-y-3"
            onSubmit={handle(async (form) => {
              await apiPost("auth/2fa/disable/", Object.fromEntries(form));
              window.location.reload();
            })}
          >
            <Input label="Password" name="password" type="password" autoComplete="current-password" required />
            <Input label="Code from your app" name="code" autoComplete="one-time-code" required />
            {problem}
            <Button type="submit" variant="secondary" disabled={busy}>
              Turn off
            </Button>
          </form>
        )}
      </Card>
    );
  }

  return (
    <Card title="Two-step sign-in">
      <p className="text-sm">
        A code from an authenticator app on your phone, as well as your password.
        {required && <strong> Your role requires this before you can use the portal.</strong>}
      </p>
      {!setup ? (
        <form
          method="post"
          className="mt-4 space-y-3"
          onSubmit={handle(async (form) => {
            setSetup(await apiPost<Setup>("auth/2fa/setup/", Object.fromEntries(form)));
          })}
        >
          <Input label="Your password" name="password" type="password" autoComplete="current-password" required />
          {problem}
          <Button type="submit" disabled={busy}>
            Set up
          </Button>
        </form>
      ) : (
        <form
          method="post"
          className="mt-4 space-y-3"
          onSubmit={handle(async (form) => {
            const data = await apiPost<{ recovery_codes: string[] }>("auth/2fa/confirm/", {
              code: form.get("code"),
            });
            setCodes(data.recovery_codes);
          })}
        >
          <p className="text-sm">Scan this with your authenticator app, then type the 6-digit code it shows.</p>
          {/* An image element, so nothing inside the SVG can run. */}
          {/* eslint-disable-next-line @next/next/no-img-element */}
          <img src={`data:image/svg+xml;utf8,${encodeURIComponent(setup.qr_svg)}`} alt="QR code" />
          <p className="text-sm break-all">
            Or type this key into the app: <span className="font-mono">{setup.secret}</span>
          </p>
          <Input label="Code from your app" name="code" inputMode="numeric" autoComplete="one-time-code" required />
          {problem}
          <Button type="submit" disabled={busy}>
            Confirm
          </Button>
        </form>
      )}
    </Card>
  );
}
