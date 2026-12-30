import * as React from "react";
import { cva, type VariantProps } from "class-variance-authority";
import { cn } from "@/lib/utils";

const badgeVariants = cva(
  "inline-flex items-center gap-1.5 rounded-full border px-3 py-1 text-xs font-medium tracking-tight transition-colors whitespace-nowrap",
  {
    variants: {
      variant: {
        outline: "border-[#E9E7DD] bg-white text-[#15213D]",
        cream: "border-[#E9E7DD] bg-[#FFF8E7] text-[#15213D]",
        electric: "border-[#0047FF]/30 bg-[#EEF3FF] text-[#0047FF]",
        electricSolid: "border-[#0047FF] bg-[#0047FF] text-white",
        success: "border-[#16845B]/30 bg-[#E8F5EF] text-[#16845B]",
        warning: "border-[#D99A29]/35 bg-[#FDF5E4] text-[#9A6B12]",
        danger: "border-[#C83E3B]/30 bg-[#FCECEC] text-[#C83E3B]",
        muted: "border-[#E9E7DD] bg-[#FAF9F5] text-[#747B8B]",
        inverse: "border-white/30 bg-white/15 text-white",
      },
    },
    defaultVariants: {
      variant: "outline",
    },
  }
);

export interface BadgeProps
  extends React.HTMLAttributes<HTMLSpanElement>,
    VariantProps<typeof badgeVariants> {}

export function Badge({ className, variant, ...props }: BadgeProps) {
  return <span className={cn(badgeVariants({ variant }), className)} {...props} />;
}
