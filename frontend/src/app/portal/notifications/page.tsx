import { NotificationList } from "@/components/portal/notification-list";
import { PortalShell } from "@/components/portal/portal-shell";
import { requireReadyOfficer } from "@/services/portal-data";
import { listRows } from "@/services/portal-read";

export const dynamic = "force-dynamic";

export default async function NotificationsPage() {
  const me = await requireReadyOfficer();
  const data = await listRows("notifications", { page_size: "50" });
  return (
    <PortalShell me={me} title="Notifications">
      <NotificationList rows={data?.results ?? []} />
    </PortalShell>
  );
}
