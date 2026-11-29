"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useEffect, useRef } from "react";

/** A menu entry that opens a short list. Built on <details>, so it also works without scripts. */
export function MenuDropdown({ label, items }: { label: string; items: { href: string; label: string }[] }) {
  const menu = useRef<HTMLDetailsElement>(null);
  const path = usePathname();
  const close = () => menu.current?.removeAttribute("open");

  useEffect(close, [path]);
  useEffect(() => {
    function outside(event: PointerEvent) {
      if (!menu.current?.contains(event.target as Node)) close();
    }
    function escape(event: KeyboardEvent) {
      if (event.key !== "Escape" || !menu.current?.open) return;
      close();
      menu.current.querySelector("summary")?.focus();
    }
    document.addEventListener("pointerdown", outside);
    document.addEventListener("keydown", escape);
    return () => {
      document.removeEventListener("pointerdown", outside);
      document.removeEventListener("keydown", escape);
    };
  }, []);

  return (
    <details ref={menu} className="group">
      <summary className="flex cursor-pointer list-none items-center gap-1 border-b-4 border-transparent py-2 md:py-3 hover:border-white group-open:border-white [&::-webkit-details-marker]:hidden">
        {label}
        <span aria-hidden="true" className="text-xs group-open:rotate-180">
          ▾
        </span>
      </summary>
      <ul className="bg-background text-foreground border-brand absolute top-full left-0 z-20 w-64 border-t-4 py-1 shadow-xl">
        {items.map((item) => (
          <li key={item.href}>
            <Link
              href={item.href}
              onClick={close}
              aria-current={path === item.href ? "page" : undefined}
              className="hover:bg-surface aria-[current=page]:text-brand block px-4 py-3"
            >
              {item.label}
            </Link>
          </li>
        ))}
      </ul>
    </details>
  );
}
