import { BrandMark } from "@/components/ui/brand-mark";

export function AuthCard({ title, children }: { title: string; children: React.ReactNode }) {
  return (
    <main className="mx-auto w-full max-w-md px-4 py-12">
      <div className="mb-6">
        <BrandMark sub="Officer portal" />
      </div>
      <div className="border-border bg-background border">
        <div className="accent-band" aria-hidden="true" />
        <div className="p-6">
          <h1 className="text-3xl">{title}</h1>
          {children}
        </div>
      </div>
    </main>
  );
}
