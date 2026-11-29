import Link from "next/link";

import { EventList, NewsList } from "@/components/public/blocks";
import { Hero } from "@/components/public/hero";
import { Container } from "@/components/ui/container";
import { cadres } from "@/config/cadres";
import { localeFrom, publicGet, type Card, type EventCard, type Paged } from "@/services/public";

const cadreColours = ["grad-green", "grad-dark", "grad-red"];

export default async function HomePage({ params }: PageProps<"/[locale]">) {
  const { locale, text } = await localeFrom(params);
  const [news, events] = await Promise.all([
    publicGet<Paged<Card>>("publications/", locale),
    publicGet<Paged<EventCard>>("events/", locale),
  ]);

  return (
    <>
      <Hero locale={locale} text={text} events={events.results} />

      <section aria-labelledby="executives" className="max-w-page mx-auto w-full px-4 pt-10 md:px-8 lg:px-12">
        <h2 id="executives" className="sr-only">
          {text.leadership}
        </h2>
        <ul className="grid gap-4 sm:grid-cols-3">
          {cadres.map((cadre, index) => (
            <li key={cadre.slug}>
              <Link
                href={`/${locale}/leadership/${cadre.slug}`}
                className={`${cadreColours[index]} block h-full rounded-lg px-6 py-8 text-center text-3xl font-black text-white shadow-lg shadow-black/15 [font-stretch:68%] hover:underline`}
              >
                {text[cadre.label]}
              </Link>
            </li>
          ))}
        </ul>
      </section>

      <Container className="py-14">
        <section>
          <SectionHead title={text.latestNews} href={`/${locale}/news`} all={text.seeAll} />
          <NewsList items={news.results.slice(0, 3)} locale={locale} text={text} />
        </section>
        <section className="mt-14">
          <SectionHead title={text.upcomingEvents} href={`/${locale}/events`} all={text.seeAll} />
          <EventList items={events.results.slice(0, 3)} locale={locale} text={text} />
        </section>
      </Container>
    </>
  );
}

function SectionHead({ title, href, all }: { title: string; href: string; all: string }) {
  return (
    <div className="flex flex-wrap items-end justify-between gap-3">
      <h2 className="section-title text-4xl">{title}</h2>
      <Link href={href} className="text-brand-dark text-sm font-bold underline underline-offset-4">
        {all}
      </Link>
    </div>
  );
}
