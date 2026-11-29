import { GrantList } from "@/components/portal/grant-list";
import { NoAccess } from "@/components/portal/no-access";
import { PortalShell } from "@/components/portal/portal-shell";
import { Card } from "@/components/ui/card";
import { can, listPendingGrants, requireReadyOfficer } from "@/services/portal-data";

export const dynamic = "force-dynamic";

export default async function ApprovalsPage() {
  const me = await requireReadyOfficer();
  if (!can(me, "access.approve_sensitive_grant")) {
    return (
      <PortalShell me={me} title="Approvals">
        <NoAccess />
      </PortalShell>
    );
  }
  const grants = await listPendingGrants();

  return (
    <PortalShell me={me} title="Approvals">
      <Card>
        {grants.length > 0 ? (
          <GrantList grants={grants} showOfficer />
        ) : (
          <p className="text-secondary">Nothing is waiting for approval.</p>
        )}
      </Card>
    </PortalShell>
  );
}
