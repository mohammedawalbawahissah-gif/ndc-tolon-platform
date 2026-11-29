"use client";

import { usePathname } from "next/navigation";
import { useEffect } from "react";

const SECTIONS = ["about", "leadership", "news", "events", "structure", "media", "contact", "privacy"];

/** Counts a page load by section. Sends no identifier and sets no cookie. */
export function PageCounter() {
  const pathname = usePathname();

  useEffect(() => {
    const [, language, first, second] = pathname.split("/");
    let section = !first ? "home" : first;
    if (second && first === "news") section = "article";
    if (second && first === "events") section = "event";
    if (section !== "home" && section !== "article" && section !== "event" && !SECTIONS.includes(section)) return;
    fetch("/api/v1/public/page-view/", {
      method: "POST",
      credentials: "omit",
      keepalive: true,
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ section, language }),
    }).catch(() => undefined); // counting must never disturb the visitor
  }, [pathname]);

  return null;
}
