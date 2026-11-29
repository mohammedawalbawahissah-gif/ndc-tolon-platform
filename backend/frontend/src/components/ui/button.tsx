export function Button({
  variant = "primary",
  className = "",
  ...props
}: React.ButtonHTMLAttributes<HTMLButtonElement> & { variant?: "primary" | "secondary" }) {
  const styles =
    variant === "primary"
      ? "bg-brand font-bold text-white hover:bg-brand-dark"
      : "border border-border bg-background hover:bg-surface";
  return (
    <button
      className={`rounded-md px-4 py-2.5 text-sm font-semibold disabled:opacity-60 ${styles} ${className}`}
      {...props}
    />
  );
}
