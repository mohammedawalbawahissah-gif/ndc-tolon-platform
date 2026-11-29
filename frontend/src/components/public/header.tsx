import Link from "next/link";

import { LanguageSwitcher } from "@/components/public/language-switcher";
import { Container } from "@/components/ui/container";
import { site } from "@/config/site";
import type { Locale } from "@/i18n/config";
import type { Dictionary } from "@/i18n/en";

export function Header({ locale, text }: { locale: Locale; text: Dictionary }) {
  const links = [
    ["", text.home],
    ["/about", text.about],
    ["/leadership", text.leadership],
    ["/news", text.news],
    ["/events", text.events],
    ["/structure", text.structure],
    ["/media", text.media],
    ["/contact", text.contact],
  ];
  return (
    <header className="border-border border-b">
      <Container className="flex min-h-(--header-height) flex-wrap items-center justify-between gap-3 py-3">
        <Link href={`/${locale}`} className="border-brand border-l-4 pl-3 font-semibold">
          {site.shortName}
        </Link>
        <LanguageSwitcher current={locale} label={text.languageLabel} />
      </Container>
      <Container>
        <nav aria-label={text.menuLabel}>
          <ul className="flex gap-x-5 overflow-x-auto pb-3 text-sm font-medium whitespace-nowrap">
            {links.map(([path, label]) => (
              <li key={path}>
                <Link href={`/${locale}${path}`} className="hover:text-brand">
                  {label}
                </Link>
              </li>
            ))}
          </ul>
        </nav>
      </Container>
    </header>
  );
}
