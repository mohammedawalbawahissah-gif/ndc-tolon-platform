export function Container({ children, className = "" }: { children: React.ReactNode; className?: string }) {
  return <div className={`max-w-page mx-auto w-full px-4 md:px-8 lg:px-12 ${className}`}>{children}</div>;
}
