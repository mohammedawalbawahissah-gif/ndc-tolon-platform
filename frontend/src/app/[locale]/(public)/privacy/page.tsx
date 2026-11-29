import { Empty, PageBody, Prose } from "@/components/public/blocks";
import { localeFrom, publicFind, type PageContent } from "@/services/public";

export default async function PrivacyPage({ params }: PageProps<"/[locale]/privacy">) {
  const { locale, text } = await localeFrom(params);
  const page = await publicFind<PageContent>("pages/privacy/", locale);
  return (
    <PageBody title={page?.title ?? text.privacy}>
      {page ? <Prose text={page.body} /> : <Empty>{text.notYetSupplied}</Empty>}
    </PageBody>
  );
}
