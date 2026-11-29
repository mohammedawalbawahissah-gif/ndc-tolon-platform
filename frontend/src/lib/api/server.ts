/* Server-side calls to Django. Components use src/services, never fetch directly. */
const backendUrl = process.env.BACKEND_URL ?? "http://127.0.0.1:8000";

export class ApiStatusError extends Error {
  constructor(readonly status: number) {
    super(`API request failed with status ${status}`);
  }
}

export async function apiGet<T>(path: string, cookie?: string): Promise<T> {
  const response = await fetch(`${backendUrl}/api/v1/${path}`, {
    cache: "no-store",
    headers: cookie ? { cookie } : undefined,
    signal: AbortSignal.timeout(5000),
  });
  if (!response.ok) throw new ApiStatusError(response.status);
  return (await response.json()) as T;
}
