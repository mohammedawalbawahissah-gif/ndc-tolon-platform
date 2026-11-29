"use client";

import { useState } from "react";

import { Button } from "@/components/ui/button";
import { ApiRequestError } from "@/lib/api/client";

/** Asks for a second click, then runs the action and shows any refusal. */
export function ConfirmButton({
  label,
  question,
  action,
}: {
  label: string;
  question: string;
  action: () => Promise<void>;
}) {
  const [asking, setAsking] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  async function run() {
    setBusy(true);
    setError("");
    try {
      await action();
      setAsking(false);
    } catch (caught) {
      setError(caught instanceof ApiRequestError ? caught.detail.message : "The server could not be reached.");
    }
    setBusy(false);
  }

  return (
    <div>
      {asking ? (
        <div className="flex flex-wrap items-center gap-2">
          <span className="text-sm">{question}</span>
          <Button onClick={run} disabled={busy}>
            Yes, {label.toLowerCase()}
          </Button>
          <Button variant="secondary" onClick={() => setAsking(false)} disabled={busy}>
            Cancel
          </Button>
        </div>
      ) : (
        <Button variant="secondary" onClick={() => setAsking(true)}>
          {label}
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
