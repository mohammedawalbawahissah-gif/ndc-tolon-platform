import Image from "next/image";

import { site } from "@/config/site";

/** The official umbrella logo, when its file is present, beside the constituency's name. */
export function PartyLogo({ className }: { className: string }) {
  if (!site.partyLogo) return null;
  // The party's own file, shown as supplied: never redrawn, recoloured or cropped.
  // Next.js sends a copy sized for the screen, so a large file does not slow every page.
  return (
    <Image
      src={site.partyLogo}
      alt="NDC party logo"
      width={160}
      height={160}
      unoptimized={site.partyLogo.endsWith(".svg")}
      className={`object-contain ${className}`}
    />
  );
}

/** The logo and the website's name, set on two lines. `sub` adds a smaller third line. */
export function BrandMark({ sub }: { sub?: string }) {
  return (
    <span className="flex items-center gap-3">
      <PartyLogo className="h-14 w-auto max-w-24 shrink-0" />
      <span className="flex flex-col leading-tight">
        <span className="text-xl font-black [font-stretch:68%] sm:text-2xl">
          <span className="block">National Democratic Congress</span>
          <span className="text-brand-dark block">Tolon Constituency</span>
        </span>
        {sub && <span className="text-secondary mt-0.5 text-xs font-semibold">{sub}</span>}
      </span>
    </span>
  );
}
