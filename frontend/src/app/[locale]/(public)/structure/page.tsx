import Link from "next/link";

import { Empty, PageBody } from "@/components/public/blocks";
import { localeFrom, publicGet, type Area } from "@/services/public";

export default async function StructurePage({ params }: PageProps<"/[locale]/structure">) {
  const { locale, text } = await localeFrom(params);
  const areas = await publicGet<Area[]>("structure/", locale);

  return (
    <PageBody title={text.structure}>
      <p className="text-secondary mt-2 text-sm">{text.mapPending}</p>
      {areas.length === 0 && <Empty>{text.notYetSupplied}</Empty>}
      <ul className="mt-6 grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
        {areas.map((area) => (
          <li key={area.slug} className="border-border rounded-lg border p-4">
            <h2 className="font-semibold">
              <Link href={`/${locale}/structure/${area.slug}`} className="hover:text-brand">
                {area.name}
              </Link>
            </h2>
            <ul className="mt-2 space-y-1 text-sm">
              {area.branches.map((branch) => (
                <li key={branch.slug}>
                  <Link href={`/${locale}/structure/branch/${branch.slug}`} className="hover:text-brand">
                    {branch.name}
                  </Link>
                </li>
              ))}
            </ul>
          </li>
        ))}
      </ul>
    </PageBody>
  );
}
