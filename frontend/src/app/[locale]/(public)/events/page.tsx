import Link from "next/link";

import { EventList, PageBody, Pager } from "@/components/public/blocks";
import { localeFrom, publicGet, type EventCard, type Paged } from "@/services/public";

export default async function EventsPage({ params, searchParams }: PageProps<"/[locale]/events">) {
  const { locale, text } = await localeFrom(params);
  const query = await searchParams;
  const show = query.when === "past" ? "past" : "upcoming";
  const page = typeof query.page === "string" ? query.page : "1";
  const data = await publicGet<Paged<EventCard>>("events/", locale, { when: show, page });

  return (
    <PageBody title={text.events}>
      <ul className="mt-4 flex gap-2 text-sm">
        {[
          ["upcoming", text.upcomingEvents],
          ["past", text.pastEvents],
        ].map(([value, label]) => (
          <li key={value}>
            <Link
              href={`/${locale}/events?when=${value}`}
              aria-current={show === value ? "true" : undefined}
              className="border-border aria-[current]:bg-brand-light block rounded-md border px-3 py-1.5"
            >
              {label}
            </Link>
          </li>
        ))}
      </ul>
      <EventList items={data.results} locale={locale} text={text} />
      <Pager page={data.page} pages={data.pages} text={text}
        href={(number) => `/${locale}/events?when=${show}&page=${number}`} />
    </PageBody>
  );
}
