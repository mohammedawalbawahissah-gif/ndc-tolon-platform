import { notFound } from "next/navigation";

import { LeaderList, PageBody } from "@/components/public/blocks";
import { cadres } from "@/config/cadres";
import { localeFrom, publicGet, type Leader } from "@/services/public";

export default async function CadrePage({ params }: PageProps<"/[locale]/leadership/[cadre]">) {
  const { locale, text } = await localeFrom(params);
  const { cadre: slug } = await params;
  const cadre = cadres.find((c) => c.slug === slug);
  if (!cadre) notFound();
  const leaders = await publicGet<Leader[]>("leaders/", locale, { level: cadre.level });

  // Area and Branch executives are listed under their own Electoral Area or Branch.
  const units = new Map<string, { title: string; leaders: Leader[] }>();
  for (const leader of leaders) {
    const key = leader.unit_slug ?? "";
    const title = [leader.unit, leader.area].filter(Boolean).join(", ");
    if (!units.has(key)) units.set(key, { title, leaders: [] });
    units.get(key)!.leaders.push(leader);
  }
  const groups = [...units].sort(([, a], [, b]) => a.title.localeCompare(b.title));

  return (
    <PageBody title={text[cadre.label]}>
      {cadre.level === "constituency" || groups.length === 0 ? (
        <LeaderList leaders={leaders} locale={locale} text={text} />
      ) : (
        <>
          {groups.length > 1 && (
            <ul className="mt-4 flex flex-wrap gap-2 text-sm">
              {groups.map(([key, group]) => (
                <li key={key}>
                  <a href={`#${key}`} className="border-border hover:border-brand block rounded-full border px-3 py-1">
                    {group.title}
                  </a>
                </li>
              ))}
            </ul>
          )}
          {groups.map(([key, group]) => (
            <section key={key} id={key} className="mt-8 scroll-mt-4">
              <h2 className="text-xl font-semibold">{group.title}</h2>
              <LeaderList leaders={group.leaders} locale={locale} text={text} />
            </section>
          ))}
        </>
      )}
    </PageBody>
  );
}
