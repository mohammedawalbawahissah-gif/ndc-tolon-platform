import type { Locale } from "./config";
import { dag } from "./dag";
import { en, type Dictionary } from "./en";

export function getDictionary(locale: Locale): { text: Dictionary; isFallback: boolean } {
  if (locale === "en") return { text: en, isFallback: false };
  const isFallback = Object.keys(en).some((key) => !(key in dag));
  return { text: { ...en, ...dag }, isFallback };
}
