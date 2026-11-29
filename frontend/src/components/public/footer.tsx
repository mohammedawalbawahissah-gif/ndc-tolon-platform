import { Container } from "@/components/ui/container";
import { site } from "@/config/site";

export function Footer({ note }: { note: string }) {
  return (
    <footer className="bg-foreground mt-auto text-white">
      <Container className="py-8 text-sm">
        <p className="font-semibold">{site.name}</p>
        <p className="mt-2 opacity-80">{note}</p>
      </Container>
    </footer>
  );
}
