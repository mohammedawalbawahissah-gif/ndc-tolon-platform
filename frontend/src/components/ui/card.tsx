export function Card({ title, children }: { title?: string; children: React.ReactNode }) {
  return (
    <section className="border-border bg-background mt-6 max-w-2xl rounded-lg border p-5">
      {title && <h2 className="mb-3 font-semibold">{title}</h2>}
      {children}
    </section>
  );
}
