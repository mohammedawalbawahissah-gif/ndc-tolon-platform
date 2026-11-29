import Link from "next/link";

import { EventList, NewsList } from "@/components/public/blocks";
import { Container } from "@/components/ui/container";
import { localeFrom, publicGet, type Card, type EventCard, type Paged } from "@/services/public";

export default async function HomePage({ params }: PageProps<"/[locale]">) {
  const { locale, text } = await localeFrom(params);
  const [news, events] = await Promise.all([
    publicGet<Paged<Card>>("publications/", locale),
    publicGet<Paged<EventCard>>("events/", locale),
  ]);

  return (
    <>
      <Container className="grid items-center gap-8 py-12 md:grid-cols-2 md:py-20">
        <div>
          <h1 className="text-[clamp(2rem,5vw,3.5rem)] leading-tight font-bold">{text.heroTitle}</h1>
          <p className="text-secondary mt-2 text-sm">{text.heroPlaceholderNote}</p>
          <p className="mt-6 text-base">{text.heroIntro}</p>
        </div>
        <div className="border-border bg-surface text-secondary flex aspect-[4/3] items-center justify-center rounded-lg border border-dashed p-6 text-center text-sm">
          {text.heroImage}
        </div>
      </Container>
      <Container className="pb-12">
        <section>
          <h2 className="text-2xl font-bold">{text.latestNews}</h2>
          <NewsList items={news.results.slice(0, 3)} locale={locale} text={text} />
          <p className="mt-3 text-sm">
            <Link href={`/${locale}/news`} className="text-info underline">
              {text.seeAll}
            </Link>
          </p>
        </section>
        <section className="mt-10">
          <h2 className="text-2xl font-bold">{text.upcomingEvents}</h2>
          <EventList items={events.results.slice(0, 3)} locale={locale} text={text} />
          <p className="mt-3 text-sm">
            <Link href={`/${locale}/events`} className="text-info underline">
              {text.seeAll}
            </Link>
          </p>
        </section>
      </Container>
    </>
  );
}
