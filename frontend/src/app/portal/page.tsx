import { Container } from "@/components/ui/container";
import { getHealth } from "@/services/health";

export const dynamic = "force-dynamic";

export default async function PortalPage() {
  const { status } = await getHealth();
  const connected = status === "ok";

  return (
    <main>
      <Container className="py-12">
        <h1 className="text-3xl font-bold">Administrative portal</h1>
        <p className="text-secondary mt-2">Sign-in arrives in Milestone 1. No records are available here yet.</p>
        <p className="border-border bg-background mt-6 inline-block rounded-md border px-4 py-3">
          API and database:{" "}
          <strong className={connected ? "text-success" : "text-danger"}>
            {connected ? "connected" : "not reachable"}
          </strong>
        </p>
      </Container>
    </main>
  );
}
