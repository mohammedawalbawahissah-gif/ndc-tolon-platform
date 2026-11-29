export const site = {
  name: "National Democratic Congress Tolon Constituency",
  shortName: "NDC Tolon Constituency",
  /** Set at build time from public/brand/logo.(svg|png|webp|jpg). See docs/brand.md. */
  partyLogo: process.env.NEXT_PUBLIC_PARTY_LOGO ?? "",
  /** Every picture in public/images/hero/, in file-name order. See docs/brand.md. */
  heroPhotos: (process.env.NEXT_PUBLIC_HERO_PHOTOS ?? "").split("|").filter(Boolean),
} as const;
