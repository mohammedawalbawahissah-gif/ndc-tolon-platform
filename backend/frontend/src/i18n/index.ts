import type { Locale } from "./config";
import { dag } from "./dag";
import { en, type Dictionary } from "./en";

export function getDictionary(locale: Locale): { text: Dictionary; isFallback: boolean } {
  if (locale === "en") return { text: en, isFallback: false };
  const isFallback = Object.keys(en).some((key) => !(key in dag));
  return { text: { ...en, ...dag }, isFallback };
}

/** For lang="en" on a label that has no Dagbani wording yet, so screen readers pronounce it right. */
export { dagHasDrafts } from "./dag";

export function englishOnly(locale: Locale, key: keyof Dictionary): "en" | undefined {
  return locale === "dag" && !(key in dag) ? "en" : undefined;
}
