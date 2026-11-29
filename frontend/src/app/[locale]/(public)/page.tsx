import { notFound } from "next/navigation";

import { Container } from "@/components/ui/container";
import { isLocale } from "@/i18n/config";
import { getDictionary } from "@/i18n";

export default async function HomePage({ params }: PageProps<"/[locale]">) {
  const { locale } = await params;
  if (!isLocale(locale)) notFound();
  const { text } = getDictionary(locale);

  return (
    <Container className="grid items-center gap-8 py-12 md:grid-cols-2 md:py-20">
      <div>
        <h1 className="text-[clamp(2rem,5vw,3.5rem)] leading-tight font-bold">{text.heroTitle}</h1>
        <p className="text-secondary mt-2 text-sm">{text.heroPlaceholderNote}</p>
        <p className="mt-6 text-base">{text.heroIntro}</p>
      </div>
      <div className="border-border bg-surface text-secondary flex aspect-[4/3] items-center justify-center rounded-lg border border-dashed p-6 text-center text-sm">
        [Placeholder] Approved local photograph
      </div>
    </Container>
  );
}
