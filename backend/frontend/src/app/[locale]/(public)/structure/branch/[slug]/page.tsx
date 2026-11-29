import Link from "next/link";

import { LeaderList, PageBody } from "@/components/public/blocks";
import { localeFrom, publicGet, safeSlug, type BranchDetail } from "@/services/public";

export default async function BranchPage({ params }: PageProps<"/[locale]/structure/branch/[slug]">) {
  const { locale, text } = await localeFrom(params);
  const { slug } = await params;
  const branch = await publicGet<BranchDetail>(`structure/branches/${safeSlug(slug)}/`, locale);

  return (
    <PageBody title={branch.name}>
      <p className="mt-1 text-sm">
        {text.branch} ·{" "}
        <Link href={`/${locale}/structure/${branch.area_slug}`} className="text-brand-dark underline">
          {branch.area_name}
        </Link>
      </p>
      {branch.latitude && branch.longitude ? (
        <p className="mt-4 text-sm">
          {text.location}: {branch.latitude}, {branch.longitude}
        </p>
      ) : (
        <p className="text-secondary mt-4 text-sm">{text.mapPending}</p>
      )}
      <h2 className="mt-8 text-xl font-semibold">{text.leaders}</h2>
      <LeaderList leaders={branch.leaders} locale={locale} text={text} />
    </PageBody>
  );
}
