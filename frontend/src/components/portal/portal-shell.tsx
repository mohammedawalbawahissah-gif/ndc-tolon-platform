import Link from "next/link";

import { SignOutButton } from "@/components/portal/sign-out-button";
import { Container } from "@/components/ui/container";
import { can } from "@/services/portal-data";
import type { Me } from "@/types/api";

export function PortalShell({ me, title, children }: { me: Me; title: string; children: React.ReactNode }) {
  const links = [
    { href: "/portal", label: "Home", show: true },
    { href: "/portal/officers", label: "Officers", show: can(me, "accounts.view_user") },
    { href: "/portal/approvals", label: "Approvals", show: can(me, "access.approve_sensitive_grant") },
    { href: "/portal/change-password", label: "Password", show: true },
  ];

  return (
    <>
      <header className="border-border bg-background border-b">
        <Container className="flex flex-wrap items-center justify-between gap-3 py-3">
          <nav aria-label="Portal">
            <ul className="flex flex-wrap gap-4 text-sm font-medium">
              {links
                .filter((link) => link.show)
                .map((link) => (
                  <li key={link.href}>
                    <Link href={link.href} className="hover:text-brand">
                      {link.label}
                    </Link>
                  </li>
                ))}
            </ul>
          </nav>
          <SignOutButton />
        </Container>
      </header>
      <main>
        <Container className="py-8">
          <h1 className="text-3xl font-bold">{title}</h1>
          {children}
        </Container>
      </main>
    </>
  );
}
