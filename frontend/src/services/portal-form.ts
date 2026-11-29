import type { Field, Option, Resource } from "@/config/resources";
import { lookup } from "@/services/portal-read";

/** Loads the choices every lookup field needs. */
export async function formOptions(resource: Resource): Promise<Record<string, Option[]>> {
  const wanted = resource.fields.filter((field: Field) => field.lookup);
  const lists = await Promise.all(wanted.map((field) => lookup(field.lookup as string)));
  return Object.fromEntries(wanted.map((field, index) => [field.name, lists[index]]));
}
