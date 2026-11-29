export const site = {
  name: "National Democratic Congress Tolon Constituency",
  shortName: "NDC Tolon Constituency",
  /** Set at build time from public/brand/logo.(svg|png|webp|jpg). See docs/brand.md. */
  partyLogo: process.env.NEXT_PUBLIC_PARTY_LOGO ?? "",
  /** Home page photograph in public/. Empty shows the woven pattern. Source: see docs/brand.md. */
  heroPhoto: "/images/hero.jpg",
} as const;
