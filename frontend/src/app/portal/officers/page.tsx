import Link from "next/link";

import { NoAccess } from "@/components/portal/no-access";
import { PortalShell } from "@/components/portal/portal-shell";
import { Badge } from "@/components/ui/badge";
import { officerName } from "@/lib/format";
import { can, listOfficers, requireReadyOfficer } from "@/services/portal-data";

export const dynamic = "force-dynamic";

export default async function OfficersPage({ searchParams }: PageProps<"/portal/officers">) {
  const me = await requireReadyOfficer();
  if (!can(me, "accounts.view_user")) {
    return (
      <PortalShell me={me} title="Officers">
        <NoAccess />
      </PortalShell>
    );
  }

  const params = await searchParams;
  const search = typeof params.search === "string" ? params.search : "";
  const page = Math.max(1, Math.floor(Number(params.page)) || 1);
  const data = await listOfficers(page, search);
  const pageLink = (number: number) => `/portal/officers?${new URLSearchParams({ search, page: String(number) })}`;

  return (
    <PortalShell me={me} title="Officers">
      <div className="mt-4 flex max-w-2xl flex-wrap items-center justify-between gap-3">
        {/* A plain GET form: searching works without client-side script. */}
        <form role="search" className="flex gap-2">
          <input
            type="search"
            name="search"
            defaultValue={search}
            aria-label="Search by name, email or phone"
            placeholder="Name, email or phone"
            className="border-border bg-background rounded-md border px-3 py-2 text-sm"
          />
          <button className="border-border bg-background rounded-md border px-3 py-2 text-sm font-semibold">
            Search
          </button>
        </form>
        {can(me, "accounts.add_user") && (
          <Link
            href="/portal/officers/new"
            className="bg-brand hover:bg-brand-dark rounded-md px-4 py-2.5 text-sm font-semibold text-white"
          >
            Add officer
          </Link>
        )}
      </div>

      <ul className="border-border bg-background divide-border mt-4 max-w-2xl divide-y rounded-lg border">
        {data.results.map((officer) => (
          <li key={officer.id}>
            <Link href={`/portal/officers/${officer.id}`} className="hover:bg-surface block px-4 py-3">
              <span className="flex flex-wrap items-center gap-2">
                <span className="font-medium">{officerName(officer)}</span>
                {!officer.is_active && <Badge>Deactivated</Badge>}
                {officer.is_active && officer.must_change_password && (
                  <Badge tone="attention">Temporary password</Badge>
                )}
              </span>
              <span className="text-secondary block text-sm break-all">
                {[officer.email, officer.phone].filter(Boolean).join(" · ")}
              </span>
            </Link>
          </li>
        ))}
        {data.results.length === 0 && <li className="text-secondary px-4 py-3">No officers match.</li>}
      </ul>

      <div className="mt-3 flex max-w-2xl items-center justify-between text-sm">
        <span className="text-secondary">{data.count} in total</span>
        <span className="flex gap-4">
          {data.previous && <Link href={pageLink(page - 1)}>Previous</Link>}
          {data.next && <Link href={pageLink(page + 1)}>Next</Link>}
        </span>
      </div>
    </PortalShell>
  );
}
