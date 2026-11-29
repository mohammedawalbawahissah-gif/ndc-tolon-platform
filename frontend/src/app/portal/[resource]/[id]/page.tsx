import Link from "next/link";
import { notFound } from "next/navigation";

import { NoAccess } from "@/components/portal/no-access";
import { PortalShell } from "@/components/portal/portal-shell";
import { ActionBar, DeleteButton } from "@/components/resource/action-bar";
import { RecordExtras } from "@/components/resource/record-extras";
import { ResourceForm } from "@/components/resource/resource-form";
import { TranslationEditor } from "@/components/resource/translation-editor";
import { show } from "@/components/resource/value";
import { Card } from "@/components/ui/card";
import { holds, modelPerm } from "@/config/menu";
import { resources, type Resource } from "@/config/resources";
import { requireReadyOfficer } from "@/services/portal-data";
import { formOptions } from "@/services/portal-form";
import { listRows, portalRead, safeId, type Row, type TranslationState } from "@/services/portal-read";
import type { Me } from "@/types/api";

export const dynamic = "force-dynamic";

export default async function RecordPage({ params }: PageProps<"/portal/[resource]/[id]">) {
  const { resource: slug, id: rawId } = await params;
  if (!Object.hasOwn(resources, slug)) notFound();
  const resource = resources[slug];
  const id = safeId(rawId);
  const me = await requireReadyOfficer();
  const record = await portalRead<Row>(`${resource.api}/${id}/`);
  if (!record) {
    return (
      <PortalShell me={me} title={resource.title}>
        <NoAccess />
      </PortalShell>
    );
  }

  const canEdit =
    !resource.noEdit && record.editable !== false && holds(me, modelPerm(resource.model, "change"));
  const [options, translations] = await Promise.all([
    canEdit ? formOptions(resource) : Promise.resolve({}),
    resource.translations
      ? portalRead<TranslationState[]>(`${resource.api}/${id}/translations/`)
      : Promise.resolve(null),
  ]);
  const back = resource.hidden ? "/portal" : `/portal/${slug}`;
  const path = `${resource.api}/${id}`;
  const download = resource.download && (record[resource.download.field] as string | null);

  return (
    <PortalShell me={me} title={String(record[resource.titleKey] ?? resource.singular)}>
      {!resource.hidden && (
        <p className="mt-1 text-sm print:hidden">
          <Link href={back} className="text-brand-dark underline">
            Back to {resource.title.toLowerCase()}
          </Link>
        </p>
      )}
      {resource.columns.length > 0 && <Summary resource={resource} record={record} />}
      <ActionBar path={path} actions={record.actions ?? []} />
      {download && (
        <p className="mt-3 text-sm">
          <a href={download} className="text-brand-dark underline">
            {resource.download?.label}
          </a>
        </p>
      )}
      {canEdit && resource.fields.length > 0 ? (
        <Card title="Details">
          {/* The key remounts the form when the server sends newer values. */}
          <ResourceForm key={JSON.stringify(record)} api={resource.api} slug={slug} id={id}
            fields={resource.fields} initial={record} options={options} />
        </Card>
      ) : (
        <ReadOnly resource={resource} record={record} />
      )}
      {translations?.map((state) => (
        <TranslationEditor key={`${state.language}-${JSON.stringify(state)}`} path={path}
          fields={resource.translations ?? []} state={state} />
      ))}
      <RecordExtras slug={slug} id={id} record={record} me={me} />
      {resource.children?.map((child) => (
        <Children key={child.resource} child={child} parent={id} me={me} />
      ))}
      {resource.deletable && holds(me, modelPerm(resource.model, "delete")) && (
        <DeleteButton path={path} back={back} />
      )}
    </PortalShell>
  );
}

function Summary({ resource, record }: { resource: Resource; record: Row }) {
  return (
    <dl className="mt-3 flex flex-wrap gap-x-6 gap-y-1 text-sm">
      {resource.columns.map((column) => (
        <div key={column.key} className="flex gap-1">
          <dt className="text-secondary">{column.label}:</dt>
          <dd className="font-medium">{show(record[column.key], column.format)}</dd>
        </div>
      ))}
    </dl>
  );
}

/** For officers who may read but not change a record. */
function ReadOnly({ resource, record }: { resource: Resource; record: Row }) {
  const keys = resource.fields.length
    ? resource.fields.filter((f) => f.kind !== "file" && f.kind !== "lookup" && !f.createOnly)
    : [];
  const extra = ["message", "phone", "email", "description", "metadata", "body"].filter(
    (key) => key in record && !keys.some((f) => f.name === key),
  );
  if (keys.length === 0 && extra.length === 0) return null;
  return (
    <Card title="Details">
      <dl className="space-y-2 text-sm">
        {[...keys.map((f) => [f.name, f.label]), ...extra.map((k) => [k, k[0].toUpperCase() + k.slice(1)])].map(
          ([key, label]) => (
            <div key={key}>
              <dt className="text-secondary">{label}</dt>
              <dd className="break-words whitespace-pre-line">
                {typeof record[key] === "object" && record[key] !== null
                  ? JSON.stringify(record[key])
                  : show(record[key])}
              </dd>
            </div>
          ),
        )}
      </dl>
    </Card>
  );
}

async function Children({
  child,
  parent,
  me,
}: {
  child: NonNullable<Resource["children"]>[number];
  parent: string;
  me: Me;
}) {
  const resource = resources[child.resource];
  if (!holds(me, modelPerm(resource.model, "view"))) return null;
  const data = await listRows(resource.api, { [child.by]: parent, page_size: "100" });
  if (!data) return null;
  return (
    <Card title={child.title}>
      <ul className="divide-border divide-y text-sm">
        {data.results.map((row) => (
          <li key={row.id}>
            <Link href={`/portal/${child.resource}/${row.id}`} className="hover:bg-surface block py-2">
              <span className="font-medium">{show(row[resource.titleKey])}</span>
              <span className="text-secondary ml-2">
                {resource.columns.map((c) => show(row[c.key], c.format)).join(" · ")}
              </span>
            </Link>
          </li>
        ))}
        {data.results.length === 0 && <li className="text-secondary py-2">None yet.</li>}
      </ul>
      {!resource.noCreate && holds(me, modelPerm(resource.model, "add")) && (
        <p className="mt-3 text-sm">
          <Link href={`/portal/${child.resource}/new?${child.by}=${parent}`} className="text-brand-dark underline">
            Add {resource.singular}
          </Link>
        </p>
      )}
    </Card>
  );
}
