import Link from "next/link";

import { Container } from "@/components/ui/container";
import type { Dictionary } from "@/i18n/en";
import type { Locale } from "@/i18n/config";
import { day, when } from "@/lib/format";
import type { Card, EventCard, Leader } from "@/services/public";

export function PageBody({ title, children }: { title: string; children: React.ReactNode }) {
  return (
    <>
      <div className="grad-red text-white">
        <Container className="py-10 md:py-14">
          <h1 className="text-[clamp(2.5rem,6vw,4rem)]">{title}</h1>
        </Container>
        <div className="accent-band" aria-hidden="true" />
      </div>
      <Container className="pt-4 pb-14">{children}</Container>
    </>
  );
}

/** Plain text only: stored wording is never rendered as HTML. */
export function Prose({ text }: { text: string }) {
  return (
    <div className="mt-4 max-w-2xl space-y-4 leading-relaxed">
      {text.split(/\n\s*\n/).map((paragraph, index) => (
        <p key={index} className="whitespace-pre-line">
          {paragraph}
        </p>
      ))}
    </div>
  );
}

export const Empty = ({ children }: { children: React.ReactNode }) => (
  <p className="text-secondary mt-4">{children}</p>
);

export function Picture({ src, alt, className = "" }: { src: string; alt: string; className?: string }) {
  // Served by the API with its own access check, so next/image is not used.
  // eslint-disable-next-line @next/next/no-img-element
  return <img src={src} alt={alt} loading="lazy" className={`rounded-md object-cover ${className}`} />;
}

const grid = "mt-6 grid gap-6 sm:grid-cols-2 lg:grid-cols-3";
const card = "rounded-lg border-t-4 bg-white p-5 shadow-md shadow-black/10";

export function NewsList({ items, locale, text }: { items: Card[]; locale: Locale; text: Dictionary }) {
  if (items.length === 0) return <Empty>{text.nothingYet}</Empty>;
  return (
    <ul className={grid}>
      {items.map((item) => (
        <li key={item.slug} className={`${card} border-t-brand`} lang={item.language}>
          {item.cover_url && <Picture src={item.cover_url} alt="" className="mb-3 aspect-video w-full" />}
          <h3 className="text-xl font-bold">
            <Link href={`/${locale}/news/${item.slug}`} className="hover:text-brand">
              {item.title}
            </Link>
          </h3>
          <p className="text-secondary mt-1 text-sm">{day(item.published_at)}</p>
          {item.summary && <p className="mt-2 text-sm">{item.summary}</p>}
        </li>
      ))}
    </ul>
  );
}

export function EventList({ items, locale, text }: { items: EventCard[]; locale: Locale; text: Dictionary }) {
  if (items.length === 0) return <Empty>{text.nothingYet}</Empty>;
  return (
    <ul className={grid}>
      {items.map((event) => (
        <li
          key={event.slug}
          className="flex overflow-hidden rounded-lg bg-white shadow-md shadow-black/10"
          lang={event.language}
        >
          <DateBlock value={event.starts_at} />
          <div className="min-w-0 p-4">
            <h3 className="text-xl font-bold">
              <Link href={`/${locale}/events/${event.slug}`} className="hover:text-brand">
                {event.title}
              </Link>
            </h3>
            <p className="text-secondary mt-1 text-sm">{when(event.starts_at)}</p>
            <p className="text-secondary text-sm">{event.venue}</p>
            <p className="text-green mt-2 text-sm font-bold">{text[event.state]}</p>
          </div>
        </li>
      ))}
    </ul>
  );
}

/** Day and month, large, for scanning. The full date is written beside it. */
function DateBlock({ value }: { value: string }) {
  const date = new Date(value);
  const part = (options: Intl.DateTimeFormatOptions) =>
    new Intl.DateTimeFormat("en-GB", { ...options, timeZone: "Africa/Accra" }).format(date);
  return (
    <div aria-hidden="true" className="grad-green flex w-20 shrink-0 flex-col items-center pt-4 text-white">
      <span className="text-4xl font-black [font-stretch:68%]">{part({ day: "numeric" })}</span>
      <span className="text-sm font-semibold">{part({ month: "short" })}</span>
    </div>
  );
}

export function LeaderList({
  leaders,
  locale,
  text,
  featured = false,
}: {
  leaders: Leader[];
  locale: Locale;
  text: Dictionary;
  /** Key office holders: keep the cards level when only some have a photo. */
  featured?: boolean;
}) {
  if (leaders.length === 0) return <Empty>{text.nothingYet}</Empty>;
  const placeholders = featured && leaders.some((leader) => leader.photo_url);
  return (
    <ul className={grid}>
      {leaders.map((leader) => (
        <li
          key={`${leader.id}-${leader.position}-${leader.unit_slug}`}
          // The whole card is clickable through the stretched link on the name.
          className={`${card} border-t-green hover:border-t-brand relative`}
        >
          {leader.photo_url ? (
            <Picture src={leader.photo_url} alt="" className="mb-4 aspect-square w-full object-top" />
          ) : (
            placeholders && (
              <div
                aria-hidden="true"
                className="grad-green mb-4 flex aspect-square w-full items-center justify-center rounded-md text-5xl font-black text-white"
              >
                {leader.full_name
                  .split(" ")
                  .map((word) => word[0])
                  .slice(0, 2)
                  .join("")}
              </div>
            )
          )}
          <h3 className="font-semibold">
            <Link
              href={`/${locale}/leadership/profile/${leader.id}`}
              className="after:absolute after:inset-0"
            >
              {leader.full_name}
            </Link>
          </h3>
          <p className="text-brand-dark text-sm font-medium">{leader.position}</p>
          {leader.unit && <p className="text-secondary text-sm">{leader.unit}</p>}
          <p
            className="text-brand-dark mt-3 text-sm font-bold underline underline-offset-4"
            aria-hidden="true"
          >
            {text.viewProfile}
          </p>
        </li>
      ))}
    </ul>
  );
}

export function Pager({
  page,
  pages,
  href,
  text,
}: {
  page: number;
  pages: number;
  href: (page: number) => string;
  text: Dictionary;
}) {
  if (pages <= 1) return null;
  return (
    <nav className="mt-6 flex gap-4 text-sm font-medium" aria-label={text.pagesLabel}>
      {page > 1 && <Link href={href(page - 1)}>{text.previous}</Link>}
      <span className="text-secondary">
        {page} / {pages}
      </span>
      {page < pages && <Link href={href(page + 1)}>{text.next}</Link>}
    </nav>
  );
}
