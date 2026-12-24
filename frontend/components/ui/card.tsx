import { cn } from "@/lib/utils";

export function Card({
  children,
  className,
}: {
  children: React.ReactNode;
  className?: string;
}) {
  return (
    <div
      className={cn(
        "rounded-2xl border border-border-subtle bg-white p-6 shadow-xs",
        className
      )}
    >
      {children}
    </div>
  );
}
