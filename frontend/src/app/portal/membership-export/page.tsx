import { ExportForm } from "@/components/portal/export-form";
import { NoAccess } from "@/components/portal/no-access";
import { PortalShell } from "@/components/portal/portal-shell";
import { Card } from "@/components/ui/card";
import { holds } from "@/config/menu";
import { requireReadyOfficer } from "@/services/portal-data";
import { lookup } from "@/services/portal-read";

export const dynamic = "force-dynamic";

export default async function ExportPage() {
  const me = await requireReadyOfficer();
  const allowed = me.membership_mode !== "off" && holds(me, "membership.export_member");

  return (
    <PortalShell me={me} title="Export the membership register">
      {!allowed ? (
        <NoAccess />
      ) : (
        <Card>
          <p className="text-secondary mb-4 text-sm">
            The file holds sensitive personal data. Your name, the reason and the number of records are
            logged. Keep the file secure and delete it when you have finished.
          </p>
          <ExportForm branches={await lookup("branches")} />
        </Card>
      )}
    </PortalShell>
  );
}
