import { LeaderList, PageBody } from "@/components/public/blocks";
import { localeFrom, publicGet, type Leader } from "@/services/public";

export default async function LeadershipPage({ params }: PageProps<"/[locale]/leadership">) {
  const { locale, text } = await localeFrom(params);
  const sections = [
    ["constituency", text.constituencyLeaders],
    ["electoral_area", text.areaLeaders],
    ["branch", text.branchLeaders],
  ];
  const lists = await Promise.all(
    sections.map(([level]) => publicGet<Leader[]>("leaders/", locale, { level })),
  );

  return (
    <PageBody title={text.leadership}>
      {sections.map(([level, title], index) => (
        <section key={level} className="mt-8">
          <h2 className="text-xl font-semibold">{title}</h2>
          <LeaderList leaders={lists[index]} text={text} />
        </section>
      ))}
    </PageBody>
  );
}
