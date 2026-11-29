"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";

/** A menu link that shows which section the visitor is in. */
export function NavLink({ href, label, lang }: { href: string; label: string; lang?: string }) {
  const path = usePathname();
  const isHome = href.split("/").length === 2;
  const current = path === href || (!isHome && path.startsWith(`${href}/`));
  return (
    <Link
      href={href}
      lang={lang}
      aria-current={current ? "page" : undefined}
      className="aria-[current=page]:border-brand block border-b-4 border-transparent py-2 md:py-3 hover:border-white"
    >
      {label}
    </Link>
  );
}
