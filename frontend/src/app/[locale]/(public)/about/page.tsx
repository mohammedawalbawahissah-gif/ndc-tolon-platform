import { Empty, PageBody, Prose } from "@/components/public/blocks";
import { localeFrom, publicFind, type PageContent } from "@/services/public";

export default async function AboutPage({ params }: PageProps<"/[locale]/about">) {
  const { locale, text } = await localeFrom(params);
  const pages = await Promise.all(
    ["about", "history", "mission", "objectives"].map((key) =>
      publicFind<PageContent>(`pages/${key}/`, locale),
    ),
  );
  const supplied = pages.filter((page) => page !== null);

  return (
    <PageBody title={text.about}>
      {supplied.length === 0 && <Empty>{text.notYetSupplied}</Empty>}
      {supplied.map((page) => (
        <section key={page.key} lang={page.language} className="mt-8">
          <h2 className="text-xl font-semibold">{page.title}</h2>
          <Prose text={page.body} />
        </section>
      ))}
    </PageBody>
  );
}
