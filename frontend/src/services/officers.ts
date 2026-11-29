/* Browser-side actions. Django decides whether each one is allowed. */
import { apiPatch, apiPost } from "@/lib/api/client";
import type { NewOfficer, Officer, RoleGrant } from "@/types/api";

export type OfficerFields = { first_name: string; last_name: string; email: string; phone: string };

export const createOfficer = (fields: OfficerFields) => apiPost<NewOfficer>("accounts/users/", fields);

export const updateOfficer = (id: string, fields: OfficerFields) =>
  apiPatch<Officer>(`accounts/users/${id}/`, fields);

export const resetPassword = (id: string) => apiPost<NewOfficer>(`accounts/users/${id}/reset-password/`);

export const setActive = (id: string, active: boolean) =>
  apiPost<Officer>(`accounts/users/${id}/${active ? "activate" : "deactivate"}/`);

export const giveRole = (body: {
  user: string;
  role: string;
  electoral_area?: string;
  branch?: string;
}) => apiPost<RoleGrant>("access/grants/", body);

export const actOnGrant = (id: string, verb: "approve" | "reject" | "revoke") =>
  apiPost<RoleGrant>(`access/grants/${id}/${verb}/`);
