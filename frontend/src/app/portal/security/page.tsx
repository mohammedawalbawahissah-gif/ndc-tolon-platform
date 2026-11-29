import Link from "next/link";
import { redirect } from "next/navigation";

import { PortalShell } from "@/components/portal/portal-shell";
import { TwoFactorPanel } from "@/components/portal/two-factor";
import { requireOfficer } from "@/services/session";
import { portalRead } from "@/services/portal-read";
import type { components } from "@/types/schema";

export const dynamic = "force-dynamic";

export default async function SecurityPage() {
  const me = await requireOfficer();
  if (me.must_change_password) redirect("/portal/change-password");
  const state = await portalRead<components["schemas"]["TwoFactorState"]>("auth/2fa/");

  return (
    <PortalShell me={me} title="Password and security">
      <p className="mt-3 text-sm">
        <Link href="/portal/change-password" className="text-brand-dark underline">
          Change your password
        </Link>
      </p>
      {state && (
        <TwoFactorPanel enabled={state.enabled} required={state.required}
          codesLeft={state.recovery_codes_left} />
      )}
    </PortalShell>
  );
}
