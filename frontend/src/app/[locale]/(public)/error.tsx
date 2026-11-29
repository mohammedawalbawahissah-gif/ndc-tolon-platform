"use client";

import { Button } from "@/components/ui/button";
import { Container } from "@/components/ui/container";

export default function PublicError({ reset }: { reset: () => void }) {
  return (
    <Container className="py-10">
      <p role="alert">This page could not be loaded just now.</p>
      <Button className="mt-4" onClick={reset}>
        Try again
      </Button>
    </Container>
  );
}
