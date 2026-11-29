/* Shapes come from the OpenAPI schema. Regenerate with `npm run api:types`. */
import type { components } from "./schema";

export type Me = components["schemas"]["Me"];
export type Officer = components["schemas"]["Officer"];
export type Role = components["schemas"]["Role"];
export type RoleGrant = components["schemas"]["RoleGrant"];
export type NewOfficer = components["schemas"]["TemporaryPassword"];
export type Unit = { id: string; name: string };
export type Page<T> = { count: number; next?: string | null; previous?: string | null; results: T[] };
export type Health = components["schemas"]["Health"];

export type ApiError = { code: string; message: string; fields: Record<string, string[] | string> };
