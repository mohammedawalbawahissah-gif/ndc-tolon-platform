/* Server-side reads of the public API. Only approved content is ever returned. */
import { notFound } from "next/navigation";

import { getDictionary } from "@/i18n";
import { isLocale, type Locale } from "@/i18n/config";
import { ApiStatusError, apiGetPublic } from "@/lib/api/server";
import type { components } from "@/types/schema";

type S = components["schemas"];
export type Card = S["Card"];
export type Article = S["Article"];
export type SiteInfo = S["Site"];
export type PageContent = S["Page"];
export type Leader = S["PublicLeader"];
export type LeaderProfile = S["PublicProfile"];
export type EventCard = S["EventCard"];
export type EventDetail = S["PublicEvent"];
export type Area = S["Area"];
export type AreaDetail = S["AreaDetail"];
export type BranchDetail = S["BranchDetail"];
export type Gallery = S["Gallery"];
export type Category = S["PublicCategory"];
export type Paged<T> = { count: number; page: number; pages: number; results: T[] };

export async function localeFrom(params: Promise<{ locale: string }>) {
  const { locale } = await params;
  if (!isLocale(locale)) notFound();
  return { locale, text: getDictionary(locale).text };
}

export async function publicGet<T>(path: string, locale: Locale, query: Record<string, string> = {}) {
  const search = new URLSearchParams({ ...query, lang: locale });
  try {
    return await apiGetPublic<T>(`public/${path}?${search}`);
  } catch (error) {
    if (error instanceof ApiStatusError && error.status === 404) notFound();
    throw error;
  }
}

/** For optional content: a missing page is not an error. */
export async function publicFind<T>(path: string, locale: Locale): Promise<T | null> {
  try {
    return await apiGetPublic<T>(`public/${path}?lang=${locale}`);
  } catch (error) {
    if (error instanceof ApiStatusError && error.status === 404) return null;
    throw error;
  }
}

/** Slugs go into API paths, so accept nothing else. */
export function safeSlug(slug: string) {
  if (!/^[a-zA-Z0-9_-]+$/.test(slug)) notFound();
  return slug;
}
