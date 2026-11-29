import { NewOfficerForm } from "@/components/portal/new-officer-form";
import { NoAccess } from "@/components/portal/no-access";
import { PortalShell } from "@/components/portal/portal-shell";
import { can, requireReadyOfficer } from "@/services/portal-data";

export const dynamic = "force-dynamic";

export default async function NewOfficerPage() {
  const me = await requireReadyOfficer();

  return (
    <PortalShell me={me} title="Add officer">
      {can(me, "accounts.add_user") ? <NewOfficerForm /> : <NoAccess />}
    </PortalShell>
  );
}
