export function TemporaryPassword({ value }: { value: string }) {
  return (
    <div role="status" className="border-warning bg-background mt-4 rounded-md border-2 p-4">
      <p className="text-sm font-semibold">Temporary password. It is shown only once.</p>
      <p className="my-2 font-mono text-lg break-all select-all">{value}</p>
      <p className="text-secondary text-sm">
        Give it to the officer privately. It expires in 48 hours and must be changed at first sign-in.
      </p>
    </div>
  );
}
