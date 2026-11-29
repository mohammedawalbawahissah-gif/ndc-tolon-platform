import { existsSync, readdirSync } from "node:fs";
import { join } from "node:path";

import type { NextConfig } from "next";

const backendUrl = process.env.BACKEND_URL ?? "http://127.0.0.1:8000";

// The official party logo, if the client's file has been placed in public/brand/.
const logo = ["svg", "png", "webp", "jpg"]
  .map((type) => `/brand/logo.${type}`)
  .find((path) => existsSync(join(__dirname, "public", path)));

// Home page slideshow pictures: whatever is in public/images/hero/.
const heroFolder = join(__dirname, "public", "images", "hero");
const heroPhotos = existsSync(heroFolder)
  ? readdirSync(heroFolder)
      .filter((name) => /\.(jpe?g|png|webp)$/i.test(name))
      .sort()
      .map((name) => `/images/hero/${encodeURIComponent(name)}`)
  : [];

const nextConfig: NextConfig = {
  env: { NEXT_PUBLIC_PARTY_LOGO: logo ?? "", NEXT_PUBLIC_HERO_PHOTOS: heroPhotos.join("|") },
  // Django URLs end in a slash; stop Next.js from stripping it.
  skipTrailingSlashRedirect: true,
  poweredByHeader: false,
  async redirects() {
    return [{ source: "/", destination: "/en", permanent: false }];
  },
  // The browser sees one origin, so session and CSRF cookies work without CORS.
  async rewrites() {
    return [
      { source: "/api/:path*/", destination: `${backendUrl}/api/:path*/` },
      { source: "/api/:path*", destination: `${backendUrl}/api/:path*` },
    ];
  },
  async headers() {
    return [
      {
        source: "/portal/:path*",
        headers: [{ key: "X-Robots-Tag", value: "noindex, nofollow" }],
      },
    ];
  },
};

export default nextConfig;
