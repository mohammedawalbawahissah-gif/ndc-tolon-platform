import Link from "next/link";
import { notFound } from "next/navigation";

import { Footer } from "@/components/public/footer";
import { Header } from "@/components/public/header";
import { PageCounter } from "@/components/public/page-counter";
import { Container } from "@/components/ui/container";
import { dagHasDrafts, getDictionary } from "@/i18n";
import { en } from "@/i18n/en";
import { isLocale } from "@/i18n/config";
import { publicFind, type SiteInfo } from "@/services/public";

export const dynamic = "force-dynamic";

export default async function PublicLayout({ children, params }: LayoutProps<"/[locale]">) {
  const { locale } = await params;
  if (!isLocale(locale)) notFound();
  const { text, isFallback } = getDictionary(locale);
  // Mark English fallback text as English for screen readers.
  const textLang = isFallback ? "en" : undefined;
  // The frame must still render if the API is briefly unavailable.
  const info = await publicFind<SiteInfo>("site/", locale).catch(() => null);

  return (
    <>
      <a href="#content" className="sr-only focus:not-sr-only focus:p-3">
        {text.skipToContent}
      </a>
      <Header locale={locale} text={text} />
      {locale === "dag" && (dagHasDrafts || isFallback) && (
        // Said in both languages until a Dagbani speaker has approved the wording.
        <div role="status" className="bg-surface px-4 py-2 text-center text-sm">
          {dagHasDrafts && (
            <>
              <p>{text.translationNotice}</p>
              <p lang="en">{en.translationNotice}</p>
            </>
          )}
          {isFallback && <p lang="en">Anything not yet translated into Dagbani is shown in English.</p>}
        </div>
      )}
      {info && info.announcements.length > 0 && (
        <aside aria-label={text.announcements} className="bg-brand-light text-brand-dark">
          <Container className="py-2 text-sm font-medium">
            {info.announcements.map((item) => (
              <p key={item.slug} lang={item.language}>
                <Link href={`/${locale}/news/${item.slug}`} className="underline">
                  {item.title}
                </Link>
              </p>
            ))}
          </Container>
        </aside>
      )}
      <main id="content" lang={textLang}>
        {children}
      </main>
      <Footer locale={locale} text={text} info={info} />
      <PageCounter />
    </>
  );
}
