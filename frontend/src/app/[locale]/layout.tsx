import "@fontsource-variable/noto-sans/standard.css";
import "../globals.css";

import type { Metadata } from "next";
import { notFound } from "next/navigation";

import { site } from "@/config/site";
import { isLocale, locales } from "@/i18n/config";

export const metadata: Metadata = {
  icons: { icon: site.partyLogo || "/brand/tab.svg" },
  title: { default: site.name, template: `%s | ${site.shortName}` },
  robots: { index: false, follow: false }, // remove at go-live approval
};

export const dynamicParams = false;

export function generateStaticParams() {
  return locales.map((locale) => ({ locale }));
}

export default async function LocaleLayout({ children, params }: LayoutProps<"/[locale]">) {
  const { locale } = await params;
  if (!isLocale(locale)) notFound();

  return (
    <html lang={locale}>
      <body className="flex min-h-screen flex-col">{children}</body>
    </html>
  );
}
