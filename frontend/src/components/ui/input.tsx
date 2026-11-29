export function Input({
  label,
  name,
  error,
  hint,
  ...props
}: React.InputHTMLAttributes<HTMLInputElement> & {
  label: string;
  name: string;
  error?: string;
  hint?: string;
}) {
  const noteId = error || hint ? `${name}-note` : undefined;
  return (
    <div>
      <label htmlFor={name} className="block text-sm font-medium">
        {label}
      </label>
      <input
        id={name}
        name={name}
        aria-invalid={error ? true : undefined}
        aria-describedby={noteId}
        className="border-border bg-background mt-1 w-full rounded-md border px-3 py-2.5 aria-[invalid]:border-danger"
        {...props}
      />
      {noteId && (
        <p id={noteId} className={`mt-1 text-sm ${error ? "text-danger" : "text-secondary"}`}>
          {error ?? hint}
        </p>
      )}
    </div>
  );
}
