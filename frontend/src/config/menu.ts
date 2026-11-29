import { GROUPS, resources } from "@/config/resources";
import type { Me } from "@/types/api";

export type MenuLink = { href: string; label: string };

export const holds = (me: Me, permission: string) => me.any_permissions.includes(permission);

export const modelPerm = (model: string, verb: string) => {
  const [app, name] = model.split(".");
  return `${app}.${verb}_${name}`;
};

/** Screens that are not generated from the resource list. */
const special: { group: string; href: string; label: string; permission: string }[] = [
  { group: "Oversight", href: "/portal/dashboard", label: "Summary figures",
    permission: "analytics.view_pageview" },
  { group: "Membership", href: "/portal/membership-export", label: "Export register",
    permission: "membership.export_member" },
  { group: "Organisation", href: "/portal/officers", label: "Officers", permission: "accounts.view_user" },
  {
    group: "Organisation",
    href: "/portal/approvals",
    label: "Role approvals",
    permission: "access.approve_sensitive_grant",
  },
];

export function menuFor(me: Me): { group: string; links: MenuLink[] }[] {
  const off = me.membership_mode === "off";
  return GROUPS.filter((group) => !(off && group === "Membership")).map((group) => ({
    group,
    links: [
      ...Object.entries(resources)
        .filter(([, r]) => r.group === group && !r.hidden && holds(me, modelPerm(r.model, "view")))
        .map(([slug, r]) => ({ href: `/portal/${slug}`, label: r.title })),
      ...special.filter((s) => s.group === group && holds(me, s.permission)),
    ],
  })).filter((section) => section.links.length > 0);
}
