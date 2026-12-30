import Link from "next/link";
import { Compass } from "lucide-react";
import { cn } from "@/lib/utils";

export function BrandLogo({
  href = "/",
  inverse = false,
  className,
}: {
  href?: string;
  inverse?: boolean;
  className?: string;
}) {
  return (
    <Link
      href={href}
      className={cn("inline-flex items-center gap-2.5 group shrink-0", className)}
    >
      <span
        className={cn(
          "flex h-9 w-9 items-center justify-center rounded-xl transition-transform group-hover:scale-105",
          inverse ? "bg-white text-[#0047FF]" : "bg-[#0047FF] text-white"
        )}
      >
        <Compass className="h-5 w-5" strokeWidth={2.25} />
      </span>
      <span
        className={cn(
          "font-[var(--font-display)] text-lg font-extrabold tracking-tight",
          inverse ? "text-white" : "text-[#15213D]"
        )}
      >
        CareerMatch{" "}
        <span className={inverse ? "text-[#FFF8E7]" : "text-[#0047FF]"}>AI</span>
      </span>
    </Link>
  );
}
