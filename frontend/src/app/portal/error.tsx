"use client";

import { Button } from "@/components/ui/button";

export default function PortalError({ reset }: { reset: () => void }) {
  return (
    <main className="mx-auto max-w-md px-4 py-12">
      <h1 className="text-2xl font-bold">The portal is not available</h1>
      <p className="text-secondary mt-2">The server could not be reached. Try again shortly.</p>
      <Button className="mt-4" onClick={reset}>
        Try again
      </Button>
    </main>
  );
}
