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

type Method = "POST" | "PUT" | "PATCH" | "DELETE";

export const apiPost = <T>(path: string, body?: unknown) => send<T>("POST", path, body);
export const apiPut = <T>(path: string, body: unknown) => send<T>("PUT", path, body);
export const apiPatch = <T>(path: string, body: unknown) => send<T>("PATCH", path, body);
export const apiDelete = (path: string) => send<void>("DELETE", path);

async function send<T>(method: Method, path: string, body?: unknown): Promise<T> {
  const response = await request(method, path, body);
  if (response.status === 204) return undefined as T;
  return (await response.json()) as T;
}

/** Sends a request and turns a refusal into ApiRequestError. */
export async function request(method: Method, path: string, body?: unknown): Promise<Response> {
  if (!csrfToken()) await fetch("/api/v1/auth/csrf/", { credentials: "same-origin" });
  const upload = body instanceof FormData;
  const headers: Record<string, string> = { "X-CSRFToken": csrfToken() };
  // The browser sets the multipart boundary itself.
  if (!upload) headers["Content-Type"] = "application/json";
  const response = await fetch(`/api/v1/${path}`, {
    method,
    credentials: "same-origin",
    headers,
    body: upload ? body : JSON.stringify(body ?? {}),
  });
  if (!response.ok) {
    const data = await response.json().catch(() => null);
    throw new ApiRequestError(
      data?.code ? data : { code: "error", message: "Something went wrong. Try again.", fields: {} },
    );
  }
  return response;
}

export const failureText = (caught: unknown) => {
  if (!(caught instanceof ApiRequestError)) return "The server could not be reached.";
  const { fields, message } = caught.detail;
  const first = Object.values(fields)[0];
  const detail = Array.isArray(first) ? first.join(" ") : first;
  return detail ?? message;
};
