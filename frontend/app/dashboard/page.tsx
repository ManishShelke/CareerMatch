"use client";

import React, { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import {
  ArrowRight,
  Bookmark,
  Briefcase,
  CheckCircle2,
  ExternalLink,
  FileText,
  Globe,
  Map,
  RefreshCw,
  Sparkles,
  Target,
  TrendingUp,
} from "lucide-react";
import { Card, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/dialog";
import { ErrorState, VerificationBadge } from "@/components/common/States";
import { ScoreRing } from "@/components/matches/ScoreRing";
import { api, ApiError } from "@/lib/api";
import { formatRelativeDate, safeExternalHref } from "@/lib/utils";
import type { DashboardOverview } from "@/types";

export default function DashboardOverviewPage() {
  const [data, setData] = useState<DashboardOverview | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const overview = await api.getDashboardOverview();
      setData(overview);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to load dashboard.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  if (loading) {
    return (
      <div className="space-y-6">
        <Skeleton className="h-14 w-72" />
        <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-5">
          <Skeleton className="h-32" />
          <Skeleton className="h-32" />
          <Skeleton className="h-32" />
          <Skeleton className="h-32" />
        </div>
        <Skeleton className="h-64" />
      </div>
    );
  }

  if (error || !data) {
    return <ErrorState message={error || "Dashboard unavailable."} onRetry={load} />;
  }

  const bestHref = safeExternalHref(data.best_match?.job.apply_url);

  return (
    <div className="space-y-7">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-end sm:justify-between gap-4">
        <div>
          <Badge variant={data.profile_confirmed ? "success" : "cream"} className="mb-2">
            {data.profile_confirmed ? (
              <>
                <CheckCircle2 className="h-3.5 w-3.5" />
                Profile Confirmed
              </>
            ) : (
              "Review & Confirm Your Profile"
            )}
          </Badge>
          <h1 className="font-[var(--font-display)] text-3xl font-extrabold tracking-tight text-[#15213D]">
            Welcome, {data.candidate_name}
          </h1>
          <p className="mt-1 text-sm text-[#747B8B]">
            {data.location ? `${data.location} · ` : ""}
            {data.skills_count} verified skill(s) · AI mode:{" "}
            <span className="font-semibold text-[#15213D]">
              {data.integrations.llm_configured ? data.integrations.llm_provider : "Deterministic NLP"}
            </span>
          </p>
        </div>

        <div className="flex flex-wrap gap-2.5">
          <Link href="/dashboard/resume">
            <Button variant="secondary" size="sm">
              <FileText className="h-4 w-4" />
              {data.has_resume ? "Update Resume" : "Upload Resume"}
            </Button>
          </Link>
          <Link href="/dashboard/jobs">
            <Button size="sm">
              <Globe className="h-4 w-4" />
              Discover Live Jobs
            </Button>
          </Link>
        </div>
      </div>

      {/* KPI Row */}
      <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-5">
        <Link href="/dashboard/analysis" className="cm-card-interactive p-5 flex items-center justify-between gap-3">
          <div>
            <p className="text-xs font-semibold uppercase tracking-wider text-[#747B8B]">Resume Score</p>
            <p className="mt-1.5 font-[var(--font-display)] text-3xl font-extrabold text-[#15213D]">
              {data.resume_score != null ? Math.round(data.resume_score) : "—"}
              <span className="text-sm font-medium text-[#747B8B]">/100</span>
            </p>
            <p className="mt-1 text-xs text-[#0047FF] font-semibold">Internal quality index</p>
          </div>
          <div className="flex h-12 w-12 items-center justify-center rounded-2xl bg-[#EEF3FF] text-[#0047FF]">
            <Sparkles className="h-6 w-6" />
          </div>
        </Link>

        <Link href="/dashboard/recommended" className="cm-card-interactive p-5 flex items-center justify-between gap-3">
          <div>
            <p className="text-xs font-semibold uppercase tracking-wider text-[#747B8B]">Matched Jobs</p>
            <p className="mt-1.5 font-[var(--font-display)] text-3xl font-extrabold text-[#15213D]">
              {data.matched_jobs_count}
            </p>
            <p className="mt-1 text-xs text-[#747B8B]">{data.active_jobs_count} active verified listings</p>
          </div>
          <div className="flex h-12 w-12 items-center justify-center rounded-2xl bg-[#FFF8E7] border border-[#E9E7DD] text-[#0047FF]">
            <Target className="h-6 w-6" />
          </div>
        </Link>

        <Link href="/dashboard/saved" className="cm-card-interactive p-5 flex items-center justify-between gap-3">
          <div>
            <p className="text-xs font-semibold uppercase tracking-wider text-[#747B8B]">Saved Jobs</p>
            <p className="mt-1.5 font-[var(--font-display)] text-3xl font-extrabold text-[#15213D]">
              {data.saved_jobs_count}
            </p>
            <p className="mt-1 text-xs text-[#747B8B]">Bookmarked opportunities</p>
          </div>
          <div className="flex h-12 w-12 items-center justify-center rounded-2xl bg-[#E8F5EF] text-[#16845B]">
            <Bookmark className="h-6 w-6" />
          </div>
        </Link>

        <Link href="/dashboard/roadmap" className="cm-card-interactive p-5 flex items-center justify-between gap-3">
          <div>
            <p className="text-xs font-semibold uppercase tracking-wider text-[#747B8B]">Career Roadmap</p>
            <p className="mt-1.5 font-[var(--font-display)] text-xl font-extrabold text-[#15213D] truncate max-w-[140px]">
              {data.latest_roadmap ? data.latest_roadmap.target_role : "Not started"}
            </p>
            <p className="mt-1 text-xs text-[#747B8B]">
              {data.latest_roadmap ? "30 / 60 / 90-day plan" : "Generate your plan"}
            </p>
          </div>
          <div className="flex h-12 w-12 items-center justify-center rounded-2xl bg-[#FDF5E4] text-[#9A6B12]">
            <Map className="h-6 w-6" />
          </div>
        </Link>
      </div>

      {/* Best Career Match Spotlight */}
      {data.best_match ? (
        <div className="cm-electric-card p-6 sm:p-8 flex flex-col lg:flex-row lg:items-center justify-between gap-6">
          <div className="space-y-3 max-w-2xl">
            <Badge variant="inverse">
              <Target className="h-3.5 w-3.5" />
              Your Best Career Match
            </Badge>
            <h2 className="font-[var(--font-display)] text-2xl sm:text-3xl font-extrabold text-white">
              {data.best_match.job.title}
            </h2>
            <p className="text-white/85 text-sm">
              {data.best_match.job.company} · {data.best_match.job.location} ·{" "}
              {data.best_match.job.workplace_type}
              {data.best_match.job.salary ? ` · ${data.best_match.job.salary}` : ""}
            </p>
            <div className="flex flex-wrap gap-1.5 pt-1">
              {data.best_match.matched_skills.slice(0, 6).map((sk) => (
                <Badge key={sk} variant="inverse" className="text-[11px]">{sk}</Badge>
              ))}
            </div>
            <div className="flex flex-wrap gap-3 pt-2">
              <Link href="/dashboard/best-match">
                <Button variant="inverse" size="sm">
                  View Full Breakdown
                  <ArrowRight className="h-4 w-4" />
                </Button>
              </Link>
              {bestHref && (
                <a href={bestHref} target="_blank" rel="noopener noreferrer">
                  <Button variant="outlineInverse" size="sm">
                    Apply on Official Website
                    <ExternalLink className="h-3.5 w-3.5" />
                  </Button>
                </a>
              )}
            </div>
          </div>
          <ScoreRing score={data.best_match.match_score} size={112} strokeWidth={8} inverse />
        </div>
      ) : (
        <Card className="flex flex-col sm:flex-row sm:items-center justify-between gap-5">
          <div className="space-y-1.5 max-w-xl">
            <Badge variant="cream">Next Step</Badge>
            <h2 className="font-[var(--font-display)] text-xl font-bold text-[#15213D]">
              {!data.has_resume
                ? "Upload your resume to unlock personalized matching"
                : data.active_jobs_count === 0
                ? "Discover live verified jobs to match against your profile"
                : "Generate compatibility scores to find your Best Career Match"}
            </h2>
            <p className="text-sm text-[#747B8B]">
              {!data.has_resume
                ? "We parse PDF and DOCX resumes privately using NLP and extract your skills with evidence."
                : "Pull real roles from Greenhouse, Lever, Ashby, or any permitted employer career page."}
            </p>
          </div>
          <div className="flex flex-wrap gap-2.5 shrink-0">
            {!data.has_resume ? (
              <Link href="/dashboard/resume">
                <Button>Upload Resume</Button>
              </Link>
            ) : (
              <Link href="/dashboard/jobs">
                <Button>
                  <Briefcase className="h-4 w-4" />
                  Go to Find Jobs
                </Button>
              </Link>
            )}
          </div>
        </Card>
      )}

      {/* Lower Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        {/* Recent recommendations */}
        <Card className="lg:col-span-7">
          <CardHeader className="flex-row items-center justify-between gap-3">
            <div>
              <CardTitle>Recent Recommendations</CardTitle>
              <CardDescription>Top-ranked live matches from your latest run.</CardDescription>
            </div>
            <Link href="/dashboard/recommended" className="text-xs font-semibold text-[#0047FF] hover:underline shrink-0">
              View all
            </Link>
          </CardHeader>

          {data.recent_matches.length === 0 ? (
            <div className="rounded-2xl border border-dashed border-[#E9E7DD] p-8 text-center text-sm text-[#747B8B]">
              No matches generated yet. Discover live jobs and click &ldquo;Generate Matches&rdquo;.
            </div>
          ) : (
            <div className="space-y-3">
              {data.recent_matches.map((m) => (
                <Link
                  key={m.id}
                  href={`/dashboard/jobs/${m.job_id}`}
                  className="flex items-center justify-between gap-4 rounded-2xl border border-[#E9E7DD] bg-[#FFF8E7]/40 p-4 hover:border-[#0047FF]/40 transition-colors"
                >
                  <div className="min-w-0">
                    <div className="flex flex-wrap items-center gap-2 mb-1">
                      <span className="text-xs font-semibold text-[#747B8B]">{m.job.company}</span>
                      <VerificationBadge status={m.job.verification_status} />
                    </div>
                    <p className="font-[var(--font-display)] text-sm font-bold text-[#15213D] truncate">
                      {m.job.title}
                    </p>
                    <p className="text-xs text-[#747B8B] mt-0.5 truncate">
                      {m.job.location} · {m.matched_skills.length} matched · {m.missing_skills.length} missing
                    </p>
                  </div>
                  <ScoreRing score={m.match_score} size={50} strokeWidth={5} />
                </Link>
              ))}
            </div>
          )}
        </Card>

        {/* Right column: missing skills + discovery activity */}
        <div className="lg:col-span-5 space-y-6">
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2 text-lg">
                <TrendingUp className="h-5 w-5 text-[#0047FF]" />
                Top Missing Skills
              </CardTitle>
              <CardDescription>Skills requested in your top matches not yet confirmed on your profile.</CardDescription>
            </CardHeader>
            {data.top_missing_skills.length > 0 ? (
              <div className="flex flex-wrap gap-2">
                {data.top_missing_skills.map((sk) => (
                  <Badge key={sk} variant="warning">{sk}</Badge>
                ))}
              </div>
            ) : (
              <p className="text-sm text-[#747B8B]">
                Run matching against discovered jobs to highlight priority skill gaps.
              </p>
            )}
            <Link href="/dashboard/skills-gap" className="mt-4 inline-flex items-center gap-1.5 text-xs font-semibold text-[#0047FF] hover:underline">
              Open Career Growth Plan <ArrowRight className="h-3.5 w-3.5" />
            </Link>
          </Card>

          <Card>
            <CardHeader className="flex-row items-center justify-between gap-2">
              <div>
                <CardTitle className="text-lg">Latest Discovery Activity</CardTitle>
                <CardDescription>Recent public ATS &amp; career page runs.</CardDescription>
              </div>
              <button
                type="button"
                onClick={load}
                className="rounded-full border border-[#E9E7DD] p-2 text-[#747B8B] hover:text-[#0047FF] cursor-pointer"
                aria-label="Refresh overview"
              >
                <RefreshCw className="h-4 w-4" />
              </button>
            </CardHeader>
            {data.recent_discovery_runs.length === 0 ? (
              <p className="text-sm text-[#747B8B]">No discovery runs recorded yet.</p>
            ) : (
              <div className="space-y-2.5">
                {data.recent_discovery_runs.slice(0, 4).map((run) => (
                  <div
                    key={run.id}
                    className="flex items-center justify-between gap-2 rounded-xl border border-[#E9E7DD] bg-[#FAF9F5] px-3 py-2 text-xs"
                  >
                    <div className="min-w-0">
                      <p className="font-semibold text-[#15213D] truncate">
                        {run.source_platform} / {run.source_identifier}
                      </p>
                      <p className="text-[11px] text-[#747B8B]">
                        {formatRelativeDate(run.started_at)} · {run.jobs_saved} saved
                      </p>
                    </div>
                    <Badge
                      variant={
                        run.status === "success"
                          ? "success"
                          : run.status === "blocked"
                          ? "warning"
                          : "danger"
                      }
                      className="text-[10px] px-2 py-0.5"
                    >
                      {run.status}
                    </Badge>
                  </div>
                ))}
              </div>
            )}
          </Card>
        </div>
      </div>
    </div>
  );
}
