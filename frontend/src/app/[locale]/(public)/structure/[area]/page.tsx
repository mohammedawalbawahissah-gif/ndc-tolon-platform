import Link from "next/link";

import { Empty, LeaderList, PageBody } from "@/components/public/blocks";
import { localeFrom, publicGet, safeSlug, type AreaDetail } from "@/services/public";

export default async function AreaPage({ params }: PageProps<"/[locale]/structure/[area]">) {
  const { locale, text } = await localeFrom(params);
  const { area: slug } = await params;
  const area = await publicGet<AreaDetail>(`structure/areas/${safeSlug(slug)}/`, locale);

  return (
    <PageBody title={area.name}>
      <p className="text-secondary mt-1 text-sm">{text.electoralArea}</p>
      <h2 className="mt-6 text-xl font-semibold">{text.branches}</h2>
      {area.branches.length === 0 && <Empty>{text.nothingYet}</Empty>}
      <ul className="mt-3 space-y-1">
        {area.branches.map((branch) => (
          <li key={branch.slug}>
            <Link href={`/${locale}/structure/branch/${branch.slug}`} className="text-brand-dark underline">
              {branch.name}
            </Link>
          </li>
        ))}
      </ul>
      <h2 className="mt-8 text-xl font-semibold">{text.leaders}</h2>
      <LeaderList leaders={area.leaders} locale={locale} text={text} />
    </PageBody>
  );
}
