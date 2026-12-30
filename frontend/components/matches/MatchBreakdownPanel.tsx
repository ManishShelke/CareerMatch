"use client";

import React from "react";
import { AlertCircle, CheckCircle2, Lightbulb } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Progress } from "@/components/ui/dialog";
import type { JobMatch } from "@/types";

const DIMENSION_LABELS: Record<string, string> = {
  skills: "Required Skill Match",
  semantic: "Semantic Relevance",
  experience: "Experience Compatibility",
  role: "Role Alignment",
  education: "Education Compatibility",
  preferences: "Location & Preferences",
};

export function MatchBreakdownPanel({ match }: { match: JobMatch }) {
  const { score_breakdown: bd, explanation } = match;
  const dims = ["skills", "semantic", "experience", "role", "education", "preferences"] as const;

  return (
    <div className="space-y-6">
      <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
        {dims.map((key) => {
          const val = bd[key] ?? 0;
          const weightPct = Math.round(((bd.weights?.[key] ?? 0) * 100));
          return (
            <div key={key} className="rounded-2xl border border-[#E9E7DD] bg-[#FFF8E7]/50 p-4">
              <div className="flex items-center justify-between gap-2 mb-2">
                <span className="text-xs font-semibold text-[#15213D]">
                  {DIMENSION_LABELS[key]}
                </span>
                <span className="text-xs font-bold text-[#0047FF]">
                  {Math.round(val)}/100{" "}
                  <span className="text-[#747B8B] font-normal">({weightPct}%)</span>
                </span>
              </div>
              <Progress
                value={val}
                indicatorClassName={
                  val >= 70 ? "bg-[#0047FF]" : val >= 45 ? "bg-[#16845B]" : "bg-[#D99A29]"
                }
              />
            </div>
          );
        })}
      </div>

      {/* Skill overlap */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        <div className="rounded-2xl border border-[#E9E7DD] bg-white p-4">
          <h4 className="text-xs font-bold uppercase tracking-wider text-[#16845B] mb-2.5">
            Matched Skills ({match.matched_skills.length})
          </h4>
          {match.matched_skills.length > 0 ? (
            <div className="flex flex-wrap gap-1.5">
              {match.matched_skills.map((sk) => (
                <Badge key={sk} variant="success">{sk}</Badge>
              ))}
            </div>
          ) : (
            <p className="text-xs text-[#747B8B]">No direct canonical skill overlap found.</p>
          )}
        </div>
        <div className="rounded-2xl border border-[#E9E7DD] bg-white p-4">
          <h4 className="text-xs font-bold uppercase tracking-wider text-[#9A6B12] mb-2.5">
            Missing Required Skills ({match.missing_skills.length})
          </h4>
          {match.missing_skills.length > 0 ? (
            <div className="flex flex-wrap gap-1.5">
              {match.missing_skills.map((sk) => (
                <Badge key={sk} variant="warning">{sk}</Badge>
              ))}
            </div>
          ) : (
            <p className="text-xs text-[#16845B]">All extracted required skills are present in your profile.</p>
          )}
        </div>
      </div>

      {/* Reasoning lists */}
      <div className="space-y-4">
        {explanation.reasons.length > 0 && (
          <div className="rounded-2xl border border-[#16845B]/25 bg-[#E8F5EF]/60 p-4">
            <h4 className="flex items-center gap-2 text-xs font-bold uppercase tracking-wider text-[#16845B] mb-2">
              <CheckCircle2 className="h-4 w-4" />
              Why This Was Recommended
            </h4>
            <ul className="space-y-1.5 text-sm text-[#15213D]">
              {explanation.reasons.map((r, i) => (
                <li key={i}>• {r}</li>
              ))}
            </ul>
          </div>
        )}

        {explanation.concerns.length > 0 && (
          <div className="rounded-2xl border border-[#D99A29]/35 bg-[#FDF5E4]/70 p-4">
            <h4 className="flex items-center gap-2 text-xs font-bold uppercase tracking-wider text-[#9A6B12] mb-2">
              <AlertCircle className="h-4 w-4" />
              Potential Concerns
            </h4>
            <ul className="space-y-1.5 text-sm text-[#15213D]">
              {explanation.concerns.map((c, i) => (
                <li key={i}>• {c}</li>
              ))}
            </ul>
          </div>
        )}

        {explanation.suggestions.length > 0 && (
          <div className="rounded-2xl border border-[#0047FF]/25 bg-[#EEF3FF]/60 p-4">
            <h4 className="flex items-center gap-2 text-xs font-bold uppercase tracking-wider text-[#0047FF] mb-2">
              <Lightbulb className="h-4 w-4" />
              Suggested Improvements
            </h4>
            <ul className="space-y-1.5 text-sm text-[#15213D]">
              {explanation.suggestions.map((s, i) => (
                <li key={i}>• {s}</li>
              ))}
            </ul>
          </div>
        )}
      </div>

      <p className="text-[11px] text-[#747B8B] leading-relaxed border-t border-[#E9E7DD] pt-3">
        {explanation.disclaimer} (Semantic engine: <code className="font-mono">{explanation.semantic_method}</code>)
      </p>
    </div>
  );
}
