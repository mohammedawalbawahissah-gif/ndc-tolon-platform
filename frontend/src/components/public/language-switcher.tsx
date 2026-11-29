"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";

import { localeNames, locales, type Locale } from "@/i18n/config";

export function LanguageSwitcher({ current, label }: { current: Locale; label: string }) {
  const pathname = usePathname();
  const rest = pathname.split("/").slice(2).join("/");

  return (
    <nav aria-label={label}>
      <ul className="flex gap-1">
        {locales.map((locale) => (
          <li key={locale}>
            {/* A full page load is expected: each language has its own root layout. */}
            <Link
              href={rest ? `/${locale}/${rest}` : `/${locale}`}
              hrefLang={locale}
              aria-current={locale === current ? "true" : undefined}
              className="text-secondary aria-[current]:bg-brand-light aria-[current]:text-brand-dark rounded-sm px-3 py-2 text-sm font-medium"
            >
              {localeNames[locale]}
            </Link>
          </li>
        ))}
      </ul>
    </nav>
  );
}
