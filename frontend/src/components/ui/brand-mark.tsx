import { site } from "@/config/site";

/** The official umbrella logo, when its file is present, beside the constituency's name. */
export function PartyLogo({ className }: { className: string }) {
  if (!site.partyLogo) return null;
  // The party's own file, shown as supplied: never redrawn, recoloured or cropped.
  // eslint-disable-next-line @next/next/no-img-element
  return <img src={site.partyLogo} alt="NDC party logo" className={`object-contain ${className}`} />;
}

export function BrandMark({ sub = "NDC Constituency" }: { sub?: string }) {
  return (
    <span className="flex items-center gap-3">
      <PartyLogo className="h-14 w-auto max-w-24" />
      <span className="flex flex-col leading-none">
        <span className="text-3xl font-black [font-stretch:65%]">Tolon</span>
        <span className="text-secondary mt-1 text-xs font-semibold">{sub}</span>
      </span>
    </span>
  );
}
