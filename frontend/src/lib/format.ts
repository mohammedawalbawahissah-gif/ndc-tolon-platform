import type { ApiError, Officer } from "@/types/api";

export const officerName = (officer: Officer) =>
  [officer.first_name, officer.last_name].filter(Boolean).join(" ") || officer.email || officer.phone || "";

/** Public phone numbers read +233 followed by the number without its leading 0, for example 024... becomes +23324... */
export const intlPhone = (value: string) => {
  const raw = value.replace(/[\s\-().]/g, "");
  if (/^0\d{9}$/.test(raw)) return `+233${raw.slice(1)}`;
  if (/^233\d{9}$/.test(raw)) return `+${raw}`;
  return value.trim();
};

export const when = (iso: string) =>
  new Intl.DateTimeFormat("en-GB", {
    dateStyle: "medium",
    timeStyle: "short",
    timeZone: "Africa/Accra",
  }).format(new Date(iso));

export const firstMessage = (value: ApiError["fields"][string] | undefined) =>
  Array.isArray(value) ? value.join(" ") : value;

export const day = (iso: string) =>
  new Intl.DateTimeFormat("en-GB", { dateStyle: "long", timeZone: "Africa/Accra" }).format(new Date(iso));
