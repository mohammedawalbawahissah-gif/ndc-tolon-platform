import { NoAccess } from "@/components/portal/no-access";
import { PortalShell } from "@/components/portal/portal-shell";
import { requireReadyOfficer } from "@/services/portal-data";
import { portalRead } from "@/services/portal-read";
import type { components } from "@/types/schema";

export const dynamic = "force-dynamic";

export default async function DashboardPage() {
  const me = await requireReadyOfficer();
  const sections = await portalRead<components["schemas"]["Section"][]>("analytics/summary/");

  return (
    <PortalShell me={me} title="Summary figures">
      {!sections ? (
        <NoAccess />
      ) : (
        <>
          <p className="mt-3 flex gap-4 text-sm print:hidden">
            <a href="/api/v1/analytics/export/excel/" download className="text-brand-dark underline">
              Download Excel
            </a>
            <a href="/api/v1/analytics/export/pdf/" download className="text-brand-dark underline">
              Download PDF
            </a>
          </p>
          <div className="mt-4 grid gap-4 lg:grid-cols-2">
            {sections.map((section) => (
              <section key={section.key} className="border-border bg-background rounded-lg border p-4">
                <table className="w-full text-sm">
                  <caption className="mb-2 text-left text-base font-semibold">{section.title}</caption>
                  <thead>
                    <tr className="border-border text-secondary border-b text-left">
                      {section.columns.map((column, i) => (
                        <th key={column} scope="col" className={`py-1 font-medium ${i ? "text-right" : ""}`}>
                          {column}
                        </th>
                      ))}
                    </tr>
                  </thead>
                  <tbody>
                    {section.rows.map((row) => (
                      <tr key={row[0]} className="border-border border-b last:border-0">
                        <th scope="row" className="py-1 text-left font-normal">
                          {row[0]}
                        </th>
                        <td className="py-1 text-right tabular-nums">{row[1]}</td>
                      </tr>
                    ))}
                    {section.rows.length === 0 && (
                      <tr>
                        <td className="text-secondary py-1">Nothing yet.</td>
                      </tr>
                    )}
                  </tbody>
                </table>
                {section.note && <p className="text-secondary mt-2 text-xs">{section.note}</p>}
              </section>
            ))}
          </div>
        </>
      )}
    </PortalShell>
  );
}
