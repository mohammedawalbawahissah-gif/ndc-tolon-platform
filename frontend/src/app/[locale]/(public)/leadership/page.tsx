import Link from "next/link";

import { PageBody } from "@/components/public/blocks";
import { cadres } from "@/config/cadres";
import { localeFrom } from "@/services/public";

export default async function LeadershipPage({ params }: PageProps<"/[locale]/leadership">) {
  const { locale, text } = await localeFrom(params);
  return (
    <PageBody title={text.leadership}>
      <ul className="mt-8 grid gap-4 sm:grid-cols-3">
        {cadres.map((cadre, index) => (
          <li key={cadre.slug}>
            <Link
              href={`/${locale}/leadership/${cadre.slug}`}
              className={`${["grad-green", "grad-dark", "grad-red"][index]} block h-full rounded-lg px-6 py-10 text-3xl font-black text-white [font-stretch:68%] hover:underline`}
            >
              {text[cadre.label]}
            </Link>
          </li>
        ))}
      </ul>
    </PageBody>
  );
}
