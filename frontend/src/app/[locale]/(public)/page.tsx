import Image from "next/image";
import Link from "next/link";

import { EventList, NewsList } from "@/components/public/blocks";
import { Container } from "@/components/ui/container";
import { site } from "@/config/site";
import { cadres } from "@/config/cadres";
import { localeFrom, publicGet, type Card, type EventCard, type Paged } from "@/services/public";

const cadreColours = ["bg-green", "bg-ink", "bg-brand"];
const button = "inline-block rounded-sm px-5 py-3 font-bold";

export default async function HomePage({ params }: PageProps<"/[locale]">) {
  const { locale, text } = await localeFrom(params);
  const [news, events] = await Promise.all([
    publicGet<Paged<Card>>("publications/", locale),
    publicGet<Paged<EventCard>>("events/", locale),
  ]);

  return (
    <>
      <div className="bg-brand grid text-white md:grid-cols-2">
        <div className="px-4 py-12 md:px-8 md:py-20 lg:pr-12 lg:pl-[max(3rem,calc((100%*2-var(--container-page))/2+3rem))]">
          {/* The party motto, from its constitution. */}
          <h1 className="text-[clamp(3rem,7vw,6rem)] leading-[0.95]">{text.heroTitle}</h1>
          <p className="mt-6 max-w-lg text-lg">{text.heroIntro}</p>
          <div className="mt-8 flex flex-wrap gap-3">
            <Link href={`/${locale}/leadership`} className={`${button} text-brand-dark bg-white hover:bg-surface`}>
              {text.meetLeaders}
            </Link>
            <Link href={`/${locale}/news`} className={`${button} border-2 border-white hover:bg-brand-dark`}>
              {text.latestNews}
            </Link>
          </div>
        </div>
        {site.heroPhoto ? (
          <div className="relative aspect-[3/2] md:aspect-auto md:min-h-[32rem]">
            <Image
              src={site.heroPhoto}
              alt={text.heroPhotoAlt}
              fill
              preload
              sizes="(min-width: 768px) 50vw, 100vw"
              className="object-cover"
            />
          </div>
        ) : (
          <div aria-hidden="true" className="weave min-h-24" />
        )}
      </div>

      <section aria-labelledby="executives">
        <h2 id="executives" className="sr-only">
          {text.leadership}
        </h2>
        <ul className="grid sm:grid-cols-3">
          {cadres.map((cadre, index) => (
            <li key={cadre.slug}>
              <Link
                href={`/${locale}/leadership/${cadre.slug}`}
                className={`${cadreColours[index]} block h-full px-6 py-8 text-center text-3xl font-black text-white [font-stretch:68%] hover:underline`}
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
