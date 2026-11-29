import Link from "next/link";

import { PartyLogo } from "@/components/ui/brand-mark";
import { Container } from "@/components/ui/container";
import { site } from "@/config/site";
import type { Locale } from "@/i18n/config";
import type { Dictionary } from "@/i18n/en";
import type { SiteInfo } from "@/services/public";

export function Footer({ locale, text, info }: { locale: Locale; text: Dictionary; info: SiteInfo | null }) {
  const social = info
    ? [
        ["Facebook", info.facebook_url],
        ["X", info.x_url],
        ["Instagram", info.instagram_url],
        ["TikTok", info.tiktok_url],
        ["YouTube", info.youtube_url],
        ["WhatsApp", info.whatsapp_url],
      ].filter(([, url]) => url.startsWith("https://"))
    : [];
  return (
    // Light, so that the black parts of the logo stay visible.
    <footer className="bg-surface text-foreground mt-auto">
      <div className="weave-band" aria-hidden="true" />
      <Container className="space-y-3 py-10 text-sm">
        <PartyLogo className="h-24 w-24" />
        <p className="max-w-md text-2xl font-black [font-stretch:68%]">{site.name}</p>
        <p className="text-base font-semibold">{text.heroTitle}</p>
        {info && <p className="opacity-80">{[info.phone, info.email].filter(Boolean).join(" · ")}</p>}
        {social.length > 0 && (
          <ul className="flex flex-wrap gap-4" aria-label={text.followUs}>
            {social.map(([name, url]) => (
              <li key={name}>
                <a href={url} rel="noopener noreferrer" target="_blank" className="underline">
                  {name}
                </a>
              </li>
            ))}
          </ul>
        )}
        <p>
          <Link href={`/${locale}/privacy`} className="underline">
            {text.privacy}
          </Link>
        </p>
        <p className="opacity-80">{text.footerNote}</p>
      </Container>
    </footer>
  );
}
