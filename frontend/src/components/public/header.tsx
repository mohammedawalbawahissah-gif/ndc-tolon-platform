import Link from "next/link";

import { LanguageSwitcher } from "@/components/public/language-switcher";
import { MenuDropdown } from "@/components/public/menu-dropdown";
import { NavLink } from "@/components/public/nav-link";
import { BrandMark } from "@/components/ui/brand-mark";
import { Container } from "@/components/ui/container";
import { cadres } from "@/config/cadres";
import { site } from "@/config/site";
import { englishOnly } from "@/i18n";
import type { Locale } from "@/i18n/config";
import type { Dictionary } from "@/i18n/en";

export function Header({ locale, text }: { locale: Locale; text: Dictionary }) {
  const links = [
    ["", "home"],
    ["/about", "about"],
    ["/leadership", "leadership"],
    ["/news", "news"],
    ["/events", "events"],
    ["/structure", "structure"],
    ["/media", "media"],
    ["/contact", "contact"],
  ] as const;
  return (
    <header>
      <div className="accent-band" aria-hidden="true" />
      <Container className="flex flex-wrap items-center justify-between gap-3 py-3 md:py-4">
        <Link href={`/${locale}`} aria-label={site.shortName}>
          <BrandMark sub={text.brandLine} />
        </Link>
        <LanguageSwitcher current={locale} label={text.languageLabel} />
      </Container>
      <nav aria-label={text.menuLabel} className="grad-dark text-white">
        <Container>
          {/* Wraps instead of scrolling, so the dropdown is never clipped. */}
          <ul className="relative flex flex-wrap gap-x-4 text-sm md:gap-x-6 font-semibold whitespace-nowrap">
            {links.map(([path, key]) =>
              path === "/leadership" ? (
                // Anchored to the whole menu on phones, so the list stays on screen.
                <li key={path} className="sm:relative" lang={englishOnly(locale, key)}>
                  <MenuDropdown
                    label={text[key]}
                    items={cadres.map((cadre) => ({
                      href: `/${locale}/leadership/${cadre.slug}`,
                      label: text[cadre.label],
                    }))}
                  />
                </li>
              ) : (
                <li key={path}>
                  <NavLink href={`/${locale}${path}`} label={text[key]} lang={englishOnly(locale, key)} />
                </li>
              ),
            )}
          </ul>
        </Container>
      </nav>
    </header>
  );
}
