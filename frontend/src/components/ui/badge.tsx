const tones = {
  neutral: "bg-surface text-secondary",
  good: "bg-surface text-success",
  attention: "bg-brand-light text-brand-dark",
};

export function Badge({ tone = "neutral", children }: { tone?: keyof typeof tones; children: React.ReactNode }) {
  return <span className={`rounded-sm px-2 py-0.5 text-xs font-semibold ${tones[tone]}`}>{children}</span>;
}
