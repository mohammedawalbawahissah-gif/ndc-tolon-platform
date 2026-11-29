"use client";

import { useRouter } from "next/navigation";
import { useState } from "react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import type { Resource } from "@/config/resources";
import { apiPost, apiPut, failureText } from "@/lib/api/client";
import type { TranslationState } from "@/services/portal-read";

export function TranslationEditor({
  path,
  fields,
  state,
}: {
  path: string;
  fields: NonNullable<Resource["translations"]>;
  state: TranslationState;
}) {
  const router = useRouter();
  const [values, setValues] = useState(state.values);
  const [comment, setComment] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const base = `${path}/translations/${state.language}`;
  const changed = fields.some((f) => values[f.name] !== state.values[f.name]);

  async function run(work: () => Promise<unknown>) {
    setBusy(true);
    setError("");
    try {
      await work();
      setComment("");
      router.refresh();
    } catch (caught) {
      setError(failureText(caught));
    }
    setBusy(false);
  }

  return (
    <section className="border-border bg-background mt-4 max-w-2xl rounded-lg border p-4">
      <h2 className="flex items-center gap-2 font-semibold">
        {state.language_name} wording
        <Badge tone={state.status === "approved" ? "good" : "neutral"}>{state.status_name}</Badge>
      </h2>
      {state.language === "dag" && (
        <p className="text-secondary mt-1 text-sm">Enter wording written or checked by a Dagbani speaker.</p>
      )}
      {state.review_comment && (
        <p className="bg-brand-light text-brand-dark mt-2 rounded-md p-2 text-sm">
          Returned: {state.review_comment}
        </p>
      )}
      <form
        className="mt-3 space-y-3"
        onSubmit={(event) => {
          event.preventDefault();
          void run(() => apiPut(`${base}/`, values));
        }}
      >
        {fields.map((field) => {
          const props = {
            value: values[field.name] ?? "",
            readOnly: !state.can_edit,
            required: field.required,
            lang: state.language,
            className: "border-border bg-background mt-1 w-full rounded-md border px-3 py-2",
            onChange: (event: React.ChangeEvent<HTMLInputElement | HTMLTextAreaElement>) =>
              setValues({ ...values, [field.name]: event.target.value }),
          };
          return (
            <label key={field.name} className="block text-sm font-medium">
              {field.label}
              {field.long ? <textarea rows={8} {...props} /> : <input {...props} />}
            </label>
          );
        })}
        {state.can_edit && (
          <Button type="submit" disabled={busy || !changed}>
            Save wording
          </Button>
        )}
      </form>
      <div className="mt-3 flex flex-wrap items-end gap-2">
        {state.can_submit && !changed && (
          <Button variant="secondary" disabled={busy} onClick={() => run(() => apiPost(`${base}/submit/`))}>
            Send for review
          </Button>
        )}
        {state.can_review && state.status === "in_review" && (
          <Button disabled={busy} onClick={() => run(() => apiPost(`${base}/approve/`))}>
            Approve
          </Button>
        )}
        {state.can_review && (
          <>
            <label className="block text-sm">
              Reason for returning
              <input
                value={comment}
                onChange={(event) => setComment(event.target.value)}
                className="border-border mt-1 block rounded-md border px-3 py-2"
              />
            </label>
            <Button
              variant="secondary"
              disabled={busy || !comment.trim()}
              onClick={() => run(() => apiPost(`${base}/return/`, { comment }))}
            >
              Return for changes
            </Button>
          </>
        )}
      </div>
      {state.status === "in_review" && !state.can_review && (
        <p className="text-secondary mt-2 text-sm">Waiting for someone else to approve this wording.</p>
      )}
      {error && (
        <p role="alert" className="text-danger mt-2 text-sm">
          {error}
        </p>
      )}
    </section>
  );
}
