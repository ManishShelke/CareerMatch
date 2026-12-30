"use client";

import React from "react";
import Link from "next/link";
import {
  Bookmark,
  BookmarkCheck,
  Briefcase,
  Building2,
  Calendar,
  ExternalLink,
  MapPin,
  Wallet,
} from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { VerificationBadge } from "@/components/common/States";
import { ScoreRing } from "@/components/matches/ScoreRing";
import {
  cn,
  formatExperience,
  formatPlatformLabel,
  formatRelativeDate,
  safeExternalHref,
} from "@/lib/utils";
import type { Job } from "@/types";

interface JobCardProps {
  job: Job;
  matchScore?: number | null;
  matchedSkills?: string[];
  missingSkills?: string[];
  highlighted?: boolean;
  onSaveToggle?: (job: Job) => void;
  saving?: boolean;
  selectable?: boolean;
  selected?: boolean;
  onSelectToggle?: (jobId: number) => void;
}

export function JobCard({
  job,
  matchScore,
  matchedSkills,
  missingSkills,
  highlighted = false,
  onSaveToggle,
  saving = false,
  selectable = false,
  selected = false,
  onSelectToggle,
}: JobCardProps) {
  const effectiveScore = matchScore ?? job.match_score ?? null;
  const applyHref = safeExternalHref(job.apply_url);

  return (
    <article
      className={cn(
        "cm-card-interactive p-5 sm:p-6 flex flex-col gap-4",
        highlighted && "border-[#0047FF] ring-1 ring-[#0047FF]/20"
      )}
    >
      <div className="flex items-start justify-between gap-4">
        <div className="flex items-start gap-3.5 min-w-0">
          {selectable && onSelectToggle && (
            <input
              type="checkbox"
              checked={selected}
              onChange={() => onSelectToggle(job.id)}
              aria-label={`Select ${job.title} to compare`}
              className="mt-1.5 h-4 w-4 rounded border-[#E9E7DD] accent-[#0047FF] cursor-pointer"
            />
          )}
          <div className="flex h-12 w-12 shrink-0 items-center justify-center rounded-2xl border border-[#E9E7DD] bg-[#FFF8E7] text-[#0047FF] font-[var(--font-display)] font-extrabold text-base">
            {job.company.slice(0, 2).toUpperCase()}
          </div>
          <div className="min-w-0">
            <div className="flex flex-wrap items-center gap-2 mb-1">
              <span className="inline-flex items-center gap-1 text-xs font-semibold text-[#747B8B]">
                <Building2 className="h-3.5 w-3.5" />
                {job.company}
              </span>
              <VerificationBadge
                status={job.verification_status}
                lastVerifiedAt={job.last_verified_at}
              />
            </div>
            <Link
              href={`/dashboard/jobs/${job.id}`}
              className="block font-[var(--font-display)] text-lg font-bold text-[#15213D] hover:text-[#0047FF] transition-colors truncate sm:whitespace-normal"
            >
              {job.title}
            </Link>
          </div>
        </div>

        {effectiveScore != null && (
          <ScoreRing score={effectiveScore} size={58} strokeWidth={5} />
        )}
      </div>

      {/* Meta pills */}
      <div className="flex flex-wrap items-center gap-2 text-xs text-[#747B8B]">
        <Badge variant="outline">
          <MapPin className="h-3 w-3" />
          {job.location}
        </Badge>
        <Badge variant="cream">{job.workplace_type}</Badge>
        <Badge variant="outline">
          <Briefcase className="h-3 w-3" />
          {job.employment_type}
        </Badge>
        <Badge variant="outline">
          {formatExperience(job.experience_min, job.experience_max)}
        </Badge>
        {job.salary && (
          <Badge variant="electric">
            <Wallet className="h-3 w-3" />
            {job.salary}
          </Badge>
        )}
      </div>

      {/* Skills row */}
      {(matchedSkills?.length || job.required_skills.length > 0) && (
        <div className="flex flex-wrap gap-1.5">
          {(matchedSkills && matchedSkills.length > 0
            ? matchedSkills
            : job.required_skills
          )
            .slice(0, 6)
            .map((sk) => (
              <Badge
                key={sk}
                variant={matchedSkills?.length ? "electric" : "outline"}
                className="text-[11px] px-2.5 py-0.5"
              >
                {sk}
              </Badge>
            ))}
          {missingSkills && missingSkills.slice(0, 2).map((sk) => (
            <Badge
              key={`miss-${sk}`}
              variant="warning"
              className="text-[11px] px-2.5 py-0.5"
            >
              Gap: {sk}
            </Badge>
          ))}
        </div>
      )}

      {/* Footer */}
      <div className="mt-auto pt-3 border-t border-[#E9E7DD] flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
        <div className="flex flex-wrap items-center gap-x-3 gap-y-1 text-[11px] text-[#747B8B]">
          <span className="inline-flex items-center gap-1">
            <Calendar className="h-3 w-3" />
            {job.published_at
              ? `Posted ${formatRelativeDate(job.published_at)}`
              : `Verified ${formatRelativeDate(job.last_verified_at)}`}
          </span>
          <span>•</span>
          <span>{formatPlatformLabel(job.source_platform)}</span>
        </div>

        <div className="flex items-center gap-2 shrink-0">
          {onSaveToggle && (
            <Button
              variant="secondary"
              size="sm"
              loading={saving}
              onClick={() => onSaveToggle(job)}
              aria-label={job.is_saved ? "Remove saved job" : "Save job"}
            >
              {job.is_saved ? (
                <>
                  <BookmarkCheck className="h-3.5 w-3.5 text-[#0047FF]" />
                  Saved
                </>
              ) : (
                <>
                  <Bookmark className="h-3.5 w-3.5" />
                  Save
                </>
              )}
            </Button>
          )}
          <Link href={`/dashboard/jobs/${job.id}`}>
            <Button variant="cream" size="sm">
              View Details
            </Button>
          </Link>
          {applyHref && (
            <a
              href={applyHref}
              target="_blank"
              rel="noopener noreferrer"
              className="inline-flex"
            >
              <Button size="sm">
                Apply
                <ExternalLink className="h-3.5 w-3.5" />
              </Button>
            </a>
          )}
        </div>
      </div>
    </article>
  );
}
