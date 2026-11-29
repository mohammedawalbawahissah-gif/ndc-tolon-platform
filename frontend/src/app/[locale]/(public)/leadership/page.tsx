import Link from "next/link";

import { PageBody } from "@/components/public/blocks";
import { cadres } from "@/config/cadres";
import { localeFrom } from "@/services/public";

export default async function LeadershipPage({ params }: PageProps<"/[locale]/leadership">) {
  const { locale, text } = await localeFrom(params);
  return (
    <PageBody title={text.leadership}>
      <ul className="mt-6 grid gap-4 sm:grid-cols-3">
        {cadres.map((cadre) => (
          <li key={cadre.slug}>
            <Link
              href={`/${locale}/leadership/${cadre.slug}`}
              className="border-border hover:border-brand block rounded-lg border p-5 font-semibold"
            >
              {text[cadre.label]} <span aria-hidden="true">→</span>
            </Link>
          </li>
        ))}
      </ul>
    </PageBody>
  );
}
