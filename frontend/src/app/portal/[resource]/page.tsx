import Link from "next/link";
import { notFound } from "next/navigation";

import { NoAccess } from "@/components/portal/no-access";
import { PortalShell } from "@/components/portal/portal-shell";
import { show } from "@/components/resource/value";
import { holds, modelPerm } from "@/config/menu";
import { resources } from "@/config/resources";
import { requireReadyOfficer } from "@/services/portal-data";
import { listRows } from "@/services/portal-read";

export const dynamic = "force-dynamic";

export default async function ResourceList({ params, searchParams }: PageProps<"/portal/[resource]">) {
  const { resource: slug } = await params;
  if (!Object.hasOwn(resources, slug) || resources[slug].hidden) notFound();
  const resource = resources[slug];
  const me = await requireReadyOfficer();

  const query = await searchParams;
  const one = (name: string) => (typeof query[name] === "string" ? (query[name] as string) : "");
  const page = Math.max(1, Math.floor(Number(one("page"))) || 1);
  const filters: Record<string, string> = {};
  for (const name of ["search", ...(resource.filters ?? []).map((f) => f.name)]) {
    if (one(name)) filters[name] = one(name);
  }
  const data = await listRows(resource.api, { ...filters, page: String(page) });
  const pageLink = (n: number) => `/portal/${slug}?${new URLSearchParams({ ...filters, page: String(n) })}`;

  return (
    <PortalShell me={me} title={resource.title}>
      {!data ? (
        <NoAccess />
      ) : (
        <>
          {resource.description && <p className="text-secondary mt-1 max-w-2xl text-sm">{resource.description}</p>}
          <div className="mt-4 flex flex-wrap items-end justify-between gap-3">
            {resource.search || resource.filters ? (
              // A plain GET form: filtering works without client-side script.
              <form role="search" className="flex flex-wrap items-end gap-2 text-sm">
                {resource.search && (
                  <input type="search" name="search" defaultValue={filters.search} placeholder="Search"
                    aria-label="Search" className="border-border bg-background rounded-md border px-3 py-2" />
                )}
                {resource.filters?.map((filter) => (
                  <select key={filter.name} name={filter.name} defaultValue={filters[filter.name] ?? ""}
                    aria-label={filter.label} className="border-border bg-background rounded-md border px-3 py-2">
                    <option value="">{filter.label}: all</option>
                    {filter.options.map((o) => (
                      <option key={o.value} value={o.value}>
                        {o.label}
                      </option>
                    ))}
                  </select>
                ))}
                <button className="border-border bg-background rounded-md border px-3 py-2 font-semibold">
                  Show
                </button>
              </form>
            ) : (
              <span />
            )}
            {!resource.noCreate && holds(me, modelPerm(resource.model, "add")) && (
              <Link href={`/portal/${slug}/new`}
                className="bg-brand hover:bg-brand-dark rounded-md px-4 py-2.5 text-sm font-semibold text-white">
                Add {resource.singular}
              </Link>
            )}
          </div>

          <ul className="border-border bg-background divide-border mt-4 divide-y rounded-lg border">
            {data.results.map((row) => (
              <li key={row.id}>
                <Link href={`/portal/${slug}/${row.id}`} className="hover:bg-surface block px-4 py-3">
                  <span className="font-medium">{show(row[resource.titleKey])}</span>
                  <span className="text-secondary mt-0.5 flex flex-wrap gap-x-4 text-sm">
                    {resource.columns.map((column) => (
                      <span key={column.key}>
                        {column.label}: {show(row[column.key], column.format)}
                      </span>
                    ))}
                  </span>
                </Link>
              </li>
            ))}
            {data.results.length === 0 && <li className="text-secondary px-4 py-3">Nothing here yet.</li>}
          </ul>
          <div className="mt-3 flex items-center justify-between text-sm">
            <span className="text-secondary">{data.count} in total</span>
            <span className="flex gap-4">
              {data.previous && <Link href={pageLink(page - 1)}>Previous</Link>}
              {data.next && <Link href={pageLink(page + 1)}>Next</Link>}
            </span>
          </div>
        </>
      )}
    </PortalShell>
  );
}
