import Link from "next/link";
import { ArrowUpRight } from "lucide-react";

import { cn } from "@/lib/utils";

export function BrandLogo({
  href = "/",
  inverted = false,
  className,
}: {
  href?: string;
  inverted?: boolean;
  className?: string;
}) {
  return (
    <Link
      href={href}
      className={cn("inline-flex items-center gap-2.5 group", className)}
    >
      <span
        className={cn(
          "flex h-9 w-9 items-center justify-center rounded-xl transition-transform group-hover:scale-105",
          inverted ? "bg-white text-primary" : "bg-primary text-white"
        )}
      >
        <ArrowUpRight className="h-5 w-5" strokeWidth={2.5} />
      </span>
      <span
        className={cn(
          "text-xl font-bold tracking-tight",
          inverted ? "text-white" : "text-navy"
        )}
      >
        Local<span className={inverted ? "text-blue-300" : "text-primary"}>Lift</span>
      </span>
    </Link>
  );
}
