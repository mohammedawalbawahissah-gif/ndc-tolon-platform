import { notFound } from "next/navigation";

import { Footer } from "@/components/public/footer";
import { Header } from "@/components/public/header";
import { isLocale } from "@/i18n/config";
import { getDictionary } from "@/i18n";

export default async function PublicLayout({ children, params }: LayoutProps<"/[locale]">) {
  const { locale } = await params;
  if (!isLocale(locale)) notFound();
  const { text, isFallback } = getDictionary(locale);
  // Mark English fallback text as English for screen readers.
  const textLang = isFallback ? "en" : undefined;

  return (
    <>
      <a href="#content" className="sr-only focus:not-sr-only focus:p-3">
        {text.skipToContent}
      </a>
      <Header locale={locale} languageLabel={text.languageLabel} />
      {isFallback && (
        <p lang="en" role="status" className="bg-surface px-4 py-2 text-center text-sm">
          Some content is not yet available in Dagbani, so it is shown in English.
        </p>
      )}
      <main id="content" lang={textLang}>
        {children}
      </main>
      <Footer note={text.footerNote} />
    </>
  );
}
