"use client";

import Link from "next/link";
import { useState } from "react";

import { OfficerInputs, readOfficerForm } from "@/components/portal/officer-fields";
import { TemporaryPassword } from "@/components/portal/temporary-password";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { ApiRequestError } from "@/lib/api/client";
import { officerName } from "@/lib/format";
import { createOfficer } from "@/services/officers";
import type { ApiError, NewOfficer } from "@/types/api";

export function NewOfficerForm() {
  const [created, setCreated] = useState<NewOfficer>();
  const [errors, setErrors] = useState<ApiError["fields"]>({});
  const [message, setMessage] = useState("");
  const [busy, setBusy] = useState(false);

  async function submit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const fields = readOfficerForm(new FormData(event.currentTarget));
    setBusy(true);
    setErrors({});
    setMessage("");
    try {
      setCreated(await createOfficer(fields));
    } catch (caught) {
      if (caught instanceof ApiRequestError) {
        setErrors(caught.detail.fields);
        setMessage(caught.detail.message);
      } else {
        setMessage("The server could not be reached.");
      }
    }
    setBusy(false);
  }

  if (created) {
    return (
      <Card title={`Account created for ${officerName(created.user)}`}>
        <TemporaryPassword value={created.temporary_password} />
        <p className="mt-4">
          <Link href={`/portal/officers/${created.user.id}`} className="text-brand-dark underline">
            Continue to give this officer a role
          </Link>
        </p>
      </Card>
    );
  }

  return (
    <Card>
      <form method="post" onSubmit={submit} className="space-y-4">
        <OfficerInputs errors={errors} />
        {message && (
          <p role="alert" className="text-danger text-sm">
            {message}
          </p>
        )}
        <Button type="submit" disabled={busy}>
          {busy ? "Creating…" : "Create account"}
        </Button>
      </form>
    </Card>
  );
}
