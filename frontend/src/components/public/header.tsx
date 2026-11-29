import Link from "next/link";

import { LanguageSwitcher } from "@/components/public/language-switcher";
import { Container } from "@/components/ui/container";
import { site } from "@/config/site";
import type { Locale } from "@/i18n/config";

export function Header({ locale, languageLabel }: { locale: Locale; languageLabel: string }) {
  return (
    <header className="border-border border-b">
      <Container className="flex min-h-(--header-height) flex-wrap items-center justify-between gap-3 py-3">
        <Link href={`/${locale}`} className="border-brand border-l-4 pl-3 font-semibold">
          {site.shortName}
        </Link>
        <LanguageSwitcher current={locale} label={languageLabel} />
      </Container>
    </header>
  );
}
