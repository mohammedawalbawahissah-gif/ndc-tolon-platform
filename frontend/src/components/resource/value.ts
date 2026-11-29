import type { Column } from "@/config/resources";
import { day, when } from "@/lib/format";

export function show(value: unknown, format?: Column["format"]): string {
  if (format === "bool") return value ? "Yes" : "No";
  if (value === null || value === undefined || value === "") return "—";
  if (format === "datetime") return when(String(value));
  if (format === "date") return day(String(value));
  return String(value);
}
