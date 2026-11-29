/* Extra panels that only some records need. */
import { NoteForm, VersionUpload } from "@/components/resource/extra-forms";
import { Card } from "@/components/ui/card";
import { holds } from "@/config/menu";
import { day, when } from "@/lib/format";
import { portalRead, type Row } from "@/services/portal-read";
import type { components } from "@/types/schema";
import type { Me } from "@/types/api";

type S = components["schemas"];

const WORDS: Record<string, string> = {
  draft: "Draft",
  submitted: "Submitted",
  under_review: "Under review",
  revision_required: "Revision required",
  approved: "Approved",
};

const Lines = ({ items, empty }: { items: React.ReactNode[]; empty: string }) => (
  <ul className="divide-border divide-y text-sm">
    {items.length ? items.map((item, i) => <li key={i} className="py-2">{item}</li>) : <li>{empty}</li>}
  </ul>
);

export async function RecordExtras({ slug, id, me }: { slug: string; id: string; record: Row; me: Me }) {
  if (slug === "reports") {
    const rows = (await portalRead<S["Transition"][]>(`work/reports/${id}/history/`)) ?? [];
    return (
      <Card title="Review history">
        <Lines
          empty="Not submitted yet."
          items={rows.map((r) => (
            <>
              <span className="font-medium">{WORDS[r.to_status] ?? r.to_status}</span> by {r.actor_name},{" "}
              {when(r.created_at)}
              {r.comment && <span className="block whitespace-pre-line">{r.comment}</span>}
            </>
          ))}
        />
      </Card>
    );
  }
  if (slug === "documents") {
    const rows = (await portalRead<S["Version"][]>(`work/documents/${id}/versions/`)) ?? [];
    return (
      <Card title="Files">
        <Lines
          empty="No file."
          items={rows.map((v) => (
            <>
              <a href={`/api/v1/work/documents/${id}/versions/${v.number}/download/`}
                className="text-brand-dark underline break-all">
                Version {v.number}: {v.original_name}
              </a>
              <span className="text-secondary block">
                {Math.ceil(v.size / 1024)} KB, {v.uploaded_by_name}, {when(v.created_at)}
              </span>
            </>
          ))}
        />
        {holds(me, "documents.change_document") && <VersionUpload id={id} />}
      </Card>
    );
  }
  if (slug === "tasks") {
    const rows = (await portalRead<S["Note"][]>(`work/tasks/${id}/notes/`)) ?? [];
    return (
      <Card title="Notes">
        <Lines
          empty="No notes yet."
          items={rows.map((n) => (
            <>
              <span className="whitespace-pre-line">{n.note}</span>
              <span className="text-secondary block">
                {n.author_name}, {when(n.created_at)}
              </span>
            </>
          ))}
        />
        <NoteForm id={id} />
      </Card>
    );
  }
  if (slug === "members") {
    const [history, consents] = await Promise.all([
      portalRead<S["History"][]>(`membership/members/${id}/history/`),
      portalRead<S["Consent"][]>(`membership/members/${id}/consents/`),
    ]);
    return (
      <>
        <Card title="Consent">
          <Lines
            empty="No consent recorded."
            items={(consents ?? []).map((c) => (
              <>
                {c.method === "paper" ? "Signed paper form" : "In person"}, {day(c.given_on)}, notice version{" "}
                {c.notice_version}
                {c.withdrawn_on && <strong className="block">Withdrawn {day(c.withdrawn_on)}</strong>}
              </>
            ))}
          />
        </Card>
        <Card title="Record history">
          <Lines
            empty="No history."
            items={(history ?? []).map((h) => (
              <>
                <span className="font-medium">{h.action.replaceAll("_", " ")}</span> by {h.actor_name},{" "}
                {when(h.created_at)}
                {h.comment && <span className="block">{h.comment}</span>}
              </>
            ))}
          />
        </Card>
      </>
    );
  }
  return null;
}
