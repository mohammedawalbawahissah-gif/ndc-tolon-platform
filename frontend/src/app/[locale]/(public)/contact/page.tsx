import { PageBody } from "@/components/public/blocks";
import { EnquiryForm } from "@/components/public/forms";
import { localeFrom, publicGet, type SiteInfo } from "@/services/public";

export default async function ContactPage({ params }: PageProps<"/[locale]/contact">) {
  const { locale, text } = await localeFrom(params);
  const info = await publicGet<SiteInfo>("site/", locale);
  const details = [
    [text.office, info.office_address],
    [text.officeHours, info.office_hours],
    [text.phone, info.phone],
    [text.email, info.email],
  ];

  return (
    <PageBody title={text.contact}>
      <dl className="mt-4 space-y-1 text-sm">
        {details.map(([label, value]) => (
          <div key={label} className="flex flex-wrap gap-2">
            <dt className="font-semibold">{label}:</dt>
            <dd>{value || text.notYetSupplied}</dd>
          </div>
        ))}
      </dl>
      <p className="text-secondary mt-3 text-sm">{text.mapPending}</p>
      <section className="mt-8">
        <h2 className="text-xl font-semibold">{text.send}</h2>
        <EnquiryForm locale={locale} text={text} />
      </section>
    </PageBody>
  );
}
