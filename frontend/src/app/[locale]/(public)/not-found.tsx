"use client";

import { Container } from "@/components/ui/container";
import { useDictionary } from "@/i18n/use-dictionary";

export default function NotFound() {
  const text = useDictionary();
  return (
    <Container className="py-10">
      <p>{text.notFound}</p>
    </Container>
  );
}
