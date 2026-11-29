import { site } from "@/config/site";

/** Our own digital wordmark. It is not the party symbol, which comes only from an official file. */
export function BrandMark({ sub = "NDC Constituency" }: { sub?: string }) {
  return (
    <span className="flex items-center gap-3">
      {site.partyLogo ? (
        // eslint-disable-next-line @next/next/no-img-element
        <img src={site.partyLogo} alt="" className="h-11 w-auto" />
      ) : (
        <span aria-hidden="true" className="border-border flex h-11 w-11 border">
          <span className="bg-ink flex-1" />
          <span className="bg-brand flex-1" />
          <span className="flex-1 bg-white" />
          <span className="bg-green flex-1" />
        </span>
      )}
      <span className="flex flex-col leading-none">
        <span className="text-3xl font-black [font-stretch:65%]">Tolon</span>
        <span className="text-secondary mt-1 text-xs font-semibold">{sub}</span>
      </span>
    </span>
  );
}
