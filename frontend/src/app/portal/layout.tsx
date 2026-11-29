import "@fontsource-variable/noto-sans/standard.css";
import "../globals.css";

import type { Metadata } from "next";

import { site } from "@/config/site";

export const metadata: Metadata = {
  icons: { icon: site.partyLogo || "/brand/tab.svg" },
  title: { default: `Officer portal | ${site.name}`, template: `%s | ${site.name}` },
  robots: { index: false, follow: false },
};

export default function PortalLayout({ children }: LayoutProps<"/portal">) {
  return (
    <html lang="en">
      <body className="bg-surface min-h-screen">{children}</body>
    </html>
  );
}
