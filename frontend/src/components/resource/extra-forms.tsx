"use client";

import { useRouter } from "next/navigation";
import { useState } from "react";

import { Button } from "@/components/ui/button";
import { apiPost, failureText } from "@/lib/api/client";

function useSend(path: string) {
  const router = useRouter();
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function submit(event: React.FormEvent<HTMLFormElement>, upload: boolean) {
    event.preventDefault();
    const form = event.currentTarget;
    const data = new FormData(form);
    setBusy(true);
    setError("");
    try {
      await apiPost(path, upload ? data : Object.fromEntries(data));
      form.reset();
      router.refresh();
    } catch (caught) {
      setError(failureText(caught));
    }
    setBusy(false);
  }
  return { error, busy, submit };
}

const Problem = ({ text }: { text: string }) =>
  text ? (
    <p role="alert" className="text-danger text-sm">
      {text}
    </p>
  ) : null;

export function NoteForm({ id }: { id: string }) {
  const { error, busy, submit } = useSend(`work/tasks/${id}/notes/`);
  return (
    <form method="post" onSubmit={(e) => submit(e, false)} className="mt-3 space-y-2">
      <label className="block text-sm font-medium">
        Add a note
        <textarea name="note" required maxLength={1000} rows={3}
          className="border-border mt-1 w-full rounded-md border px-3 py-2" />
      </label>
      <Problem text={error} />
      <Button type="submit" variant="secondary" disabled={busy}>
        Add note
      </Button>
    </form>
  );
}

export function VersionUpload({ id }: { id: string }) {
  const { error, busy, submit } = useSend(`work/documents/${id}/versions/`);
  return (
    <form method="post" onSubmit={(e) => submit(e, true)} className="mt-3 space-y-2">
      <label className="block text-sm font-medium">
        Upload a newer version
        <input type="file" name="file" required className="mt-1 block text-sm" />
      </label>
      <Problem text={error} />
      <Button type="submit" variant="secondary" disabled={busy}>
        {busy ? "Uploading…" : "Upload"}
      </Button>
    </form>
  );
}
