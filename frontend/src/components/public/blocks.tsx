import Link from "next/link";

import { Container } from "@/components/ui/container";
import type { Dictionary } from "@/i18n/en";
import type { Locale } from "@/i18n/config";
import { day, when } from "@/lib/format";
import type { Card, EventCard, Leader } from "@/services/public";

export function PageBody({ title, children }: { title: string; children: React.ReactNode }) {
  return (
    <Container className="py-10">
      <h1 className="text-3xl font-bold">{title}</h1>
      {children}
    </Container>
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

const grid = "mt-4 grid gap-4 sm:grid-cols-2 lg:grid-cols-3";

export function NewsList({ items, locale, text }: { items: Card[]; locale: Locale; text: Dictionary }) {
  if (items.length === 0) return <Empty>{text.nothingYet}</Empty>;
  return (
    <ul className={grid}>
      {items.map((item) => (
        <li key={item.slug} className="border-border rounded-lg border p-4" lang={item.language}>
          {item.cover_url && <Picture src={item.cover_url} alt="" className="mb-3 aspect-video w-full" />}
          <h3 className="font-semibold">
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
        <li key={event.slug} className="border-border rounded-lg border p-4" lang={event.language}>
          <h3 className="font-semibold">
            <Link href={`/${locale}/events/${event.slug}`} className="hover:text-brand">
              {event.title}
            </Link>
          </h3>
          <p className="text-secondary mt-1 text-sm">{when(event.starts_at)}</p>
          <p className="text-secondary text-sm">{event.venue}</p>
          <p className="mt-2 text-xs font-semibold">{text[event.state]}</p>
        </li>
      ))}
    </ul>
  );
}

export function LeaderList({
  leaders,
  locale,
  text,
}: {
  leaders: Leader[];
  locale: Locale;
  text: Dictionary;
}) {
  if (leaders.length === 0) return <Empty>{text.nothingYet}</Empty>;
  return (
    <ul className={grid}>
      {leaders.map((leader) => (
        <li
          key={`${leader.id}-${leader.position}-${leader.unit_slug}`}
          // The whole card is clickable through the stretched link on the name.
          className="border-border hover:border-brand relative rounded-lg border p-4"
        >
          {leader.photo_url && <Picture src={leader.photo_url} alt="" className="mb-3 aspect-square w-32" />}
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
          <p className="text-brand mt-2 text-sm" aria-hidden="true">
            {text.viewProfile} →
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
    <nav className="mt-6 flex gap-4 text-sm font-medium" aria-label="Pages">
      {page > 1 && <Link href={href(page - 1)}>{text.previous}</Link>}
      <span className="text-secondary">
        {page} / {pages}
      </span>
      {page < pages && <Link href={href(page + 1)}>{text.next}</Link>}
    </nav>
  );
}
