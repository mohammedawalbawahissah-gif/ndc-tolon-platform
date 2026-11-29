"use client";

import { useRouter } from "next/navigation";
import { useState } from "react";

import { Button } from "@/components/ui/button";
import { apiPost, failureText } from "@/lib/api/client";
import { when } from "@/lib/format";
import type { Row } from "@/services/portal-read";

export function NotificationList({ rows }: { rows: Row[] }) {
  const router = useRouter();
  const [error, setError] = useState("");

  async function open(row: Row) {
    try {
      await apiPost(`notifications/${row.id}/read/`);
      const link = String(row.link);
      // Only addresses inside the portal are followed.
      if (link.startsWith("/portal/")) router.push(link);
      router.refresh();
    } catch (caught) {
      setError(failureText(caught));
    }
  }

  return (
    <div className="mt-4 max-w-2xl">
      {rows.some((r) => !r.read_at) && (
        <Button variant="secondary" onClick={async () => {
          try {
            await apiPost("notifications/read-all/");
            router.refresh();
          } catch (caught) {
            setError(failureText(caught));
          }
        }}>
          Mark all as read
        </Button>
      )}
      {error && <p role="alert" className="text-danger mt-2 text-sm">{error}</p>}
      <ul className="border-border bg-background divide-border mt-3 divide-y rounded-lg border">
        {rows.map((row) => (
          <li key={row.id}>
            <button onClick={() => open(row)} className="hover:bg-surface block w-full px-4 py-3 text-left">
              <span className={row.read_at ? "" : "font-semibold"}>{String(row.title)}</span>
              <span className="text-secondary block text-sm">{when(String(row.created_at))}</span>
            </button>
          </li>
        ))}
        {rows.length === 0 && <li className="text-secondary px-4 py-3">No notifications.</li>}
      </ul>
    </div>
  );
}
