import { PageBody, Picture, Prose } from "@/components/public/blocks";
import { RegistrationForm } from "@/components/public/forms";
import { intlPhone, when } from "@/lib/format";
import { localeFrom, publicGet, safeSlug, type EventDetail } from "@/services/public";

export default async function EventPage({ params }: PageProps<"/[locale]/events/[slug]">) {
  const { locale, text } = await localeFrom(params);
  const { slug } = await params;
  const event = await publicGet<EventDetail>(`events/${safeSlug(slug)}/`, locale);
  const facts = [
    [text.when, [when(event.starts_at), event.ends_at && when(event.ends_at)].filter(Boolean).join(" – ")],
    [text.venue, event.venue],
    [text.electoralArea, event.electoral_area],
    [text.organizer, event.organizer],
    [text.contactNumber, intlPhone(event.contact_phone)],
  ];

  return (
    <PageBody title={event.title}>
      <p className="mt-2 text-sm font-semibold">{text[event.state]}</p>
      {event.is_fallback && <p className="text-secondary mt-2 text-sm">{text.englishOnly}</p>}
      {event.cover_url && <Picture src={event.cover_url} alt="" className="mt-4 w-full max-w-2xl" />}
      <dl className="mt-4 grid max-w-2xl gap-1 text-sm">
        {facts
          .filter(([, value]) => value)
          .map(([label, value]) => (
            <div key={label} className="flex gap-2">
              <dt className="font-semibold">{label}:</dt>
              <dd>{value}</dd>
            </div>
          ))}
      </dl>
      <div lang={event.language}>
        <Prose text={event.description} />
      </div>
      {event.state === "upcoming" && (
        <section className="mt-8">
          <h2 className="text-xl font-semibold">{text.register}</h2>
          {event.registration_open ? (
            <RegistrationForm slug={event.slug} text={text} />
          ) : (
            <p className="text-secondary mt-2 text-sm">{text.registrationClosed}</p>
          )}
        </section>
      )}
    </PageBody>
  );
}
