import Link from "next/link";

import { PortalShell } from "@/components/portal/portal-shell";
import { Card } from "@/components/ui/card";
import { requireReadyOfficer } from "@/services/portal-data";
import { portalRead } from "@/services/portal-read";

export const dynamic = "force-dynamic";

export default async function PortalPage() {
  const me = await requireReadyOfficer();
  const name = [me.first_name, me.last_name].filter(Boolean).join(" ") || me.email || me.phone;
  const unread = (await portalRead<{ unread: number }>("notifications/unread/"))?.unread ?? 0;

  return (
    <PortalShell me={me} title="Administrative portal">
      <p className="mt-2">Signed in as {name}</p>
      <p className="mt-2 text-sm">
        <Link href="/portal/notifications" className="text-brand-dark underline">
          {unread === 0 ? "No new notifications" : `${unread} new notification${unread === 1 ? "" : "s"}`}
        </Link>
      </p>
      <Card title="Your access">
        {me.is_superuser && <p className="text-sm">Super administrator (emergency use only).</p>}
        {me.roles.length > 0 ? (
          <ul className="space-y-1 text-sm">
            {me.roles.map((role) => (
              <li key={`${role.code}-${role.unit}`}>
                {role.name}
                {role.unit ? `, ${role.unit}` : ""}
              </li>
            ))}
          </ul>
        ) : (
          !me.is_superuser && <p className="text-secondary text-sm">No role has been given yet.</p>
        )}
      </Card>
    </PortalShell>
  );
}
