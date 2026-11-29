import Link from "next/link";

import { SignOutButton } from "@/components/portal/sign-out-button";
import { BrandMark } from "@/components/ui/brand-mark";
import { site } from "@/config/site";
import { Container } from "@/components/ui/container";
import { menuFor } from "@/config/menu";
import type { Me } from "@/types/api";

export function PortalShell({ me, title, children }: { me: Me; title: string; children: React.ReactNode }) {
  const menu = (
    <div className="space-y-4 text-sm">
      <ul className="space-y-1 font-medium">
        <li>
          <Link href="/portal" className="hover:text-brand">
            Home
          </Link>
        </li>
        <li>
          <Link href="/portal/notifications" className="hover:text-brand">
            Notifications
          </Link>
        </li>
        <li>
          <Link href="/portal/security" className="hover:text-brand">
            Password and security
          </Link>
        </li>
      </ul>
      {menuFor(me).map((section) => (
        <div key={section.group}>
          <p className="text-secondary text-xs font-semibold uppercase">{section.group}</p>
          <ul className="mt-1 space-y-1">
            {section.links.map((link) => (
              <li key={link.href}>
                <Link href={link.href} className="hover:text-brand">
                  {link.label}
                </Link>
              </li>
            ))}
          </ul>
        </div>
      ))}
    </div>
  );

  return (
    <>
      <header className="border-border bg-background border-b print:hidden">
        <div className="accent-band" aria-hidden="true" />
        <Container className="flex items-center justify-between gap-3 py-3">
          <Link href="/portal" aria-label={`${site.name}: officer portal home`}>
            <BrandMark sub="Officer portal" />
          </Link>
          <SignOutButton />
        </Container>
      </header>
      {me.membership_mode === "test" && (
        <p role="status" className="bg-brand-light text-brand-dark px-4 py-2 text-center text-sm font-medium">
          Membership register is in TEST mode. Enter made-up records only, never a real person.
        </p>
      )}
      <Container className="flex flex-col gap-6 py-6 md:flex-row">
        <nav aria-label="Portal" className="shrink-0 md:w-52 print:hidden">
          <details className="border-border bg-background rounded-md border p-3 md:hidden">
            <summary className="font-semibold">Menu</summary>
            <div className="mt-3">{menu}</div>
          </details>
          <div className="hidden md:block">{menu}</div>
        </nav>
        <main className="min-w-0 flex-1">
          <h1 className="text-2xl font-bold">{title}</h1>
          {children}
        </main>
      </Container>
    </>
  );
}
