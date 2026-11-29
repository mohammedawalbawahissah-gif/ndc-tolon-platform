import Link from "next/link";

import { LanguageSwitcher } from "@/components/public/language-switcher";
import { MenuDropdown } from "@/components/public/menu-dropdown";
import { Container } from "@/components/ui/container";
import { cadres } from "@/config/cadres";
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
          {/* Wraps instead of scrolling, so the dropdown is never clipped. */}
          <ul className="relative flex flex-wrap gap-x-5 gap-y-2 pb-3 text-sm font-medium whitespace-nowrap">
            {links.map(([path, label]) =>
              path === "/leadership" ? (
                // Anchored to the whole menu on phones, so the list stays on screen.
                <li key={path} className="sm:relative">
                  <MenuDropdown
                    label={label}
                    items={cadres.map((cadre) => ({
                      href: `/${locale}/leadership/${cadre.slug}`,
                      label: text[cadre.label],
                    }))}
                  />
                </li>
              ) : (
                <li key={path}>
                  <Link href={`/${locale}${path}`} className="hover:text-brand">
                    {label}
                  </Link>
                </li>
              ),
            )}
          </ul>
        </nav>
      </Container>
    </header>
  );
}
