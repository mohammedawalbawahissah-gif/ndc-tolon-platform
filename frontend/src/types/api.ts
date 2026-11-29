/* Shapes come from the OpenAPI schema. Regenerate with `npm run api:types`. */
import type { components } from "./schema";

export type Me = components["schemas"]["Me"];
export type Health = components["schemas"]["Health"];

export type ApiError = { code: string; message: string; fields: Record<string, string[] | string> };
