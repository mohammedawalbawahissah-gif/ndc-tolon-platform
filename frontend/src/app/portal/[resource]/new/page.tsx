import { notFound } from "next/navigation";

import { NoAccess } from "@/components/portal/no-access";
import { PortalShell } from "@/components/portal/portal-shell";
import { ResourceForm } from "@/components/resource/resource-form";
import { Card } from "@/components/ui/card";
import { holds, modelPerm } from "@/config/menu";
import { resources } from "@/config/resources";
import { requireReadyOfficer } from "@/services/portal-data";
import { formOptions } from "@/services/portal-form";
import { safeId } from "@/services/portal-read";

export const dynamic = "force-dynamic";

export default async function NewRecord({ params, searchParams }: PageProps<"/portal/[resource]/new">) {
  const { resource: slug } = await params;
  if (!Object.hasOwn(resources, slug) || resources[slug].noCreate) notFound();
  const resource = resources[slug];
  const me = await requireReadyOfficer();
  const title = `Add ${resource.singular}`;
  if (!holds(me, modelPerm(resource.model, "add"))) {
    return (
      <PortalShell me={me} title={title}>
        <NoAccess />
      </PortalShell>
    );
  }

  const options = await formOptions(resource);
  // A record added from its parent arrives with the parent already chosen.
  const query = await searchParams;
  const initial: Record<string, string> = {};
  for (const field of resource.fields) {
    const given = query[field.name];
    if (field.fixed && field.kind === "select" && !field.options && typeof given === "string") {
      initial[field.name] = safeId(given);
      options[field.name] = [{ value: given, label: "This record" }];
    }
  }

  return (
    <PortalShell me={me} title={title}>
      <Card>
        <ResourceForm api={resource.api} slug={slug} fields={resource.fields} initial={initial}
          options={options} />
      </Card>
      {resource.translations && (
        <p className="text-secondary mt-3 text-sm">You can write the public wording after creating it.</p>
      )}
    </PortalShell>
  );
}
