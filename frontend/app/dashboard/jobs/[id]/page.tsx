"use client";

import React, { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { useParams } from "next/navigation";
import {
  ArrowLeft,
  Bookmark,
  BookmarkCheck,
  Briefcase,
  Building2,
  Calendar,
  ExternalLink,
  MapPin,
  Wallet,
} from "lucide-react";
import { Card, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/dialog";
import { ErrorState, VerificationBadge } from "@/components/common/States";
import { MatchBreakdownPanel } from "@/components/matches/MatchBreakdownPanel";
import { ScoreRing } from "@/components/matches/ScoreRing";
import { useAuth } from "@/hooks/useAuth";
import { useToast } from "@/hooks/useToast";
import { api, ApiError } from "@/lib/api";
import {
  formatDate,
  formatExperience,
  formatPlatformLabel,
  safeExternalHref,
} from "@/lib/utils";
import type { Job, JobMatch } from "@/types";

export default function JobDetailPage() {
  const params = useParams();
  const jobId = Number(params?.id);
  const { user } = useAuth();
  const { toast } = useToast();

  const [job, setJob] = useState<Job | null>(null);
  const [match, setMatch] = useState<JobMatch | null>(null);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    if (!jobId || Number.isNaN(jobId)) {
      setError("Invalid job ID.");
      setLoading(false);
      return;
    }
    setLoading(true);
    setError(null);
    try {
      const detail = await api.getJob(jobId);
      setJob(detail);
      if (user) {
        try {
          const m = await api.getMatchExplanation(jobId);
          setMatch(m);
        } catch {
          setMatch(null);
        }
      }
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not load job details.");
    } finally {
      setLoading(false);
    }
  }, [jobId, user]);

  useEffect(() => {
    load();
  }, [load]);

  const toggleSave = async () => {
    if (!job || !user) return;
    setSaving(true);
    try {
      if (job.is_saved) {
        await api.deleteSavedJob(job.id);
        toast("Removed from saved jobs", { variant: "info" });
      } else {
        await api.saveJob(job.id);
        toast("Job saved!", { variant: "success" });
      }
      setJob({ ...job, is_saved: !job.is_saved });
    } catch (err) {
      toast("Error", { description: err instanceof ApiError ? err.message : "Action failed.", variant: "error" });
    } finally {
      setSaving(false);
    }
  };

  if (loading) {
    return (
      <div className="space-y-6">
        <Skeleton className="h-10 w-40" />
        <Skeleton className="h-44" />
        <Skeleton className="h-80" />
      </div>
    );
  }

  if (error || !job) {
    return <ErrorState message={error || "Job not found."} onRetry={load} />;
  }

  const applyHref = safeExternalHref(job.apply_url);
  const sourceHref = safeExternalHref(job.source_url);

  return (
    <div className="space-y-6">
      <Link
        href="/dashboard/jobs"
        className="inline-flex items-center gap-1.5 text-sm font-semibold text-[#747B8B] hover:text-[#0047FF]"
      >
        <ArrowLeft className="h-4 w-4" />
        Back to Jobs
      </Link>

      {/* Header Card */}
      <Card className="p-6 sm:p-8 flex flex-col lg:flex-row lg:items-center justify-between gap-6">
        <div className="space-y-3 min-w-0">
          <div className="flex flex-wrap items-center gap-2">
            <Badge variant="outline">
              <Building2 className="h-3.5 w-3.5" />
              {job.company}
            </Badge>
            <VerificationBadge status={job.verification_status} lastVerifiedAt={job.last_verified_at} />
            <Badge variant="cream">{formatPlatformLabel(job.source_platform)}</Badge>
          </div>
          <h1 className="font-[var(--font-display)] text-2xl sm:text-3xl font-extrabold text-[#15213D]">
            {job.title}
          </h1>
          <div className="flex flex-wrap gap-2 text-xs">
            <Badge variant="outline"><MapPin className="h-3 w-3" />{job.location}</Badge>
            <Badge variant="outline"><Briefcase className="h-3 w-3" />{job.employment_type} · {job.workplace_type}</Badge>
            <Badge variant="outline">{formatExperience(job.experience_min, job.experience_max)}</Badge>
            {job.salary && <Badge variant="electric"><Wallet className="h-3 w-3" />{job.salary}</Badge>}
            <Badge variant="muted"><Calendar className="h-3 w-3" />Verified {formatDate(job.last_verified_at)}</Badge>
          </div>
          <div className="flex flex-wrap gap-3 pt-2">
            {applyHref && (
              <a href={applyHref} target="_blank" rel="noopener noreferrer">
                <Button>
                  Apply on Official Website
                  <ExternalLink className="h-4 w-4" />
                </Button>
              </a>
            )}
            {user && (
              <Button variant="secondary" loading={saving} onClick={toggleSave}>
                {job.is_saved ? <BookmarkCheck className="h-4 w-4 text-[#0047FF]" /> : <Bookmark className="h-4 w-4" />}
                {job.is_saved ? "Saved" : "Save Job"}
              </Button>
            )}
            <Link href="/dashboard/resume">
              <Button variant="cream">Improve My Resume</Button>
            </Link>
          </div>
        </div>

        {match && (
          <div className="flex flex-col items-center gap-2 shrink-0 rounded-3xl bg-[#FFF8E7] border border-[#E9E7DD] px-6 py-5">
            <ScoreRing score={match.match_score} size={92} strokeWidth={7} />
            <span className="text-xs font-bold text-[#15213D]">Compatibility Score</span>
          </div>
        )}
      </Card>

      {/* Match Breakdown */}
      {match && (
        <Card>
          <CardHeader>
            <CardTitle>Your Candidate Compatibility Breakdown</CardTitle>
            <CardDescription>{match.explanation.summary}</CardDescription>
          </CardHeader>
          <MatchBreakdownPanel match={match} />
        </Card>
      )}

      {/* Skills */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        <Card>
          <CardHeader>
            <CardTitle className="text-lg">Required Skills</CardTitle>
          </CardHeader>
          <div className="flex flex-wrap gap-2">
            {job.required_skills.length > 0 ? (
              job.required_skills.map((s) => <Badge key={s} variant="electric">{s}</Badge>)
            ) : (
              <span className="text-sm text-[#747B8B]">No specific canonical skills extracted.</span>
            )}
          </div>
        </Card>
        <Card>
          <CardHeader>
            <CardTitle className="text-lg">Preferred / Nice-to-Have Skills</CardTitle>
          </CardHeader>
          <div className="flex flex-wrap gap-2">
            {job.preferred_skills.length > 0 ? (
              job.preferred_skills.map((s) => <Badge key={s} variant="cream">{s}</Badge>)
            ) : (
              <span className="text-sm text-[#747B8B]">None explicitly separated in posting.</span>
            )}
          </div>
        </Card>
      </div>

      {/* Responsibilities & Qualifications */}
      {(job.responsibilities.length > 0 || job.required_qualifications.length > 0) && (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          {job.responsibilities.length > 0 && (
            <Card>
              <CardHeader><CardTitle className="text-lg">Key Responsibilities</CardTitle></CardHeader>
              <ul className="space-y-2 text-sm text-[#15213D]">
                {job.responsibilities.map((r, i) => <li key={i}>• {r}</li>)}
              </ul>
            </Card>
          )}
          {job.required_qualifications.length > 0 && (
            <Card>
              <CardHeader><CardTitle className="text-lg">Required Qualifications</CardTitle></CardHeader>
              <ul className="space-y-2 text-sm text-[#15213D]">
                {job.required_qualifications.map((q, i) => <li key={i}>• {q}</li>)}
              </ul>
            </Card>
          )}
        </div>
      )}

      {/* Full Description */}
      <Card>
        <CardHeader>
          <CardTitle className="text-lg">Full Job Description</CardTitle>
          <CardDescription>
            Retrieved {formatDate(job.retrieved_at)} · Source:{" "}
            {sourceHref ? (
              <a href={sourceHref} target="_blank" rel="noopener noreferrer" className="text-[#0047FF] hover:underline">
                {sourceHref}
              </a>
            ) : (
              job.source_url
            )}
          </CardDescription>
        </CardHeader>
        <div className="whitespace-pre-wrap text-sm text-[#15213D] leading-relaxed">
          {job.description}
        </div>
      </Card>
    </div>
  );
}
