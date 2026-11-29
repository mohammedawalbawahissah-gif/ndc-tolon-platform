"use client";

import { Button } from "@/components/ui/button";
import { Container } from "@/components/ui/container";
import { useDictionary } from "@/i18n/use-dictionary";

export default function PublicError({ reset }: { reset: () => void }) {
  const text = useDictionary();
  return (
    <Container className="py-10">
      <p role="alert">{text.loadFailed}</p>
      <Button className="mt-4" onClick={reset}>
        {text.tryAgain}
      </Button>
    </Container>
  );
}
