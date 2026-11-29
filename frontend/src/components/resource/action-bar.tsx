"use client";

import { useRouter } from "next/navigation";
import { useState } from "react";

import { Button } from "@/components/ui/button";
import { apiDelete, apiPost, failureText } from "@/lib/api/client";
import type { Row } from "@/services/portal-read";

/** Buttons for the steps the server says this officer may take. */
export function ActionBar({ path, actions }: { path: string; actions: NonNullable<Row["actions"]> }) {
  const router = useRouter();
  const [chosen, setChosen] = useState("");
  const [comment, setComment] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const step = actions.find((a) => a.name === chosen);
  if (actions.length === 0) return null;

  async function run() {
    setBusy(true);
    setError("");
    try {
      await apiPost(`${path}/actions/${chosen}/`, { comment });
      setChosen("");
      setComment("");
      router.refresh();
    } catch (caught) {
      setError(failureText(caught));
    }
    setBusy(false);
  }

  return (
    <div className="mt-4">
      <div className="flex flex-wrap gap-2">
        {actions.map((action) => (
          <Button key={action.name} variant="secondary" onClick={() => setChosen(action.name)}>
            {action.label}
          </Button>
        ))}
      </div>
      {step && (
        <div className="border-border bg-background mt-3 max-w-xl rounded-md border p-3">
          {step.comment !== "none" && (
            <label className="block text-sm font-medium">
              {step.comment === "required" ? "What needs to change?" : "Comment (optional)"}
              <textarea
                value={comment}
                onChange={(event) => setComment(event.target.value)}
                rows={3}
                className="border-border mt-1 w-full rounded-md border px-3 py-2"
              />
            </label>
          )}
          <p className="my-2 text-sm">Confirm: {step.label.toLowerCase()}?</p>
          <div className="flex gap-2">
            <Button onClick={run} disabled={busy}>
              Yes
            </Button>
            <Button variant="secondary" onClick={() => setChosen("")} disabled={busy}>
              Cancel
            </Button>
          </div>
        </div>
      )}
      {error && (
        <p role="alert" className="text-danger mt-2 text-sm">
          {error}
        </p>
      )}
    </div>
  );
}

export function DeleteButton({ path, back }: { path: string; back: string }) {
  const router = useRouter();
  const [asking, setAsking] = useState(false);
  const [error, setError] = useState("");

  async function run() {
    try {
      await apiDelete(`${path}/`);
      router.push(back);
      router.refresh();
    } catch (caught) {
      setError(failureText(caught));
    }
  }

  return (
    <div className="mt-6">
      {asking ? (
        <span className="flex flex-wrap items-center gap-2 text-sm">
          Remove this permanently?
          <Button onClick={run}>Yes, remove</Button>
          <Button variant="secondary" onClick={() => setAsking(false)}>
            Cancel
          </Button>
        </span>
      ) : (
        <Button variant="secondary" onClick={() => setAsking(true)}>
          Remove
        </Button>
      )}
      {error && (
        <p role="alert" className="text-danger mt-1 text-sm">
          {error}
        </p>
      )}
    </div>
  );
}
