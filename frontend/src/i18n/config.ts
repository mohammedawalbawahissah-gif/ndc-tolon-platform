export const locales = ["en", "dag"] as const;
export type Locale = (typeof locales)[number];

export const localeNames: Record<Locale, string> = { en: "English", dag: "Dagbani" };

export function isLocale(value: string): value is Locale {
  return (locales as readonly string[]).includes(value);
}
