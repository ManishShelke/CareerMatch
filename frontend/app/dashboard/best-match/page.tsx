"use client";

import React, { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import {
  Bookmark,
  Calendar,
  ExternalLink,
  GitCompare,
  Sparkles,
  Target,
} from "lucide-react";
import { Card, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/dialog";
import { EmptyState, ErrorState, VerificationBadge } from "@/components/common/States";
import { MatchBreakdownPanel } from "@/components/matches/MatchBreakdownPanel";
import { ScoreRing } from "@/components/matches/ScoreRing";
import { useToast } from "@/hooks/useToast";
import { api, ApiError } from "@/lib/api";
import { formatDate, safeExternalHref } from "@/lib/utils";
import type { BestMatchResponse } from "@/types";

export default function BestCareerMatchPage() {
  const { toast } = useToast();
  const [data, setData] = useState<BestMatchResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await api.getBestMatch();
      setData(res);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not load best match.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  const handleSaveBest = async () => {
    if (!data?.best_match) return;
    setSaving(true);
    try {
      await api.saveJob(data.best_match.job_id);
      toast("Saved your #1 recommendation!", { variant: "success" });
    } catch (err) {
      toast("Error", { description: err instanceof ApiError ? err.message : "Failed to save.", variant: "error" });
    } finally {
      setSaving(false);
    }
  };

  if (loading) {
    return (
      <div className="space-y-6">
        <Skeleton className="h-14 w-72" />
        <Skeleton className="h-72" />
        <Skeleton className="h-64" />
      </div>
    );
  }

  if (error || !data) return <ErrorState message={error || "Unavailable"} onRetry={load} />;

  if (!data.has_suitable_match || !data.best_match) {
    return (
      <div className="space-y-6">
        <div>
          <h1 className="font-[var(--font-display)] text-3xl font-extrabold text-[#15213D]">
            Your Best Career Match
          </h1>
          <p className="mt-1 text-sm text-[#747B8B]">
            Minimum compatibility threshold: {Math.round(data.min_threshold)}/100 (we never force a weak match).
          </p>
        </div>

        <EmptyState
          icon={<Target className="h-6 w-6" />}
          title="No sufficiently suitable opportunity found yet"
          description={data.reason_if_none || "Try discovering more live jobs or updating your profile."}
          action={
            <>
              <Link href="/dashboard/jobs">
                <Button>Discover Live Jobs</Button>
              </Link>
              <Link href="/dashboard/resume">
                <Button variant="secondary">Review My Resume</Button>
              </Link>
            </>
          }
        />

        {data.suggested_searches.length > 0 && (
          <Card>
            <CardHeader>
              <CardTitle className="text-lg">Suggested Next Searches</CardTitle>
            </CardHeader>
            <ul className="space-y-2 text-sm text-[#15213D]">
              {data.suggested_searches.map((s, i) => (
                <li key={i}>• {s}</li>
              ))}
            </ul>
          </Card>
        )}
      </div>
    );
  }

  const best = data.best_match;
  const applyHref = safeExternalHref(best.job.apply_url);

  return (
    <div className="space-y-7">
      <div>
        <Badge variant="electric" className="mb-2">
          <Sparkles className="h-3.5 w-3.5" />
          Top Ranked Live Opportunity
        </Badge>
        <h1 className="font-[var(--font-display)] text-3xl font-extrabold text-[#15213D]">
          Your Best Career Match
        </h1>
        <p className="mt-1 text-sm text-[#747B8B]">
          Selected from verified active listings based on skill compatibility, experience, projects, location, and eligibility.
        </p>
      </div>

      {/* #1 Electric Blue Spotlight */}
      <div className="cm-electric-card p-7 sm:p-10 space-y-6">
        <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-6">
          <div className="space-y-3 max-w-2xl">
            <div className="flex flex-wrap items-center gap-2">
              <Badge variant="inverse">#1 Best Match</Badge>
              <Badge variant="inverse">{best.job.company}</Badge>
              <Badge variant="inverse">{best.job.location}</Badge>
              {best.job.salary && <Badge variant="inverse">{best.job.salary}</Badge>}
            </div>
            <h2 className="font-[var(--font-display)] text-3xl sm:text-4xl font-extrabold text-white leading-tight">
              {best.job.title}
            </h2>
            <p className="text-white/90 text-sm leading-relaxed">
              {best.explanation.summary}
            </p>
            <div className="flex flex-wrap items-center gap-3 text-xs text-white/80">
              <span className="inline-flex items-center gap-1">
                <Calendar className="h-3.5 w-3.5" />
                Verified {formatDate(best.job.last_verified_at)}
              </span>
              {best.job.application_deadline && (
                <span>Deadline: {formatDate(best.job.application_deadline)}</span>
              )}
            </div>
          </div>
          <ScoreRing score={best.match_score} size={132} strokeWidth={9} inverse />
        </div>

        <div className="flex flex-wrap gap-3 pt-2 border-t border-white/20">
          {applyHref && (
            <a href={applyHref} target="_blank" rel="noopener noreferrer">
              <Button variant="inverse">
                Apply on Official Website
                <ExternalLink className="h-4 w-4" />
              </Button>
            </a>
          )}
          <Link href={`/dashboard/jobs/${best.job_id}`}>
            <Button variant="outlineInverse">View Job</Button>
          </Link>
          <Button variant="outlineInverse" loading={saving} onClick={handleSaveBest}>
            <Bookmark className="h-4 w-4" />
            Save Job
          </Button>
          <Link href="/dashboard/recommended">
            <Button variant="outlineInverse">
              <GitCompare className="h-4 w-4" />
              Compare Jobs
            </Button>
          </Link>
          <Link href="/dashboard/resume">
            <Button variant="outlineInverse">Improve My Resume</Button>
          </Link>
        </div>
      </div>

      {/* Explainable Breakdown */}
      <Card>
        <CardHeader>
          <CardTitle>Why This Job Is Your #1 Match</CardTitle>
          <CardDescription>Full transparent breakdown across all six scoring dimensions.</CardDescription>
        </CardHeader>
        <MatchBreakdownPanel match={best} />
      </Card>

      {/* Top 5 Ranked List */}
      <Card>
        <CardHeader>
          <CardTitle>Top 5 Career Matches</CardTitle>
          <CardDescription>Ranked from highest to lowest compatibility score.</CardDescription>
        </CardHeader>
        <div className="space-y-3">
          {data.top_five.map((item, idx) => (
            <Link
              key={item.job_id}
              href={`/dashboard/jobs/${item.job_id}`}
              className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 rounded-2xl border border-[#E9E7DD] bg-[#FFF8E7]/40 p-4 hover:border-[#0047FF]/45 transition-colors"
            >
              <div className="flex items-center gap-4 min-w-0">
                <span className={`flex h-9 w-9 shrink-0 items-center justify-center rounded-xl font-[var(--font-display)] font-extrabold text-sm ${idx === 0 ? "bg-[#0047FF] text-white" : "bg-white border border-[#E9E7DD] text-[#15213D]"}`}>
                  #{idx + 1}
                </span>
                <div className="min-w-0">
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="text-xs font-semibold text-[#747B8B]">{item.job.company}</span>
                    <VerificationBadge status={item.job.verification_status} />
                  </div>
                  <p className="font-[var(--font-display)] text-base font-bold text-[#15213D] truncate">
                    {item.job.title}
                  </p>
                  <p className="text-xs text-[#747B8B] truncate">
                    {item.job.location} · {item.matched_skills.length} matched · {item.missing_skills.length} missing
                  </p>
                </div>
              </div>
              <ScoreRing score={item.match_score} size={52} strokeWidth={5} />
            </Link>
          ))}
        </div>
      </Card>
    </div>
  );
}
