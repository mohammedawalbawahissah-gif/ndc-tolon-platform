import Link from "next/link";

import { PageBody, Picture, Prose } from "@/components/public/blocks";
import { cadres } from "@/config/cadres";
import { intlPhone } from "@/lib/format";
import { localeFrom, publicGet, safeSlug, type LeaderProfile } from "@/services/public";

export default async function ProfilePage({ params }: PageProps<"/[locale]/leadership/profile/[id]">) {
  const { locale, text } = await localeFrom(params);
  const { id } = await params;
  const person = await publicGet<LeaderProfile>(`leaders/${safeSlug(id)}/`, locale);
  const cadre = cadres.find((c) => c.level === person.offices[0].level)!;
  // Phone links take digits and a leading plus only.
  const phone = intlPhone(person.public_phone);
  const dial = phone.replace(/[^\d+]/g, "");

  return (
    <PageBody title={person.full_name}>
      <p className="mt-2 text-sm">
        <Link href={`/${locale}/leadership/${cadre.slug}`} className="text-brand">
          ← {text[cadre.label]}
        </Link>
      </p>
      {person.photo_url && (
        <Picture
          src={person.photo_url}
          alt={person.full_name}
          className="mt-6 aspect-square w-48 object-top"
        />
      )}
      <ul className="mt-4 space-y-2">
        {person.offices.map((office) => (
          <li key={`${office.position}-${office.unit_slug}`}>
            <p className="text-brand-dark font-semibold">{office.position}</p>
            {office.portfolio && <p className="text-sm">{office.portfolio}</p>}
            {office.unit && (
              <p className="text-secondary text-sm">
                <Link
                  href={
                    office.level === "branch"
                      ? `/${locale}/leadership/branch?unit=${office.unit_slug}`
                      : `/${locale}/structure/${office.unit_slug}`
                  }
                  className="hover:text-brand underline"
                >
                  {[office.unit, office.area].filter(Boolean).join(", ")}
                </Link>
              </p>
            )}
          </li>
        ))}
      </ul>

      <section className="mt-8">
        <h2 className="text-xl font-semibold">{text.biography}</h2>
        {person.is_fallback && <p className="text-secondary mt-2 text-sm">{text.englishOnly}</p>}
        {person.biography ? (
          <div lang={person.language}>
            <Prose text={person.biography} />
          </div>
        ) : (
          <p className="text-secondary mt-3">{text.biographyPending}</p>
        )}
      </section>

      <section className="mt-8">
        <h2 className="text-xl font-semibold">{text.contactDetails}</h2>
        {person.public_phone || person.public_email ? (
          <dl className="mt-3 space-y-2">
            {person.public_phone && (
              <div>
                <dt className="text-secondary text-sm">{text.phone}</dt>
                <dd>
                  <a href={`tel:${dial}`} className="text-brand underline">
                    {phone}
                  </a>
                </dd>
              </div>
            )}
            {person.public_email && (
              <div>
                <dt className="text-secondary text-sm">{text.email}</dt>
                <dd>
                  <a href={`mailto:${person.public_email}`} className="text-brand break-all underline">
                    {person.public_email}
                  </a>
                </dd>
              </div>
            )}
          </dl>
        ) : (
          <p className="text-secondary mt-3">{text.contactPending}</p>
        )}
      </section>
    </PageBody>
  );
}
