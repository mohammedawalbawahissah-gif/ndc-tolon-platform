import { apiGet } from "@/lib/api/server";
import type { Health } from "@/types/api";

export async function getHealth(): Promise<Health> {
  try {
    return await apiGet<Health>("public/health/");
  } catch {
    return { status: "unavailable" };
  }
}
