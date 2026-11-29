import { PageBody, Picture, Prose } from "@/components/public/blocks";
import { day } from "@/lib/format";
import { localeFrom, publicGet, safeSlug, type Article } from "@/services/public";

export default async function ArticlePage({ params }: PageProps<"/[locale]/news/[slug]">) {
  const { locale, text } = await localeFrom(params);
  const { slug } = await params;
  const article = await publicGet<Article>(`publications/${safeSlug(slug)}/`, locale);

  return (
    <div lang={article.language}>
      <PageBody title={article.title}>
        <p className="text-secondary mt-2 text-sm">
          {[day(article.published_at), article.category].filter(Boolean).join(" · ")}
        </p>
        {article.is_fallback && (
          <p lang="en" className="text-secondary mt-2 text-sm">
            {text.englishOnly}
          </p>
        )}
        {article.cover_url && <Picture src={article.cover_url} alt="" className="mt-4 w-full max-w-2xl" />}
        <Prose text={article.body} />
      </PageBody>
    </div>
  );
}
