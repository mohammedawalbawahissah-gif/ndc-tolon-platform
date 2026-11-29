import "@fontsource-variable/noto-sans/standard.css";
import "../globals.css";

import type { Metadata } from "next";

export const metadata: Metadata = {
  title: "Administrative portal",
  robots: { index: false, follow: false },
};

export default function PortalLayout({ children }: LayoutProps<"/portal">) {
  return (
    <html lang="en">
      <body className="bg-surface min-h-screen">{children}</body>
    </html>
  );
}
