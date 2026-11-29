/* Server-side reads for the generic portal screens. */
import { cookies } from "next/headers";
import { notFound } from "next/navigation";

import type { Option } from "@/config/resources";
import { ApiStatusError, apiGet } from "@/lib/api/server";
import type { Page } from "@/types/api";

export type Row = Record<string, unknown> & {
  id: string | number;
  actions?: { name: string; label: string; comment: string }[];
  editable?: boolean;
};

export type TranslationState = {
  language: "en" | "dag";
  language_name: string;
  status: string | null;
  status_name: string;
  review_comment: string;
  values: Record<string, string>;
  can_edit: boolean;
  can_submit: boolean;
  can_review: boolean;
};

/** Returns null when the officer is not allowed to read this. */
export async function portalRead<T>(path: string): Promise<T | null> {
  try {
    return await apiGet<T>(path, (await cookies()).toString());
  } catch (error) {
    if (error instanceof ApiStatusError) {
      if (error.status === 404) notFound();
      if (error.status === 403) return null;
    }
    throw error;
  }
}

export const listRows = (api: string, query: Record<string, string>) =>
  portalRead<Page<Row>>(`${api}/?${new URLSearchParams(query)}`);

export async function lookup(kind: string): Promise<Option[]> {
  return (await portalRead<Option[]>(`lookups/${kind}/`)) ?? [];
}

/** Record ids go into API paths: accept a UUID or a whole number only. */
export function safeId(id: string) {
  if (!/^([0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}|\d+)$/i.test(id)) notFound();
  return id;
}
