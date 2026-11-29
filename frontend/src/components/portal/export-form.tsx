"use client";

import { useState } from "react";

import { Button } from "@/components/ui/button";
import type { Option } from "@/config/resources";
import { failureText, request } from "@/lib/api/client";

export function ExportForm({ branches }: { branches: Option[] }) {
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function submit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    setBusy(true);
    setError("");
    try {
      const response = await request("POST", "membership/export/", {
        reason: form.get("reason"),
        branch: form.get("branch") || null,
      });
      const link = document.createElement("a");
      link.href = URL.createObjectURL(await response.blob());
      link.download = "members.csv";
      link.click();
      URL.revokeObjectURL(link.href);
    } catch (caught) {
      setError(failureText(caught));
    }
    setBusy(false);
  }

  return (
    <form method="post" onSubmit={submit} className="space-y-4">
      <label className="block text-sm font-medium">
        Branch
        <select name="branch" className="border-border bg-background mt-1 w-full rounded-md border px-3 py-2">
          <option value="">All Branches</option>
          {branches.map((b) => (
            <option key={b.value} value={b.value}>
              {b.label}
            </option>
          ))}
        </select>
      </label>
      <label className="block text-sm font-medium">
        Why is this export needed?
        <textarea name="reason" required minLength={10} maxLength={500} rows={3}
          className="border-border bg-background mt-1 w-full rounded-md border px-3 py-2" />
      </label>
      {error && (
        <p role="alert" className="text-danger text-sm">
          {error}
        </p>
      )}
      <Button type="submit" disabled={busy}>
        {busy ? "Preparing…" : "Download the file"}
      </Button>
    </form>
  );
}
