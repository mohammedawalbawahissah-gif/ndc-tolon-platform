/* Browser-side calls, same origin. Django checks the CSRF token on every write. */
import type { ApiError } from "@/types/api";

export class ApiRequestError extends Error {
  constructor(readonly detail: ApiError) {
    super(detail.message);
  }
}

function csrfToken(): string {
  return document.cookie.match(/(?:^|; )csrftoken=([^;]+)/)?.[1] ?? "";
}

export const apiPost = <T>(path: string, body?: unknown) => send<T>("POST", path, body);
export const apiPatch = <T>(path: string, body: unknown) => send<T>("PATCH", path, body);

async function send<T>(method: "POST" | "PATCH", path: string, body?: unknown): Promise<T> {
  if (!csrfToken()) await fetch("/api/v1/auth/csrf/", { credentials: "same-origin" });
  const response = await fetch(`/api/v1/${path}`, {
    method,
    credentials: "same-origin",
    headers: { "Content-Type": "application/json", "X-CSRFToken": csrfToken() },
    body: JSON.stringify(body ?? {}),
  });
  if (response.status === 204) return undefined as T;
  const data = await response.json().catch(() => null);
  if (!response.ok) {
    throw new ApiRequestError(
      data?.code ? data : { code: "error", message: "Something went wrong. Try again.", fields: {} },
    );
  }
  return data as T;
}
