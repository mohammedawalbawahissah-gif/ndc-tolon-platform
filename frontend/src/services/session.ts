/* Server only: who is signed in? Django decides; the frontend just redirects. */
import { cookies } from "next/headers";
import { redirect } from "next/navigation";

import { ApiStatusError, apiGet } from "@/lib/api/server";
import type { Me } from "@/types/api";

export async function getMe(): Promise<Me | null> {
  const cookie = (await cookies()).toString();
  try {
    return await apiGet<Me>("auth/me/", cookie);
  } catch (error) {
    if (error instanceof ApiStatusError && (error.status === 401 || error.status === 403)) return null;
    throw error; // shown by portal/error.tsx
  }
}

export async function requireOfficer(): Promise<Me> {
  const me = await getMe();
  if (!me) redirect("/portal/login");
  return me;
}
