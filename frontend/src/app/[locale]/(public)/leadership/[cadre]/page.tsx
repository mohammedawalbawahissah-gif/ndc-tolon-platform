import Link from "next/link";
import { notFound } from "next/navigation";

import { LeaderList, PageBody } from "@/components/public/blocks";
import { OfficerSearch, type SearchRow } from "@/components/public/officer-search";
import { cadres } from "@/config/cadres";
import type { Dictionary } from "@/i18n/en";
import type { Locale } from "@/i18n/config";
import { localeFrom, publicGet, type Leader } from "@/services/public";

/** Office holders shown up front; the API returns them in order of office. */
const KEY_OFFICES = 3;

const profile = (locale: Locale, leader: Leader, detail: string): SearchRow => ({
  key: `${leader.id}-${leader.position}-${leader.unit_slug}`,
  href: `/${locale}/leadership/profile/${leader.id}`,
  title: leader.full_name,
  detail,
});

/** Three key executives and a card to the rest, or, with `all`, the rest with a search box. */
function Executives({
  leaders,
  all,
  href,
  back,
  locale,
  text,
}: {
  leaders: Leader[];
  all: boolean;
  href: string;
  back: string;
  locale: Locale;
  text: Dictionary;
}) {
  const rest = leaders.slice(KEY_OFFICES);
  if (all && rest.length) {
    return (
      <>
        <p className="mt-4 text-sm">
          <Link href={back} className="text-brand underline">
            ←{" "}
            {leaders
              .slice(0, KEY_OFFICES)
              .map((leader) => leader.position)
              .join(", ")}
          </Link>
        </p>
        <OfficerSearch
          label={text.searchNameOrPosition}
          rows={rest.map((leader) => ({
            ...profile(locale, leader, leader.position ?? ""),
            photo: leader.photo_url,
          }))}
          noMatches={text.noMatches}
          moreMatches={text.moreMatches}
        />
      </>
    );
  }
  return (
    <>
      <LeaderList leaders={leaders.slice(0, KEY_OFFICES)} locale={locale} text={text} featured />
      {rest.length > 0 && (
        <Link
          href={href}
          className="grad-dark mt-6 flex items-center justify-between rounded-lg px-6 py-5 text-lg font-bold text-white hover:underline"
        >
          <span>{text.viewAllExecutives}</span>
          <span>+{rest.length}</span>
        </Link>
      )}
    </>
  );
}

export default async function CadrePage({ params, searchParams }: PageProps<"/[locale]/leadership/[cadre]">) {
  const { locale, text } = await localeFrom(params);
  const { cadre: slug } = await params;
  const cadre = cadres.find((c) => c.slug === slug);
  if (!cadre) notFound();
  const leaders = await publicGet<Leader[]>("leaders/", locale, { level: cadre.level });
  const { unit, view } = await searchParams;
  const base = `/${locale}/leadership/${cadre.slug}`;
  const all = view === "all";

  if (cadre.level === "constituency" || leaders.length === 0) {
    return (
      <PageBody title={text[cadre.label]}>
        {leaders.length === 0 ? (
          <LeaderList leaders={leaders} locale={locale} text={text} />
        ) : (
          <Executives
            leaders={leaders}
            all={all}
            href={`${base}?view=all`}
            back={base}
            locale={locale}
            text={text}
          />
        )}
      </PageBody>
    );
  }

  // Area and Branch executives are found by their unit or by name, one unit at a time.
  const units = new Map<string, { title: string; leaders: Leader[] }>();
  for (const leader of leaders) {
    const key = leader.unit_slug ?? "";
    const title = [leader.unit, leader.area].filter(Boolean).join(", ");
    if (!units.has(key)) units.set(key, { title, leaders: [] });
    units.get(key)!.leaders.push(leader);
  }
  const chosen = typeof unit === "string" ? units.get(unit) : undefined;
  const unitRows = [...units]
    .sort(([, a], [, b]) => a.title.localeCompare(b.title, "en", { numeric: true }))
    .map(([key, group]) => ({ key, href: `${base}?unit=${key}`, title: group.title }));

  return (
    <PageBody title={text[cadre.label]}>
      <OfficerSearch
        // A new choice starts with an empty, closed search box.
        key={typeof unit === "string" ? unit : ""}
        label={cadre.level === "branch" ? text.searchBranchOrName : text.searchAreaOrName}
        rows={unitRows}
        people={leaders.map((leader) => profile(locale, leader, `${leader.position}, ${leader.unit}`))}
        noMatches={text.noMatches}
        moreMatches={text.moreMatches}
      />
      {chosen && (
        <section className="mt-8">
          <h2 className="text-xl font-semibold">{chosen.title}</h2>
          <Executives
            leaders={chosen.leaders}
            all={all}
            href={`${base}?unit=${unit}&view=all`}
            back={`${base}?unit=${unit}`}
            locale={locale}
            text={text}
          />
        </section>
      )}
    </PageBody>
  );
}
