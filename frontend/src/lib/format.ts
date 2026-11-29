import type { ApiError, Officer } from "@/types/api";

export const officerName = (officer: Officer) =>
  [officer.first_name, officer.last_name].filter(Boolean).join(" ") || officer.email || officer.phone || "";

export const when = (iso: string) =>
  new Intl.DateTimeFormat("en-GB", { dateStyle: "medium", timeStyle: "short", timeZone: "Africa/Accra" }).format(
    new Date(iso),
  );

export const firstMessage = (value: ApiError["fields"][string] | undefined) =>
  Array.isArray(value) ? value.join(" ") : value;
