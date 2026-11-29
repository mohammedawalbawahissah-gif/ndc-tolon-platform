/* Server-side reads for portal pages, made with the officer's own session. */
import { cookies } from "next/headers";
import { notFound, redirect } from "next/navigation";

import { ApiStatusError, apiGet } from "@/lib/api/server";
import { requireOfficer } from "@/services/session";
import type { Me, Officer, Page, Role, RoleGrant, Unit } from "@/types/api";

/** The signed-in officer, past the temporary-password step. */
export async function requireReadyOfficer(): Promise<Me> {
  const me = await requireOfficer();
  if (me.must_change_password) redirect("/portal/change-password");
  if (me.must_set_up_two_factor) redirect("/portal/security");
  return me;
}

export const can = (me: Me, permission: string) => me.permissions.includes(permission);

async function read<T>(path: string): Promise<T> {
  try {
    return await apiGet<T>(path, (await cookies()).toString());
  } catch (error) {
    if (error instanceof ApiStatusError && error.status === 404) notFound();
    throw error;
  }
}

/** Follows pagination, for short reference lists and one officer's grants. */
async function readAll<T>(path: string): Promise<T[]> {
  const join = path.includes("?") ? "&" : "?";
  const rows: T[] = [];
  for (let page = 1; ; page += 1) {
    const data = await read<Page<T>>(`${path}${join}page_size=100&page=${page}`);
    rows.push(...data.results);
    if (!data.next) return rows;
  }
}

const UUID = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;

export function getOfficer(id: string) {
  // The id goes into an API path, so accept nothing but a UUID.
  if (!UUID.test(id)) notFound();
  return read<Officer>(`accounts/users/${id}/`);
}

export function listOfficers(page: number, search: string) {
  const query = new URLSearchParams({ page: String(page), search });
  return read<Page<Officer>>(`accounts/users/?${query}`);
}

export const listGrantsFor = (officer: Officer) => readAll<RoleGrant>(`access/grants/?user=${officer.id}`);
export const listPendingGrants = () => readAll<RoleGrant>("access/grants/?status=pending");
export const listRoles = () => readAll<Role>("access/roles/");
export const listAreas = () => readAll<Unit & { is_active?: boolean }>("organization/areas/");
export const listBranches = () =>
  readAll<Unit & { is_active?: boolean; electoral_area_name: string }>("organization/branches/");
