"use client";

import { useState } from "react";

import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { ApiRequestError } from "@/lib/api/client";
import { changePassword } from "@/services/auth";

type Errors = Partial<Record<"current_password" | "new_password" | "confirm" | "form", string>>;

const first = (value: string[] | string | undefined) => (Array.isArray(value) ? value.join(" ") : value);

export function ChangePasswordForm() {
  const [errors, setErrors] = useState<Errors>({});
  const [busy, setBusy] = useState(false);

  async function submit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    const next = String(form.get("new_password"));
    if (next !== form.get("confirm")) {
      setErrors({ confirm: "The two new passwords do not match." });
      return;
    }
    setBusy(true);
    setErrors({});
    try {
      await changePassword(String(form.get("current_password")), next);
      // A full load on purpose: it discards pages cached for the signed-in officer.
      // eslint-disable-next-line @next/next/no-location-assign-relative-destination
      window.location.assign("/portal");
    } catch (caught) {
      if (caught instanceof ApiRequestError) {
        const { fields, message } = caught.detail;
        const current = first(fields.current_password);
        const fresh = first(fields.new_password);
        setErrors({
          current_password: current,
          new_password: fresh,
          form: current || fresh ? undefined : message,
        });
      } else {
        setErrors({ form: "The server could not be reached." });
      }
      setBusy(false);
    }
  }

  return (
    <form method="post" onSubmit={submit} className="mt-6 space-y-4">
      <Input
        label="Current or temporary password"
        name="current_password"
        type="password"
        autoComplete="current-password"
        error={errors.current_password}
        required
      />
      <Input
        label="New password"
        name="new_password"
        type="password"
        autoComplete="new-password"
        hint="At least 12 characters."
        error={errors.new_password}
        required
      />
      <Input
        label="New password again"
        name="confirm"
        type="password"
        autoComplete="new-password"
        error={errors.confirm}
        required
      />
      {errors.form && (
        <p role="alert" className="text-danger text-sm">
          {errors.form}
        </p>
      )}
      <Button type="submit" disabled={busy} className="w-full">
        {busy ? "Saving…" : "Change password"}
      </Button>
    </form>
  );
}
