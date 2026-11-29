"use client";

import { usePathname } from "next/navigation";

import { getDictionary } from "@/i18n";
import { isLocale } from "@/i18n/config";

/** For client pages that are not given the language, such as the error page. */
export function useDictionary() {
  const first = usePathname().split("/")[1];
  return getDictionary(isLocale(first) ? first : "en").text;
}
