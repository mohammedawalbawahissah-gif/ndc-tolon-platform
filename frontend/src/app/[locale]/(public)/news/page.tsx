import Link from "next/link";

import { NewsList, PageBody, Pager } from "@/components/public/blocks";
import { localeFrom, publicGet, type Card, type Category, type Paged } from "@/services/public";

export default async function NewsPage({ params, searchParams }: PageProps<"/[locale]/news">) {
  const { locale, text } = await localeFrom(params);
  const query = await searchParams;
  const one = (name: string) => (typeof query[name] === "string" ? (query[name] as string) : "");
  const filters: Record<string, string> = {};
  if (one("type")) filters.type = one("type");
  if (one("category")) filters.category = one("category");

  const [data, categories] = await Promise.all([
    publicGet<Paged<Card>>("publications/", locale, { ...filters, page: one("page") || "1" }),
    publicGet<Category[]>("categories/", locale),
  ]);
  const link = (extra: Record<string, string>) => `/${locale}/news?${new URLSearchParams(extra)}`;
  const types = [
    ["", text.all],
    ["news", text.typeNews],
    ["statement", text.typeStatement],
    ["press_release", text.typePressRelease],
    ["announcement", text.typeAnnouncement],
  ];

  return (
    <PageBody title={text.news}>
      <ul className="mt-4 flex flex-wrap gap-2 text-sm">
        {types.map(([type, label]) => (
          <li key={type}>
            <Link
              href={link(type ? { type } : {})}
              aria-current={(filters.type ?? "") === type && !filters.category ? "true" : undefined}
              className="border-border aria-[current]:bg-brand-light block rounded-md border px-3 py-1.5"
            >
              {label}
            </Link>
          </li>
        ))}
        {categories.map((category) => (
          <li key={category.slug}>
            <Link
              href={link({ category: category.slug })}
              aria-current={filters.category === category.slug ? "true" : undefined}
              className="border-border aria-[current]:bg-brand-light block rounded-md border px-3 py-1.5"
            >
              {category.name}
            </Link>
          </li>
        ))}
      </ul>
      <NewsList items={data.results} locale={locale} text={text} />
      <Pager page={data.page} pages={data.pages} text={text}
        href={(page) => link({ ...filters, page: String(page) })} />
    </PageBody>
  );
}
