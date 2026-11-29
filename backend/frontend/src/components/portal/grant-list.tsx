"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";

import { Badge } from "@/components/ui/badge";
import { ConfirmButton } from "@/components/ui/confirm-button";
import { when } from "@/lib/format";
import { actOnGrant } from "@/services/officers";
import type { RoleGrant } from "@/types/api";

const statusLabels = {
  pending: { text: "Waiting for approval", tone: "attention" },
  active: { text: "Active", tone: "good" },
  rejected: { text: "Rejected", tone: "neutral" },
  revoked: { text: "Removed", tone: "neutral" },
} as const;

/** One officer's roles, or (with showOfficer) the approval queue. */
export function GrantList({ grants, showOfficer = false }: { grants: RoleGrant[]; showOfficer?: boolean }) {
  const router = useRouter();

  const run = (id: string, verb: "approve" | "reject" | "revoke") => async () => {
    await actOnGrant(id, verb);
    router.refresh();
  };

  return (
    <ul className="divide-border divide-y">
      {grants.map((grant) => {
        const status = statusLabels[grant.status as keyof typeof statusLabels];
        return (
          <li key={grant.id} className="py-3 first:pt-0 last:pb-0">
            {showOfficer && (
              <p className="text-sm">
                <Link href={`/portal/officers/${grant.user}`} className="text-brand-dark font-semibold underline">
                  {grant.user_name}
                </Link>{" "}
                <span className="text-secondary break-all">{grant.user_identifier}</span>
              </p>
            )}
            <p className="flex flex-wrap items-center gap-2">
              <span className="font-medium">
                {grant.role_name}
                {grant.unit_name ? `, ${grant.unit_name}` : ""}
              </span>
              <Badge tone={status.tone}>{status.text}</Badge>
              {grant.is_sensitive && <Badge>Sensitive</Badge>}
            </p>
            <p className="text-secondary text-sm">
              Requested {when(grant.starts_at ?? "")}
              {grant.requested_by_name ? ` by ${grant.requested_by_name}` : ""}
            </p>
            {(grant.can_decide || grant.can_revoke) && (
              <div className="mt-2 flex flex-wrap gap-2">
                {grant.can_decide && (
                  <>
                    <ConfirmButton
                      label="Approve"
                      question="Have you confirmed who this person is?"
                      action={run(grant.id, "approve")}
                    />
                    <ConfirmButton label="Reject" question="Refuse this request?" action={run(grant.id, "reject")} />
                  </>
                )}
                {grant.can_revoke && !(showOfficer && grant.can_decide) && (
                  <ConfirmButton label="Remove" question="Remove this role?" action={run(grant.id, "revoke")} />
                )}
              </div>
            )}
          </li>
        );
      })}
    </ul>
  );
}
