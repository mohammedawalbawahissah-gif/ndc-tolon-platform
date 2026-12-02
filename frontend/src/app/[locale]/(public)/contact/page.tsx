import { PageBody } from "@/components/public/blocks";
import { EnquiryForm } from "@/components/public/forms";
import { intlPhone } from "@/lib/format";
import { localeFrom, publicGet, type SiteInfo } from "@/services/public";

export default async function ContactPage({ params }: PageProps<"/[locale]/contact">) {
  const { locale, text } = await localeFrom(params);
  const info = await publicGet<SiteInfo>("site/", locale);
  const details = [
    [text.office, info.office_address],
    [text.officeHours, info.office_hours],
    [text.phone, intlPhone(info.phone)],
    [text.email, info.email],
  ];

  return (
    <PageBody title={text.contact}>
      <div className="mt-6 grid items-start gap-10 md:grid-cols-[2fr_3fr]">
        <section className="bg-surface border-t-green border-t-4 p-6">
          <dl className="space-y-4">
            {details.map(([label, value]) => (
              <div key={label}>
                <dt className="font-bold">{label}</dt>
                <dd className={value ? "" : "text-secondary text-sm"}>{value || text.notYetSupplied}</dd>
              </div>
            ))}
          </dl>
          <p className="text-secondary mt-6 text-sm">{text.mapPending}</p>
        </section>
        <section>
          <h2 className="section-title text-3xl">{text.sendMessage}</h2>
          <EnquiryForm locale={locale} text={text} />
        </section>
      </div>
    </PageBody>
  );
}
