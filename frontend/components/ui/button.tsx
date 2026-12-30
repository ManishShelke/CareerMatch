"use client";

import * as React from "react";
import { cva, type VariantProps } from "class-variance-authority";
import { Loader2 } from "lucide-react";
import { cn } from "@/lib/utils";

const buttonVariants = cva(
  "inline-flex items-center justify-center gap-2 whitespace-nowrap rounded-full font-semibold transition-all duration-150 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#0047FF] focus-visible:ring-offset-2 focus-visible:ring-offset-[#FFF8E7] disabled:pointer-events-none disabled:opacity-55 cursor-pointer select-none",
  {
    variants: {
      variant: {
        primary:
          "bg-[#0047FF] text-white hover:bg-[#0039CC] shadow-[0_8px_20px_-8px_rgba(0,71,255,0.55)] active:translate-y-[1px]",
        secondary:
          "bg-white text-[#15213D] border border-[#E9E7DD] hover:border-[#0047FF] hover:text-[#0047FF]",
        cream:
          "bg-[#FFF8E7] text-[#15213D] border border-[#E9E7DD] hover:bg-white hover:border-[#0047FF]",
        inverse:
          "bg-white text-[#0047FF] hover:bg-[#FFF8E7] shadow-sm",
        ghost:
          "text-[#15213D] hover:bg-[#FFF8E7] hover:text-[#0047FF]",
        outlineInverse:
          "border border-white/40 text-white hover:bg-white/15",
        danger:
          "bg-[#C83E3B] text-white hover:bg-[#AD3330]",
      },
      size: {
        sm: "h-9 px-4 text-xs",
        md: "h-11 px-6 text-sm",
        lg: "h-13 px-8 text-base",
        icon: "h-10 w-10",
      },
    },
    defaultVariants: {
      variant: "primary",
      size: "md",
    },
  }
);

export interface ButtonProps
  extends React.ButtonHTMLAttributes<HTMLButtonElement>,
    VariantProps<typeof buttonVariants> {
  loading?: boolean;
}

export const Button = React.forwardRef<HTMLButtonElement, ButtonProps>(
  ({ className, variant, size, loading, children, disabled, ...props }, ref) => (
    <button
      ref={ref}
      disabled={disabled || loading}
      className={cn(buttonVariants({ variant, size }), className)}
      {...props}
    >
      {loading && <Loader2 className="h-4 w-4 animate-spin shrink-0" />}
      {children}
    </button>
  )
);
Button.displayName = "Button";
