import { GiveRoleForm } from "@/components/portal/give-role-form";
import { GrantList } from "@/components/portal/grant-list";
import { NoAccess } from "@/components/portal/no-access";
import { OfficerAccount } from "@/components/portal/officer-account";
import { PortalShell } from "@/components/portal/portal-shell";
import { Card } from "@/components/ui/card";
import { officerName, when } from "@/lib/format";
import {
  can,
  getOfficer,
  listAreas,
  listBranches,
  listGrantsFor,
  listRoles,
  requireReadyOfficer,
} from "@/services/portal-data";

export const dynamic = "force-dynamic";

export default async function OfficerPage({ params }: PageProps<"/portal/officers/[id]">) {
  const me = await requireReadyOfficer();
  if (!can(me, "accounts.view_user")) {
    return (
      <PortalShell me={me} title="Officer">
        <NoAccess />
      </PortalShell>
    );
  }

  const officer = await getOfficer((await params).id);
  const grants = can(me, "access.view_rolegrant") ? await listGrantsFor(officer) : null;
  const mayGive =
    can(me, "access.add_rolegrant") && officer.is_active && (officer.id !== me.id || me.is_superuser);
  const [roles, areas, branches] = mayGive
    ? await Promise.all([listRoles(), listAreas(), listBranches()])
    : [[], [], []];

  return (
    <PortalShell me={me} title={officerName(officer)}>
      <p className="text-secondary mt-2 text-sm">
        {officer.is_active ? "Active account" : "Deactivated account"}
        {officer.last_login ? ` · Last sign-in ${when(officer.last_login)}` : " · Never signed in"}
      </p>

      {grants && (
        <Card title="Roles">
          {grants.length > 0 ? <GrantList grants={grants} /> : <p className="text-secondary">No roles yet.</p>}
        </Card>
      )}

      {mayGive && (
        <Card title="Give a role">
          <GiveRoleForm
            officerId={officer.id}
            roles={roles}
            areas={areas.filter((area) => area.is_active)}
            branches={branches
              .filter((branch) => branch.is_active)
              .map((branch) => ({ id: branch.id, name: `${branch.name} (${branch.electoral_area_name})` }))}
          />
        </Card>
      )}

      {officer.can_manage ? (
        <OfficerAccount officer={officer} />
      ) : (
        <Card title="Account">
          <p className="break-all">{[officer.email, officer.phone].filter(Boolean).join(" · ")}</p>
          <p className="text-secondary mt-2 text-sm">
            You cannot change this account. Your own account and accounts with sensitive access are
            restricted.
          </p>
        </Card>
      )}
    </PortalShell>
  );
}
