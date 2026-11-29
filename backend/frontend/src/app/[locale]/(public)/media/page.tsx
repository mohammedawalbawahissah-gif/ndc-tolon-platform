import Link from "next/link";

import { Empty, PageBody, Picture } from "@/components/public/blocks";
import { localeFrom, publicGet, type Gallery } from "@/services/public";

export default async function MediaPage({ params, searchParams }: PageProps<"/[locale]/media">) {
  const { locale, text } = await localeFrom(params);
  const query = await searchParams;
  const album = typeof query.album === "string" ? query.album : "";
  const gallery = await publicGet<Gallery>("gallery/", locale, album ? { album } : {});

  return (
    <PageBody title={text.media}>
      {gallery.albums.length > 0 && (
        <ul className="mt-4 flex flex-wrap gap-2 text-sm" aria-label={text.albums}>
          <li>
            <Link href={`/${locale}/media`} className="border-border block rounded-md border px-3 py-1.5">
              {text.all}
            </Link>
          </li>
          {gallery.albums.map((item) => (
            <li key={item.id}>
              <Link
                href={`/${locale}/media?album=${item.id}`}
                aria-current={album === item.id ? "true" : undefined}
                className="border-border aria-[current]:bg-brand-light block rounded-md border px-3 py-1.5"
              >
                {item.title} ({item.count})
              </Link>
            </li>
          ))}
        </ul>
      )}
      {gallery.items.length === 0 && <Empty>{text.nothingYet}</Empty>}
      <ul className="mt-4 grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
        {gallery.items.map((item) => (
          <li key={item.url} className="border-border rounded-lg border p-3">
            {item.kind === "image" ? (
              <Picture src={item.url} alt={item.caption || item.title} className="aspect-video w-full" />
            ) : (
              <a href={item.url} rel="noopener noreferrer" target="_blank" className="text-brand-dark underline">
                {text.watchVideo}
              </a>
            )}
            <p className="mt-2 text-sm font-medium">{item.title}</p>
            {item.caption && <p className="text-secondary text-sm">{item.caption}</p>}
          </li>
        ))}
      </ul>
    </PageBody>
  );
}
