import Link from "next/link";
import { siFacebook, siInstagram, siTiktok, siWhatsapp, siX, siYoutube } from "simple-icons";

import { PartyLogo } from "@/components/ui/brand-mark";
import { Container } from "@/components/ui/container";
import { site } from "@/config/site";
import { englishOnly } from "@/i18n";
import type { Locale } from "@/i18n/config";
import type { Dictionary } from "@/i18n/en";
import { intlPhone } from "@/lib/format";
import type { SiteInfo } from "@/services/public";

/** Outline icons for the contact details, drawn on a 24 by 24 grid. */
const contactIcons = {
  phone:
    "M6.5 3h3l1.5 5-2 1.5a11 11 0 0 0 5.5 5.5L16 13l5 1.5v3a3 3 0 0 1-3 3A15 15 0 0 1 3.5 6a3 3 0 0 1 3-3Z",
  email: "M3 6h18v12H3zM3 7l9 7 9-7",
  address: "M12 21s7-6.2 7-11a7 7 0 0 0-14 0c0 4.8 7 11 7 11ZM12 12.5a2.5 2.5 0 1 0 0-5 2.5 2.5 0 0 0 0 5Z",
};

function Icon({ path, outline = false }: { path: string; outline?: boolean }) {
  return (
    <svg
      viewBox="0 0 24 24"
      aria-hidden="true"
      className="size-5 shrink-0"
      fill={outline ? "none" : "currentColor"}
      stroke={outline ? "currentColor" : undefined}
      strokeWidth={outline ? 1.8 : undefined}
      strokeLinejoin="round"
    >
      <path d={path} />
    </svg>
  );
}

const pages = [
  ["", "home"],
  ["/about", "about"],
  ["/leadership", "leadership"],
  ["/news", "news"],
  ["/events", "events"],
  ["/structure", "structure"],
  ["/media", "media"],
  ["/contact", "contact"],
] as const;

export function Footer({ locale, text, info }: { locale: Locale; text: Dictionary; info: SiteInfo | null }) {
  const social = info
    ? (
        [
          ["Facebook", info.facebook_url, siFacebook],
          ["X", info.x_url, siX],
          ["Instagram", info.instagram_url, siInstagram],
          ["TikTok", info.tiktok_url, siTiktok],
          ["YouTube", info.youtube_url, siYoutube],
          ["WhatsApp", info.whatsapp_url, siWhatsapp],
        ] as const
      ).filter(([, url]) => url.startsWith("https://"))
    : [];
  const contacts = info
    ? [
        // Telephone links take digits and a leading plus only.
        {
          label: text.phone,
          value: intlPhone(info.phone),
          icon: contactIcons.phone,
          href: `tel:${intlPhone(info.phone).replace(/[^\d+]/g, "")}`,
        },
        { label: text.email, value: info.email, icon: contactIcons.email, href: `mailto:${info.email}` },
        { label: text.office, value: info.office_address, icon: contactIcons.address, href: "" },
      ].filter((contact) => contact.value)
    : [];
  return (
    <footer className="bg-ink mt-auto text-white">
      <div className="accent-band" aria-hidden="true" />
      <Container className="grid gap-10 py-10 text-sm md:grid-cols-2 lg:grid-cols-3">
        <div className="space-y-3 md:col-span-2 lg:col-span-1">
          <PartyLogo className="logo-on-dark h-24 w-24" />
          <p className="max-w-md text-2xl font-black [font-stretch:68%]">{site.name}</p>
          <p className="text-base font-semibold">{text.heroTitle}</p>
        </div>
        <nav aria-label={text.menuLabel}>
          <ul className="grid grid-cols-2 gap-x-6 gap-y-3 text-base font-semibold">
            {pages.map(([path, key]) => (
              <li key={key}>
                <Link href={`/${locale}${path}`} className="hover:underline" lang={englishOnly(locale, key)}>
                  {text[key]}
                </Link>
              </li>
            ))}
          </ul>
        </nav>
        <div className="space-y-5">
          {contacts.length > 0 && (
            <section>
              <h2 className="mb-3 text-lg font-bold">{text.contact}</h2>
              <ul className="space-y-2">
                {contacts.map(({ label, value, icon, href }) => (
                  <li key={label} className="flex items-start gap-3">
                    <Icon path={icon} outline />
                    <span className="sr-only">{label}: </span>
                    {href ? (
                      <a href={href} className="min-w-0 break-words hover:underline [overflow-wrap:anywhere]">
                        {value}
                      </a>
                    ) : (
                      <span className="whitespace-pre-line">{value}</span>
                    )}
                  </li>
                ))}
              </ul>
            </section>
          )}
          {social.length > 0 && (
            <section>
              <h2 className="mb-3 text-lg font-bold">{text.followUs}</h2>
              <ul className="flex flex-wrap gap-x-6 gap-y-3">
                {social.map(([name, url, icon]) => (
                  <li key={name}>
                    <a
                      href={url}
                      rel="noopener noreferrer"
                      target="_blank"
                      className="flex items-center gap-2 hover:underline"
                    >
                      <Icon path={icon.path} />
                      {name}
                    </a>
                  </li>
                ))}
              </ul>
            </section>
          )}
        </div>
      </Container>
      <div className="border-t border-white/20">
        <Container className="flex flex-wrap justify-between gap-3 py-4 text-sm">
          <p className="opacity-80">{text.footerNote}</p>
          <Link href={`/${locale}/privacy`} className="underline">
            {text.privacy}
          </Link>
        </Container>
      </div>
    </footer>
  );
}
