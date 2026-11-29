"use client";

import { useRouter } from "next/navigation";
import { useState } from "react";

import { OfficerInputs, readOfficerForm } from "@/components/portal/officer-fields";
import { TemporaryPassword } from "@/components/portal/temporary-password";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { ConfirmButton } from "@/components/ui/confirm-button";
import { ApiRequestError, apiPost } from "@/lib/api/client";
import { resetPassword, setActive, updateOfficer } from "@/services/officers";
import type { ApiError, Officer } from "@/types/api";

export function OfficerAccount({ officer }: { officer: Officer }) {
  const router = useRouter();
  const [errors, setErrors] = useState<ApiError["fields"]>({});
  const [message, setMessage] = useState("");
  const [saved, setSaved] = useState(false);
  const [password, setPassword] = useState("");

  async function save(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const fields = readOfficerForm(new FormData(event.currentTarget));
    setErrors({});
    setMessage("");
    setSaved(false);
    try {
      await updateOfficer(officer.id, fields);
      setSaved(true);
      router.refresh();
    } catch (caught) {
      if (caught instanceof ApiRequestError) {
        setErrors(caught.detail.fields);
        setMessage(caught.detail.message);
      } else {
        setMessage("The server could not be reached.");
      }
    }
  }

  return (
    <>
      <Card title="Details">
        <form method="post" onSubmit={save} className="space-y-4">
          <OfficerInputs officer={officer} errors={errors} />
          {message && (
            <p role="alert" className="text-danger text-sm">
              {message}
            </p>
          )}
          {saved && (
            <p role="status" className="text-success text-sm">
              Saved.
            </p>
          )}
          <Button type="submit">Save changes</Button>
        </form>
      </Card>

      <Card title="Sign-in">
        <div className="flex flex-col items-start gap-3">
          {officer.is_active && (
            <ConfirmButton
              label="Reset password"
              question="This signs the officer out everywhere."
              action={async () => {
                const result = await resetPassword(officer.id);
                setPassword(result.temporary_password);
                router.refresh();
              }}
            />
          )}
          <ConfirmButton
            label="Reset two-step sign-in"
            question="Only if the officer lost their phone and recovery codes."
            action={async () => {
              await apiPost(`accounts/users/${officer.id}/reset-two-factor/`);
              router.refresh();
            }}
          />
          <ConfirmButton
            key={String(officer.is_active)}
            label={officer.is_active ? "Deactivate" : "Reactivate"}
            question={officer.is_active ? "They will not be able to sign in." : "They will be able to sign in."}
            action={async () => {
              await setActive(officer.id, !officer.is_active);
              setPassword("");
              router.refresh();
            }}
          />
        </div>
        {password && <TemporaryPassword value={password} />}
      </Card>
    </>
  );
}
