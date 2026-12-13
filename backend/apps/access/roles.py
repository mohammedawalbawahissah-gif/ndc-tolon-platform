"""Starting roles. Proposed titles: confirm them against official party documents.

Principle: each role holds the least it needs. In particular the IT
Administrator manages accounts and structure but cannot open membership
records or the activity log.
"""

from apps.organization.models import Level


def perms(app: str, model: str, *verbs: str) -> list[str]:
    return [f"{app}.{verb}_{model}" for verb in verbs]


def unique(*groups) -> list[str]:
    return sorted({perm for group in groups for perm in group})


VIEW_UNITS = ["organization.view_electoralarea", "organization.view_branch"]
VIEW_ORG = [*VIEW_UNITS, "organization.view_constituency", "organization.view_position"]
MANAGE_ORG = [
    f"organization.{verb}_{model}"
    for verb in ("add", "change")
    for model in ("constituency", "electoralarea", "branch", "position")
]

# --- website content -------------------------------------------------------
CONTENT = {
    "publication": "publications",
    "category": "publications",
    "sitepage": "publications",
    "siteprofile": "publications",
    "leaderprofile": "leadership",
    "leaderassignment": "leadership",
    "mediaasset": "media_library",
    "album": "media_library",
    "event": "events",
}


def content(*verbs: str, only: tuple = ()) -> list[str]:
    return [
        p for model, app in CONTENT.items() if not only or model in only for p in perms(app, model, *verbs)
    ]


DRAFTING = unique(
    content("view"),
    content(
        "add",
        "change",
        only=(
            "publication",
            "category",
            "sitepage",
            "mediaasset",
            "album",
            "leaderprofile",
            "leaderassignment",
        ),
    ),  # fmt: skip
    content("change", only=("siteprofile",)),
    ["leadership.delete_leaderassignment"],
)
APPROVING = ["publications.approve_publication", "leadership.approve_leaderprofile"]
ENQUIRIES = perms("contact", "enquiry", "view", "change")
REGISTRATIONS = perms("events", "eventregistration", "view", "delete")

# --- internal work -----------------------------------------------------------
READ_WORK = [
    *perms("reports", "activityreport", "view"),
    *perms("documents", "document", "view"),
    *perms("meetings", "meeting", "view"),
    *perms("tasks", "task", "view"),
    *perms("communications", "notice", "view"),
]
UNIT_RECORDS = [
    *perms("reports", "activityreport", "add", "change"),
    *perms("meetings", "meeting", "add", "change"),
    *perms("documents", "document", "add"),
]
MANAGE_WORK = [
    *perms("tasks", "task", "add", "change"),
    *perms("communications", "notice", "add", "change"),
    *perms("documents", "document", "add", "change"),
]
BASIC = [*perms("communications", "notice", "view"), *perms("tasks", "task", "view")]

# --- membership --------------------------------------------------------------
VIEW_MEMBERS = ["membership.view_member"]
REGISTER = [
    *perms("membership", "member", "view", "add", "change", "delete"),
    "membership.verify_member",
]
TOTALS = ["membership.view_membership_totals"]
DASHBOARD = ["analytics.view_pageview"]

# code: (name, level, is_sensitive, permissions)
ROLES = {
    "it_admin": (
        "IT Administrator",
        Level.CONSTITUENCY,
        True,
        unique(
            VIEW_ORG,
            MANAGE_ORG,
            content("view", "add", "change"),
            ["leadership.delete_leaderassignment"],
            BASIC,
            perms("accounts", "user", "view", "add", "change"),
            ["access.view_rolegrant", "access.add_rolegrant", "access.revoke_rolegrant"],
        ),
    ),
    "constituency_secretary": (
        "Constituency Secretary",
        Level.CONSTITUENCY,
        True,
        unique(
            VIEW_ORG,
            content("view"),
            content("add", "change", only=("publication",)),
            APPROVING,
            ENQUIRIES,
            READ_WORK,
            UNIT_RECORDS,
            MANAGE_WORK,
            ["reports.review_activityreport", "documents.view_restricted_document"],
            VIEW_MEMBERS,
            ["membership.verify_member"],
            TOTALS,
            DASHBOARD,
            [
                "accounts.view_user",
                "access.view_rolegrant",
                "access.approve_sensitive_grant",
                "access.revoke_rolegrant",
                "audit.view_auditevent",
            ],
        ),
    ),
    "membership_admin": (
        "Membership Administrator",
        Level.CONSTITUENCY,
        True,
        unique(VIEW_ORG, BASIC, REGISTER, TOTALS, DASHBOARD),
    ),
    # Held in addition to another role, and only by those who must produce lists.
    "membership_exporter": (
        "Membership Export",
        Level.CONSTITUENCY,
        True,
        unique(VIEW_ORG, VIEW_MEMBERS, ["membership.export_member"]),
    ),
    "communications_officer": (
        "Communications Officer",
        Level.CONSTITUENCY,
        False,
        unique(
            VIEW_ORG,
            DRAFTING,
            content("add", "change", only=("event",)),
            ["media_library.delete_mediaasset"],
            ["events.publish_event", "media_library.publish_mediaasset"],
            ENQUIRIES,
            REGISTRATIONS,
            READ_WORK,
            UNIT_RECORDS,
            MANAGE_WORK,
            DASHBOARD,
        ),
    ),
    "website_editor": ("Website Editor", Level.CONSTITUENCY, False, unique(VIEW_ORG, DRAFTING, BASIC)),
    "constituency_executive": (
        "Constituency Executive",
        Level.CONSTITUENCY,
        False,
        unique(VIEW_ORG, content("view"), READ_WORK, TOTALS, DASHBOARD),
    ),
    "area_executive": (
        "Electoral Area Executive",
        Level.ELECTORAL_AREA,
        False,
        unique(
            VIEW_UNITS,
            READ_WORK,
            UNIT_RECORDS,
            perms("tasks", "task", "add", "change"),
            perms("communications", "notice", "add", "change"),
        ),
    ),
    "branch_executive": (
        "Branch Executive",
        Level.BRANCH,
        False,
        unique(["organization.view_branch"], READ_WORK, UNIT_RECORDS),
    ),
    # Membership records are given separately, and approved, so that an ordinary
    # role can never be used to reach them.
    "area_membership": (
        "Electoral Area Membership Access",
        Level.ELECTORAL_AREA,
        True,
        unique(VIEW_UNITS, VIEW_MEMBERS),
    ),
    "branch_membership": (
        "Branch Membership Access",
        Level.BRANCH,
        True,
        unique(["organization.view_branch"], VIEW_MEMBERS),
    ),
}
