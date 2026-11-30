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

/* Anonymous website data is kept briefly, so most visits need no trip to the API.
   Never use this for anything read with a visitor's or officer's cookie. */
const FRESH_MS = 30_000; // an approval or removal shows on the website within this time
const BACKUP_MS = 5 * 60_000; // an older copy is used only while the API is failing
const MAX_ENTRIES = 300;

type Entry = { at: number; value: Promise<unknown> };
const store = ((globalThis as { publicReads?: Map<string, Entry> }).publicReads ??= new Map());

export function apiGetPublic<T>(path: string): Promise<T> {
  const old = store.get(path);
  if (old && Date.now() - old.at < FRESH_MS) return old.value as Promise<T>;

  // Visitors arriving together share one request.
  const value: Promise<T> = apiGet<T>(path).catch((error) => {
    const gone = error instanceof ApiStatusError && error.status === 404;
    if (!gone && old && Date.now() - old.at < BACKUP_MS) {
      store.set(path, old);
      return old.value as Promise<T>;
    }
    store.delete(path);
    throw error;
  });
  store.delete(path);
  store.set(path, { at: Date.now(), value });
  if (store.size > MAX_ENTRIES) store.delete(store.keys().next().value as string);
  return value;
}
