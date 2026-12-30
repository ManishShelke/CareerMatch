"use client";

import React from "react";
import { cn } from "@/lib/utils";

export function ScoreRing({
  score,
  size = 64,
  strokeWidth = 6,
  inverse = false,
  label,
}: {
  score: number;
  size?: number;
  strokeWidth?: number;
  inverse?: boolean;
  label?: string;
}) {
  const clamped = Math.max(0, Math.min(100, score));
  const r = (size - strokeWidth) / 2;
  const circ = 2 * Math.PI * r;
  const offset = circ * (1 - clamped / 100);

  const strokeColor = inverse
    ? "#FFFFFF"
    : clamped >= 75
    ? "#0047FF"
    : clamped >= 50
    ? "#16845B"
    : "#D99A29";

  return (
    <div
      className="relative inline-flex shrink-0 items-center justify-center"
      style={{ width: size, height: size }}
      aria-label={label || `Score ${Math.round(clamped)} out of 100`}
    >
      <svg width={size} height={size} className="-rotate-90">
        <circle
          cx={size / 2}
          cy={size / 2}
          r={r}
          fill="none"
          stroke={inverse ? "rgba(255,255,255,0.22)" : "#EFEAD8"}
          strokeWidth={strokeWidth}
        />
        <circle
          cx={size / 2}
          cy={size / 2}
          r={r}
          fill="none"
          stroke={strokeColor}
          strokeWidth={strokeWidth}
          strokeLinecap="round"
          strokeDasharray={circ}
          strokeDashoffset={offset}
          style={{ transition: "stroke-dashoffset 0.6s ease-out" }}
        />
      </svg>
      <div className="absolute inset-0 flex flex-col items-center justify-center">
        <span
          className={cn(
            "font-[var(--font-display)] font-extrabold leading-none tracking-tight",
            size >= 90 ? "text-2xl" : size >= 60 ? "text-base" : "text-xs",
            inverse ? "text-white" : "text-[#15213D]"
          )}
        >
          {Math.round(clamped)}
        </span>
        {size >= 60 && (
          <span
            className={cn(
              "text-[9px] font-semibold uppercase tracking-wider mt-0.5",
              inverse ? "text-white/80" : "text-[#747B8B]"
            )}
          >
            / 100
          </span>
        )}
      </div>
    </div>
  );
}
