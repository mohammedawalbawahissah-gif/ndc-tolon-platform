/* What each portal screen shows. This only describes the form: Django decides
   who may see, save or act on anything. */

export type Option = { value: string; label: string };

export type Field = {
  name: string;
  label: string;
  kind?: "text" | "textarea" | "number" | "date" | "datetime" | "checkbox" | "select" | "lookup" | "file";
  options?: Option[];
  lookup?: string;
  required?: boolean;
  hint?: string;
  /** Can be set only while creating. */
  fixed?: boolean;
  /** Offered only after the record exists. */
  editOnly?: boolean;
  /** Asked only while creating, and not shown again. */
  createOnly?: boolean;
};

export type Column = { key: string; label: string; format?: "datetime" | "date" | "bool" };

export type Resource = {
  api: string;
  title: string;
  singular: string;
  /** Django "app.model", used to decide which buttons to show. */
  model: string;
  group: string;
  description?: string;
  titleKey: string;
  columns: Column[];
  fields: Field[];
  search?: boolean;
  filters?: { name: string; label: string; options: Option[] }[];
  noCreate?: boolean;
  noEdit?: boolean;
  deletable?: boolean;
  translations?: { name: string; label: string; long?: boolean; required?: boolean }[];
  /** Related lists shown on a record: other resource and the field that points back. */
  children?: { resource: string; by: string; title: string }[];
  /** Hidden from the menu (reached from a parent record). */
  hidden?: boolean;
  /** Link to a protected file belonging to the record. */
  download?: { field: string; label: string };
};

export const choices = (...pairs: [string, string][]): Option[] =>
  pairs.map(([value, label]) => ({ value, label }));

const LEVELS = choices(
  ["constituency", "Constituency"],
  ["electoral_area", "Electoral Area"],
  ["branch", "Branch"],
);
const PUBLISH = choices(["draft", "Not published"], ["published", "Published"]);
const PUBLICATION_TYPES = choices(
  ["news", "News"],
  ["statement", "Statement"],
  ["press_release", "Press release"],
  ["announcement", "Announcement"],
);
const ENQUIRY_STATUS = choices(
  ["new", "New"],
  ["in_progress", "In progress"],
  ["resolved", "Resolved"],
  ["spam", "Spam"],
);

const unitFields: Field[] = [
  { name: "name", label: "Name", required: true },
  { name: "code", label: "Code", hint: "Leave empty if there is no official code." },
  { name: "slug", label: "Web address name", required: true, hint: "Small letters, numbers and hyphens." },
  { name: "is_active", label: "Active", kind: "checkbox" },
  { name: "latitude", label: "Latitude", hint: "Only from a verified source." },
  { name: "longitude", label: "Longitude" },
  { name: "coordinates_verified", label: "Location has been verified", kind: "checkbox" },
];

const REPORT_STATUS = choices(
  ["draft", "Draft"],
  ["submitted", "Submitted"],
  ["under_review", "Under review"],
  ["revision_required", "Revision required"],
  ["approved", "Approved"],
);
const TASK_STATUS = choices(
  ["open", "To do"],
  ["in_progress", "In progress"],
  ["done", "Done"],
  ["cancelled", "Cancelled"],
);
const VERIFICATION = choices(
  ["pending", "Waiting for verification"],
  ["verified", "Verified"],
  ["rejected", "Rejected"],
);
const ACTIVITY = choices(["active", "Active"], ["inactive", "Inactive"]);

const UNIT_HINT = "Leave both empty for the whole constituency.";
const unitChoice: Field[] = [
  { name: "electoral_area", label: "Electoral Area", kind: "lookup", lookup: "areas", hint: UNIT_HINT },
  { name: "branch", label: "Branch", kind: "lookup", lookup: "branches" },
];

export const resources: Record<string, Resource> = {
  reports: {
    api: "work/reports",
    title: "Monthly reports",
    singular: "report",
    model: "reports.activityreport",
    group: "Work",
    description: "Save your report as a draft, then submit it. It cannot be changed while under review.",
    titleKey: "title",
    search: true,
    filters: [{ name: "status", label: "Status", options: REPORT_STATUS }],
    columns: [
      { key: "unit_name", label: "Unit" },
      { key: "month", label: "Month" },
      { key: "status_name", label: "Status" },
    ],
    fields: [
      { name: "branch", label: "Branch", kind: "lookup", lookup: "branches", hint: "For a Branch report." },
      {
        name: "electoral_area",
        label: "Electoral Area",
        kind: "lookup",
        lookup: "areas",
        hint: "For an Electoral Area report only.",
      },
      { name: "period", label: "Month reported on (any day in it)", kind: "date", required: true },
      { name: "title", label: "Title", required: true },
      { name: "activities", label: "Activities carried out", kind: "textarea", required: true },
      { name: "challenges", label: "Challenges", kind: "textarea" },
      { name: "plans", label: "Plans for next month", kind: "textarea" },
      { name: "attendance", label: "Total attendance at meetings", kind: "number" },
    ],
  },
  tasks: {
    api: "work/tasks",
    title: "Tasks",
    singular: "task",
    model: "tasks.task",
    group: "Work",
    titleKey: "title",
    search: true,
    filters: [{ name: "status", label: "Status", options: TASK_STATUS }],
    columns: [
      { key: "assignee_name", label: "Assigned to" },
      { key: "due_date", label: "Due", format: "date" },
      { key: "status_name", label: "Status" },
      { key: "priority_name", label: "Priority" },
    ],
    fields: [
      { name: "title", label: "Task", required: true },
      { name: "description", label: "Details", kind: "textarea" },
      { name: "assignee", label: "Assign to", kind: "lookup", lookup: "officers", required: true },
      { name: "due_date", label: "Due date", kind: "date" },
      {
        name: "priority",
        label: "Priority",
        kind: "select",
        options: choices(["low", "Low"], ["normal", "Normal"], ["high", "High"]),
        required: true,
      },
      ...unitChoice,
    ],
  },
  meetings: {
    api: "work/meetings",
    title: "Meetings",
    singular: "meeting",
    model: "meetings.meeting",
    group: "Work",
    titleKey: "title",
    search: true,
    columns: [
      { key: "starts_at", label: "When", format: "datetime" },
      { key: "unit_name", label: "Unit" },
      { key: "status_name", label: "Status" },
    ],
    fields: [
      { name: "title", label: "Title", required: true },
      { name: "starts_at", label: "Date and time", kind: "datetime", required: true },
      { name: "venue", label: "Venue", required: true },
      ...unitChoice,
      { name: "agenda", label: "Agenda", kind: "textarea" },
      { name: "minutes", label: "Minutes", kind: "textarea", editOnly: true },
      { name: "attendance_count", label: "Number present", kind: "number", editOnly: true },
    ],
  },
  documents: {
    api: "work/documents",
    title: "Documents",
    singular: "document",
    model: "documents.document",
    group: "Work",
    description: "PDF, Word, Excel, JPEG or PNG, up to 10 MB. Do not upload membership lists here.",
    titleKey: "title",
    search: true,
    columns: [
      { key: "category_name", label: "Category" },
      { key: "unit_name", label: "Unit" },
      { key: "confidentiality_name", label: "Access" },
    ],
    fields: [
      { name: "title", label: "Title", required: true },
      {
        name: "category",
        label: "Category",
        kind: "select",
        required: true,
        options: choices(
          ["minutes", "Minutes"],
          ["report", "Report"],
          ["letter", "Letter"],
          ["policy", "Rules and guidelines"],
          ["plan", "Plan"],
          ["other", "Other"],
        ),
      },
      {
        name: "confidentiality",
        label: "Access",
        kind: "select",
        required: true,
        options: choices(["internal", "Internal"], ["restricted", "Restricted"]),
      },
      ...unitChoice,
      { name: "file", label: "File", kind: "file", fixed: true },
    ],
  },
  notices: {
    api: "work/notices",
    title: "Notices",
    singular: "notice",
    model: "communications.notice",
    group: "Work",
    description: "Messages to officers inside the portal. Nothing is sent by SMS or email.",
    titleKey: "title",
    columns: [
      { key: "unit_name", label: "To" },
      { key: "state", label: "State" },
      { key: "sent_at", label: "Sent", format: "datetime" },
    ],
    fields: [
      { name: "title", label: "Title", required: true },
      { name: "body", label: "Message", kind: "textarea", required: true },
      ...unitChoice,
    ],
  },
  members: {
    api: "membership/members",
    title: "Membership register",
    singular: "member",
    model: "membership.member",
    group: "Membership",
    description:
      "Highly sensitive personal data. Open a record only when you need it: each opening is logged.",
    titleKey: "name",
    search: true,
    filters: [
      { name: "verification", label: "Verification", options: VERIFICATION },
      { name: "activity", label: "Status", options: ACTIVITY },
    ],
    columns: [
      { key: "reference", label: "Reference" },
      { key: "branch_name", label: "Branch" },
      { key: "verification_name", label: "Verification" },
      { key: "activity_name", label: "Status" },
    ],
    fields: [
      { name: "first_name", label: "First name", required: true },
      { name: "other_names", label: "Other names" },
      { name: "last_name", label: "Last name", required: true },
      {
        name: "sex",
        label: "Sex",
        kind: "select",
        required: true,
        options: choices(["female", "Female"], ["male", "Male"]),
      },
      { name: "birth_year", label: "Year of birth", kind: "number", required: true },
      { name: "phone", label: "Phone number" },
      { name: "party_card_number", label: "Party card number", hint: "If the person has one." },
      { name: "branch", label: "Branch", kind: "lookup", lookup: "branches", required: true },
      { name: "date_joined", label: "Date joined", kind: "date" },
      {
        name: "consent_method",
        label: "How consent was given",
        kind: "select",
        required: true,
        createOnly: true,
        options: choices(["paper", "Signed paper form"], ["in_person", "Agreed in person"]),
      },
      { name: "consent_date", label: "Date of consent", kind: "date", required: true, createOnly: true },
      {
        name: "notice_version",
        label: "Version of the privacy notice shown",
        required: true,
        createOnly: true,
      },
    ],
  },
  publications: {
    api: "content/publications",
    title: "News and statements",
    singular: "publication",
    model: "publications.publication",
    group: "Website",
    description:
      "Write the English wording, send it for review, then an approver publishes it. " +
      "When a writer changes published wording it comes off the website until it is approved again; " +
      "an approver's changes stay on the website.",
    titleKey: "title",
    search: true,
    filters: [
      { name: "type", label: "Type", options: PUBLICATION_TYPES },
      {
        name: "status",
        label: "Status",
        options: choices(
          ["draft", "Not published"],
          ["published", "Published"],
          ["withdrawn", "Withdrawn"],
        ),
      },
    ],
    columns: [
      { key: "type_name", label: "Type" },
      { key: "status_name", label: "Status" },
      { key: "publish_at", label: "Publish date", format: "datetime" },
    ],
    fields: [
      { name: "type", label: "Type", kind: "select", options: PUBLICATION_TYPES, required: true },
      { name: "title", label: "Working title", required: true, hint: "Used in the portal only." },
      { name: "category", label: "Category", kind: "lookup", lookup: "categories" },
      { name: "cover", label: "Cover photo", kind: "lookup", lookup: "photos" },
      {
        name: "publish_at",
        label: "Publish date",
        kind: "datetime",
        hint: "The date shown on the item. It appears on the website as soon as it is published.",
      },
      {
        name: "banner_until",
        label: "Show as a banner until",
        kind: "datetime",
        hint: "Announcements only.",
      },
    ],
    translations: [
      { name: "title", label: "Title", required: true },
      { name: "summary", label: "Summary" },
      { name: "body", label: "Text", long: true, required: true },
    ],
  },
  categories: {
    api: "content/categories",
    title: "News categories",
    singular: "category",
    model: "publications.category",
    group: "Website",
    titleKey: "name",
    columns: [{ key: "name_dag", label: "Dagbani name" }],
    fields: [
      { name: "name", label: "Name", required: true },
      { name: "name_dag", label: "Name in Dagbani", hint: "Only wording reviewed by the team." },
    ],
  },
  pages: {
    api: "content/pages",
    title: "Website pages",
    singular: "page",
    model: "publications.sitepage",
    group: "Website",
    description: "Enter only wording supplied and approved by the constituency.",
    titleKey: "title",
    noCreate: true,
    noEdit: true,
    columns: [],
    fields: [],
    translations: [
      { name: "title", label: "Heading", required: true },
      { name: "body", label: "Text", long: true, required: true },
    ],
  },
  "contact-details": {
    api: "content/site-profile",
    title: "Public contact details",
    singular: "record",
    model: "publications.siteprofile",
    group: "Website",
    titleKey: "title",
    noCreate: true,
    columns: [
      { key: "phone", label: "Phone" },
      { key: "email", label: "Email" },
    ],
    fields: [
      { name: "phone", label: "Public phone number" },
      { name: "email", label: "Public email address" },
      { name: "office_address", label: "Office address" },
      { name: "office_hours", label: "Office hours" },
      { name: "facebook_url", label: "Facebook link" },
      { name: "x_url", label: "X (Twitter) link" },
      { name: "instagram_url", label: "Instagram link" },
      { name: "tiktok_url", label: "TikTok link" },
      { name: "youtube_url", label: "YouTube link" },
      { name: "whatsapp_url", label: "WhatsApp channel link" },
    ],
  },
  leaders: {
    api: "leadership/leaders",
    title: "Leadership profiles",
    singular: "profile",
    model: "leadership.leaderprofile",
    group: "Website",
    description: "Publish only people and details confirmed by the constituency, with their consent.",
    titleKey: "full_name",
    search: true,
    filters: [{ name: "status", label: "Status", options: PUBLISH }],
    columns: [{ key: "status_name", label: "Status" }],
    fields: [
      { name: "full_name", label: "Full name", required: true },
      {
        name: "photo",
        label: "Photo",
        kind: "lookup",
        lookup: "photos",
        hint: "The photo must also be shown on the website under Photos and videos.",
      },
      { name: "public_phone", label: "Phone shown publicly" },
      { name: "public_email", label: "Email shown publicly" },
      { name: "order", label: "Order", kind: "number" },
    ],
    translations: [{ name: "biography", label: "Short biography", long: true, required: true }],
    children: [{ resource: "assignments", by: "leader", title: "Offices held" }],
  },
  assignments: {
    api: "leadership/assignments",
    title: "Offices held",
    singular: "office",
    model: "leadership.leaderassignment",
    group: "Website",
    hidden: true,
    titleKey: "position_title",
    deletable: true,
    columns: [
      { key: "unit_name", label: "Unit" },
      { key: "ends_on", label: "Ends", format: "date" },
    ],
    fields: [
      { name: "leader", label: "Profile", kind: "select", required: true, fixed: true },
      { name: "position", label: "Position", kind: "lookup", lookup: "positions", required: true },
      { name: "electoral_area", label: "Electoral Area", kind: "lookup", lookup: "areas" },
      { name: "branch", label: "Branch", kind: "lookup", lookup: "branches" },
      { name: "starts_on", label: "From", kind: "date" },
      { name: "ends_on", label: "To", kind: "date" },
    ],
  },
  events: {
    api: "events/events",
    title: "Events",
    singular: "event",
    model: "events.event",
    group: "Website",
    titleKey: "title",
    search: true,
    filters: [
      {
        name: "status",
        label: "Status",
        options: choices(
          ["draft", "Not published"],
          ["published", "Published"],
          ["completed", "Completed"],
          ["cancelled", "Cancelled"],
        ),
      },
    ],
    columns: [
      { key: "starts_at", label: "Starts", format: "datetime" },
      { key: "venue", label: "Venue" },
      { key: "status_name", label: "Status" },
      { key: "registered", label: "Registered" },
    ],
    fields: [
      { name: "title", label: "Working title", required: true },
      { name: "starts_at", label: "Starts", kind: "datetime", required: true },
      { name: "ends_at", label: "Ends", kind: "datetime" },
      { name: "venue", label: "Venue", required: true },
      { name: "electoral_area", label: "Electoral Area", kind: "lookup", lookup: "areas" },
      { name: "organizer", label: "Organiser" },
      { name: "contact_phone", label: "Public contact number" },
      { name: "cover", label: "Cover photo", kind: "lookup", lookup: "photos" },
      { name: "registration_enabled", label: "People can register online", kind: "checkbox" },
      { name: "capacity", label: "Limit on registrations", kind: "number" },
      { name: "report_headcount", label: "Number who attended", kind: "number", editOnly: true },
      { name: "report_summary", label: "Event report (internal)", kind: "textarea", editOnly: true },
    ],
    translations: [
      { name: "title", label: "Title", required: true },
      { name: "summary", label: "Summary" },
      { name: "description", label: "Description", long: true, required: true },
    ],
    children: [{ resource: "registrations", by: "event", title: "Registrations" }],
  },
  registrations: {
    api: "events/registrations",
    title: "Event registrations",
    singular: "registration",
    model: "events.eventregistration",
    group: "Website",
    hidden: true,
    titleKey: "full_name",
    noCreate: true,
    noEdit: true,
    deletable: true,
    columns: [
      { key: "phone", label: "Phone" },
      { key: "created_at", label: "Registered", format: "datetime" },
    ],
    fields: [],
  },
  media: {
    api: "media/assets",
    title: "Photos and videos",
    singular: "item",
    model: "media_library.mediaasset",
    group: "Website",
    description:
      "Nothing is public until you choose “Show on website”. Publish only pictures you have permission to use. " +
      "Location and camera details are removed from photos.",
    titleKey: "title",
    search: true,
    columns: [
      { key: "album_title", label: "Album" },
      { key: "is_public", label: "On website", format: "bool" },
    ],
    fields: [
      {
        name: "kind",
        label: "Kind",
        kind: "select",
        options: choices(["image", "Photo"], ["video", "Video link"]),
        required: true,
        fixed: true,
      },
      { name: "title", label: "Title", required: true },
      { name: "upload", label: "Photo file", kind: "file", fixed: true, hint: "JPEG, PNG or WebP, up to 8 MB." },
      { name: "video_url", label: "Video link", fixed: true, hint: "For videos: an https:// address." },
      { name: "caption", label: "Caption" },
      { name: "caption_dag", label: "Caption in Dagbani" },
      { name: "album", label: "Album", kind: "lookup", lookup: "albums" },
    ],
    download: { field: "file_url", label: "Open the photo" },
    deletable: true,
  },
  albums: {
    api: "media/albums",
    title: "Albums",
    singular: "album",
    model: "media_library.album",
    group: "Website",
    titleKey: "title",
    columns: [{ key: "is_public", label: "On website", format: "bool" }],
    fields: [
      { name: "title", label: "Title", required: true },
      { name: "title_dag", label: "Title in Dagbani" },
      { name: "description", label: "Description" },
    ],
  },
  enquiries: {
    api: "contact/enquiries",
    title: "Website messages",
    singular: "message",
    model: "contact.enquiry",
    group: "Website",
    titleKey: "name",
    noCreate: true,
    search: true,
    filters: [{ name: "status", label: "Status", options: ENQUIRY_STATUS }],
    columns: [
      { key: "kind_name", label: "Type" },
      { key: "category_name", label: "Subject" },
      { key: "status_name", label: "Status" },
      { key: "created_at", label: "Received", format: "datetime" },
    ],
    fields: [
      { name: "status", label: "Status", kind: "select", options: ENQUIRY_STATUS, required: true },
      { name: "assignee", label: "Handled by", kind: "lookup", lookup: "officers" },
      { name: "internal_notes", label: "Internal notes", kind: "textarea" },
    ],
  },
  areas: {
    api: "organization/areas",
    title: "Electoral Areas",
    singular: "Electoral Area",
    model: "organization.electoralarea",
    group: "Organisation",
    description: "Enter only official names. Records are deactivated, never deleted.",
    titleKey: "name",
    columns: [
      { key: "code", label: "Code" },
      { key: "is_active", label: "Active", format: "bool" },
    ],
    fields: [
      {
        name: "constituency",
        label: "Constituency",
        kind: "lookup",
        lookup: "constituencies",
        required: true,
        fixed: true,
      },
      ...unitFields,
    ],
  },
  branches: {
    api: "organization/branches",
    title: "Branches",
    singular: "Branch",
    model: "organization.branch",
    group: "Organisation",
    titleKey: "name",
    columns: [
      { key: "electoral_area_name", label: "Electoral Area" },
      { key: "is_active", label: "Active", format: "bool" },
    ],
    fields: [
      { name: "electoral_area", label: "Electoral Area", kind: "lookup", lookup: "areas", required: true },
      ...unitFields,
    ],
  },
  positions: {
    api: "organization/positions",
    title: "Official positions",
    singular: "position",
    model: "organization.position",
    group: "Organisation",
    description: "Titles as written in official party documents. A title gives no system access.",
    titleKey: "title",
    columns: [
      { key: "level", label: "Level" },
      { key: "portfolio", label: "Portfolio" },
    ],
    fields: [
      { name: "title", label: "Title", required: true },
      { name: "level", label: "Level", kind: "select", options: LEVELS, required: true },
      { name: "portfolio", label: "Portfolio" },
      { name: "order", label: "Order", kind: "number" },
      { name: "is_active", label: "In use", kind: "checkbox" },
    ],
  },
  constituency: {
    api: "organization/constituencies",
    title: "Constituency",
    singular: "constituency",
    model: "organization.constituency",
    group: "Organisation",
    titleKey: "name",
    columns: [],
    fields: [
      { name: "name", label: "Official name", required: true },
      { name: "slug", label: "Web address name", required: true },
    ],
  },
  audit: {
    api: "audit/events",
    title: "Activity log",
    singular: "entry",
    model: "audit.auditevent",
    group: "Oversight",
    titleKey: "action",
    noCreate: true,
    noEdit: true,
    columns: [
      { key: "actor_name", label: "Officer" },
      { key: "target_type", label: "Record" },
      { key: "created_at", label: "When", format: "datetime" },
    ],
    fields: [],
  },
};

export const GROUPS = ["Work", "Membership", "Website", "Organisation", "Oversight"];
