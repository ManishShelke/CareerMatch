"use client";

import React from "react";
import { motion } from "framer-motion";
import { CheckCircle2, FileSearch, Sparkles, Target } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Progress } from "@/components/ui/dialog";
import { ScoreRing } from "@/components/matches/ScoreRing";

export function HeroPreview() {
  return (
    <motion.div
      initial={{ opacity: 0, y: 18 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.55, ease: "easeOut" }}
      className="relative"
    >
      <div className="cm-card p-6 sm:p-7 space-y-5">
        {/* Top bar */}
        <div className="flex items-center justify-between gap-3 border-b border-[#E9E7DD] pb-4">
          <div className="flex items-center gap-3">
            <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-[#EEF3FF] text-[#0047FF]">
              <FileSearch className="h-5 w-5" />
            </div>
            <div>
              <p className="text-xs font-semibold text-[#747B8B]">Interactive Pipeline Preview</p>
              <p className="font-[var(--font-display)] text-sm font-bold text-[#15213D]">
                Resume → Verified Jobs → Match Score
              </p>
            </div>
          </div>
          <Badge variant="electric">Explainable</Badge>
        </div>

        {/* Highlighted blue card preview */}
        <div className="cm-electric-card p-5 flex items-center justify-between gap-4">
          <div className="space-y-1.5">
            <span className="inline-flex items-center gap-1.5 text-[11px] font-semibold uppercase tracking-wider text-white/80">
              <Sparkles className="h-3.5 w-3.5" />
              Weighted Compatibility Breakdown
            </span>
            <p className="font-[var(--font-display)] text-lg font-extrabold text-white leading-snug">
              Hybrid Skill + Semantic Ranking
            </p>
            <p className="text-xs text-white/80">
              Transparent weights — never a black-box hiring score.
            </p>
          </div>
          <ScoreRing score={86} size={74} strokeWidth={6} inverse />
        </div>

        {/* Weights preview bars */}
        <div className="space-y-3">
          {[
            { label: "Required Skill Match", pct: 35, bar: 88 },
            { label: "Semantic Relevance", pct: 25, bar: 82 },
            { label: "Experience Alignment", pct: 15, bar: 90 },
            { label: "Preferences & Location", pct: 10, bar: 84 },
          ].map((row, idx) => (
            <motion.div
              key={row.label}
              initial={{ opacity: 0, x: -8 }}
              animate={{ opacity: 1, x: 0 }}
              transition={{ delay: 0.25 + idx * 0.08, duration: 0.35 }}
              className="space-y-1"
            >
              <div className="flex items-center justify-between text-xs font-medium">
                <span className="text-[#15213D]">{row.label}</span>
                <span className="text-[#747B8B] font-mono">{row.pct}% weight</span>
              </div>
              <Progress value={row.bar} />
            </motion.div>
          ))}
        </div>

        {/* Bottom verification note */}
        <div className="flex flex-wrap items-center justify-between gap-2 pt-3 border-t border-[#E9E7DD] text-[11px] text-[#747B8B]">
          <span className="inline-flex items-center gap-1.5 text-[#16845B] font-semibold">
            <CheckCircle2 className="h-3.5 w-3.5" />
            Real ATS feeds only (Greenhouse · Lever · Ashby)
          </span>
          <span className="inline-flex items-center gap-1">
            <Target className="h-3.5 w-3.5 text-[#0047FF]" />
            Illustrative preview
          </span>
        </div>
      </div>
    </motion.div>
  );
}
