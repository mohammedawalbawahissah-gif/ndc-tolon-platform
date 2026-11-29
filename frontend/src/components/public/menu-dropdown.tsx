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
      <summary className="hover:text-brand flex cursor-pointer list-none items-center gap-1 [&::-webkit-details-marker]:hidden">
        {label}
        <span aria-hidden="true" className="text-xs group-open:rotate-180">
          ▾
        </span>
      </summary>
      <ul className="border-border bg-background absolute top-full left-0 z-20 mt-1 w-64 rounded-md border py-1 shadow-lg">
        {items.map((item) => (
          <li key={item.href}>
            <Link
              href={item.href}
              onClick={close}
              aria-current={path === item.href ? "page" : undefined}
              className="hover:bg-brand/10 aria-[current=page]:text-brand block px-4 py-2"
            >
              {item.label}
            </Link>
          </li>
        ))}
      </ul>
    </details>
  );
}
