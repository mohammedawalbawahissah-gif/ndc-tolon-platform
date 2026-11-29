import Link from "next/link";
import { redirect } from "next/navigation";

import { SignOutButton } from "@/components/portal/sign-out-button";
import { Container } from "@/components/ui/container";
import { requireOfficer } from "@/services/session";

export const dynamic = "force-dynamic";

export default async function PortalPage() {
  const me = await requireOfficer();
  if (me.must_change_password) redirect("/portal/change-password");
  const name = [me.first_name, me.last_name].filter(Boolean).join(" ") || me.email || me.phone;

  return (
    <main>
      <Container className="py-12">
        <h1 className="text-3xl font-bold">Administrative portal</h1>
        <p className="mt-2">Signed in as {name}</p>

        <section className="border-border bg-background mt-6 max-w-xl rounded-lg border p-5">
          <h2 className="font-semibold">Your access</h2>
          {me.is_superuser && <p className="mt-2 text-sm">Super administrator (emergency use only).</p>}
          {me.roles.length > 0 ? (
            <ul className="mt-2 space-y-1 text-sm">
              {me.roles.map((role) => (
                <li key={`${role.code}-${role.unit}`}>
                  {role.name}
                  {role.unit ? `, ${role.unit}` : ""}
                </li>
              ))}
            </ul>
          ) : (
            !me.is_superuser && <p className="text-secondary mt-2 text-sm">No role has been given yet.</p>
          )}
        </section>

        <div className="mt-6 flex flex-wrap items-center gap-4">
          <Link href="/portal/change-password" className="text-info text-sm underline">
            Change password
          </Link>
          <SignOutButton />
        </div>
      </Container>
    </main>
  );
}
