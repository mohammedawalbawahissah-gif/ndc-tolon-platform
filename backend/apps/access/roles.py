"""Starting roles. Proposed titles: confirm them against official party documents.

Permissions for later modules are added to these roles as the modules arrive.
"""

from apps.organization.models import Level

VIEW_UNITS = ["organization.view_electoralarea", "organization.view_branch"]
VIEW_ORG = [*VIEW_UNITS, "organization.view_constituency", "organization.view_position"]
MANAGE_ORG = [
    f"organization.{verb}_{model}"
    for verb in ("add", "change")
    for model in ("constituency", "electoralarea", "branch", "position")
]

# code: (name, level, is_sensitive, permissions)
ROLES = {
    "it_admin": (
        "IT Administrator",
        Level.CONSTITUENCY,
        True,
        [
            *VIEW_ORG,
            *MANAGE_ORG,
            "accounts.view_user",
            "accounts.add_user",
            "accounts.change_user",
            "access.view_rolegrant",
            "access.add_rolegrant",
            "access.revoke_rolegrant",
        ],
    ),
    "constituency_secretary": (
        "Constituency Secretary",
        Level.CONSTITUENCY,
        True,
        [
            *VIEW_ORG,
            "accounts.view_user",
            "access.view_rolegrant",
            "access.approve_sensitive_grant",
            "access.revoke_rolegrant",
            "audit.view_auditevent",
        ],
    ),
    "membership_admin": ("Membership Administrator", Level.CONSTITUENCY, True, VIEW_ORG),
    "communications_officer": ("Communications Officer", Level.CONSTITUENCY, False, VIEW_ORG),
    "website_editor": ("Website Editor", Level.CONSTITUENCY, False, VIEW_ORG),
    "constituency_executive": ("Constituency Executive", Level.CONSTITUENCY, False, VIEW_ORG),
    "area_executive": ("Electoral Area Executive", Level.ELECTORAL_AREA, False, VIEW_UNITS),
    "branch_executive": ("Branch Executive", Level.BRANCH, False, ["organization.view_branch"]),
}
