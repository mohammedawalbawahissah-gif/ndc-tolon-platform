import Image from "next/image";
import Link from "next/link";

import { Slideshow } from "@/components/public/slideshow";
import { site } from "@/config/site";
import type { Locale } from "@/i18n/config";
import type { Dictionary } from "@/i18n/en";
import { when } from "@/lib/format";
import type { EventCard } from "@/services/public";

const button = "inline-block rounded-sm px-5 py-3 font-bold";
const primary = `${button} text-brand-dark bg-white hover:bg-surface`;

/** The welcome, then upcoming events, then any further photographs. */
export function Hero({ locale, text, events }: { locale: Locale; text: Dictionary; events: EventCard[] }) {
  const photos = site.heroPhotos;
  const alt = (photo: string) => (photo.endsWith("/village-from-above.jpg") ? text.heroPhotoAlt : "");
  const upcoming = events.filter((event) => event.state === "upcoming" || event.state === "ongoing").slice(0, 3);

  const welcome = {
    id: "welcome",
    content: (
      <Slide photo={photos[0]} alt={photos[0] ? alt(photos[0]) : ""} first>
        {/* The party motto, from its constitution. */}
        <h1 className="text-[clamp(3rem,7vw,5.5rem)] leading-[0.95]">{text.heroTitle}</h1>
        <p className="mt-5 max-w-lg text-lg">{text.heroIntro}</p>
        <div className="mt-7 flex flex-wrap gap-3">
          <Link href={`/${locale}/leadership`} className={primary}>
            {text.meetLeaders}
          </Link>
          <Link href={`/${locale}/news`} className={`${button} border-2 border-white hover:bg-white/15`}>
            {text.latestNews}
          </Link>
        </div>
      </Slide>
    ),
  };

  const eventSlides = upcoming.map((event, index) => ({
    id: `event-${event.slug}`,
    content: (
      <Slide photo={event.cover_url || photos[(index + 1) % photos.length]} alt="">
        <p className="grad-green inline-block rounded-full px-4 py-1.5 text-sm font-bold">{text[event.state]}</p>
        <div lang={event.language}>
          <h2 className="mt-4 text-[clamp(2.5rem,6vw,4.5rem)] leading-[0.95]">{event.title}</h2>
          <p className="mt-4 text-xl font-semibold">{when(event.starts_at)}</p>
          <p className="text-lg">{event.venue}</p>
        </div>
        <Link href={`/${locale}/events/${event.slug}`} className={`${primary} mt-7`}>
          {text.readMore}
        </Link>
      </Slide>
    ),
  }));

  const photoSlides = photos.slice(1).map((photo) => ({
    id: photo,
    content: <Slide photo={photo} alt={alt(photo)} plain />,
  }));

  return (
    <Slideshow
      slides={[welcome, ...eventSlides, ...photoSlides]}
      labels={{
        slideshow: text.slideshow,
        previous: text.previous,
        next: text.next,
        pause: text.pauseSlides,
        play: text.playSlides,
      }}
    />
  );
}

function Slide({
  photo,
  alt,
  first = false,
  plain = false,
  children,
}: {
  photo?: string;
  alt: string;
  first?: boolean;
  plain?: boolean;
  children?: React.ReactNode;
}) {
  return (
    <div className="grad-red relative flex h-full min-h-[34rem] items-end overflow-hidden md:min-h-[38rem] md:items-center">
      {photo &&
        (photo.startsWith("/images/") ? (
          <Image src={photo} alt={alt} fill preload={first} sizes="100vw" className="object-cover" />
        ) : (
          // An event's own picture, served by the API with its access check.
          // eslint-disable-next-line @next/next/no-img-element
          <img src={photo} alt={alt} loading="lazy" className="absolute inset-0 h-full w-full object-cover" />
        ))}
      {!plain && (
        <>
          <div aria-hidden="true" className="hero-shade absolute inset-0" />
          <div className="max-w-page relative mx-auto w-full px-4 pt-10 pb-24 md:px-8 lg:px-12">
            <div className="max-w-xl">{children}</div>
          </div>
        </>
      )}
    </div>
  );
}
