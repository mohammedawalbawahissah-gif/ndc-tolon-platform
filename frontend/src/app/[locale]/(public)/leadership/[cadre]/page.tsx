import Link from "next/link";
import { notFound } from "next/navigation";

import { LeaderList, PageBody } from "@/components/public/blocks";
import { cadres } from "@/config/cadres";
import { localeFrom, publicGet, type Leader } from "@/services/public";

export default async function CadrePage({ params, searchParams }: PageProps<"/[locale]/leadership/[cadre]">) {
  const { locale, text } = await localeFrom(params);
  const { cadre: slug } = await params;
  const cadre = cadres.find((c) => c.slug === slug);
  if (!cadre) notFound();
  const leaders = await publicGet<Leader[]>("leaders/", locale, { level: cadre.level });

  if (cadre.level === "constituency" || leaders.length === 0) {
    return (
      <PageBody title={text[cadre.label]}>
        <LeaderList leaders={leaders} locale={locale} text={text} />
      </PageBody>
    );
  }

  // Area and Branch executives are chosen by their unit and shown one unit at a time.
  const units = new Map<string, { title: string; leaders: Leader[] }>();
  for (const leader of leaders) {
    const key = leader.unit_slug ?? "";
    const title = [leader.unit, leader.area].filter(Boolean).join(", ");
    if (!units.has(key)) units.set(key, { title, leaders: [] });
    units.get(key)!.leaders.push(leader);
  }
  const { unit } = await searchParams;
  const chosen = typeof unit === "string" ? units.get(unit) : undefined;

  if (chosen) {
    return (
      <PageBody title={text[cadre.label]}>
        <p className="mt-2 text-sm">
          <Link href={`/${locale}/leadership/${cadre.slug}`} className="text-brand">
            ← {text[cadre.label]}
          </Link>
        </p>
        <h2 className="mt-6 text-xl font-semibold">{chosen.title}</h2>
        <LeaderList leaders={chosen.leaders} locale={locale} text={text} />
      </PageBody>
    );
  }

  const sorted = [...units].sort(([, a], [, b]) => a.title.localeCompare(b.title, "en", { numeric: true }));
  return (
    <PageBody title={text[cadre.label]}>
      <ul className="mt-6 grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
        {sorted.map(([key, group]) => (
          <li key={key}>
            <Link
              href={`/${locale}/leadership/${cadre.slug}?unit=${key}`}
              className="border-border border-l-green hover:border-l-brand block h-full rounded-lg border border-l-4 bg-white px-4 py-3 font-semibold hover:underline"
            >
              {group.title}
            </Link>
          </li>
        ))}
      </ul>
    </PageBody>
  );
}
