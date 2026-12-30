"use client";

import React, { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { Compass, GitCompare, RefreshCw, Sparkles } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Dialog, Skeleton } from "@/components/ui/dialog";
import { Select } from "@/components/ui/input";
import { EmptyState, ErrorState } from "@/components/common/States";
import { JobCard } from "@/components/jobs/JobCard";
import { useToast } from "@/hooks/useToast";
import { api, ApiError } from "@/lib/api";
import type { Job, JobMatch, MatchCompareResponse } from "@/types";

export default function RecommendedJobsPage() {
  const { toast } = useToast();
  const [matches, setMatches] = useState<JobMatch[]>([]);
  const [sortBy, setSortBy] = useState("score");
  const [minScore, setMinScore] = useState(0);
  const [loading, setLoading] = useState(true);
  const [generating, setGenerating] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [savingId, setSavingId] = useState<number | null>(null);

  const [selectedIds, setSelectedIds] = useState<number[]>([]);
  const [compareData, setCompareData] = useState<MatchCompareResponse | null>(null);
  const [comparing, setComparing] = useState(false);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const list = await api.listMatches(minScore, sortBy);
      setMatches(list);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not load recommendations.");
    } finally {
      setLoading(false);
    }
  }, [minScore, sortBy]);

  useEffect(() => {
    load();
  }, [load]);

  const regenerate = async () => {
    setGenerating(true);
    try {
      const res = await api.generateMatches(true);
      toast("Recommendations refreshed", { description: res.message, variant: "success" });
      await load();
    } catch (err) {
      toast("Matching failed", {
        description: err instanceof ApiError ? err.message : "Could not compute matches.",
        variant: "error",
      });
    } finally {
      setGenerating(false);
    }
  };

  const toggleSave = async (job: Job) => {
    setSavingId(job.id);
    try {
      if (job.is_saved) {
        await api.deleteSavedJob(job.id);
      } else {
        await api.saveJob(job.id);
      }
      setMatches((prev) =>
        prev.map((m) =>
          m.job_id === job.id ? { ...m, job: { ...m.job, is_saved: !m.job.is_saved } } : m
        )
      );
    } catch (err) {
      toast("Error", { description: err instanceof ApiError ? err.message : "Action failed.", variant: "error" });
    } finally {
      setSavingId(null);
    }
  };

  const toggleSelect = (jobId: number) => {
    setSelectedIds((prev) =>
      prev.includes(jobId)
        ? prev.filter((id) => id !== jobId)
        : prev.length >= 4
        ? prev
        : [...prev, jobId]
    );
  };

  const runCompare = async () => {
    if (selectedIds.length < 2) return;
    setComparing(true);
    try {
      const res = await api.compareJobs(selectedIds);
      setCompareData(res);
    } catch (err) {
      toast("Comparison failed", { description: err instanceof ApiError ? err.message : "Error.", variant: "error" });
    } finally {
      setComparing(false);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-end justify-between gap-4">
        <div>
          <h1 className="font-[var(--font-display)] text-3xl font-extrabold text-[#15213D]">
            Recommended Jobs
          </h1>
          <p className="mt-1 text-sm text-[#747B8B]">
            Ranked by explainable hybrid compatibility across skills, semantic relevance, experience, and preferences.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2.5">
          {selectedIds.length >= 2 && (
            <Button variant="cream" size="sm" loading={comparing} onClick={runCompare}>
              <GitCompare className="h-4 w-4 text-[#0047FF]" />
              Compare ({selectedIds.length})
            </Button>
          )}
          <Button size="sm" loading={generating} onClick={regenerate}>
            <RefreshCw className="h-4 w-4" />
            Recalculate Matches
          </Button>
        </div>
      </div>

      {/* Controls */}
      <div className="cm-card p-4 flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div className="flex flex-wrap items-center gap-2 text-xs text-[#747B8B]">
          <Sparkles className="h-4 w-4 text-[#0047FF]" />
          <span>Select 2–4 jobs using checkboxes to compare matched skills and gaps side by side.</span>
        </div>
        <div className="flex items-center gap-2">
          <Select value={String(minScore)} onChange={(e) => setMinScore(Number(e.target.value))} className="h-9 w-36 text-xs">
            <option value="0">All scores</option>
            <option value="40">40+ score</option>
            <option value="60">60+ score</option>
            <option value="75">75+ score</option>
          </Select>
          <Select value={sortBy} onChange={(e) => setSortBy(e.target.value)} className="h-9 w-40 text-xs">
            <option value="score">Highest Match</option>
            <option value="newest">Newest Posted</option>
            <option value="salary">Highest Salary</option>
          </Select>
        </div>
      </div>

      {loading ? (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
          <Skeleton className="h-64" />
          <Skeleton className="h-64" />
        </div>
      ) : error ? (
        <ErrorState message={error} onRetry={load} />
      ) : matches.length === 0 ? (
        <EmptyState
          icon={<Compass className="h-6 w-6" />}
          title="No recommendations computed yet"
          description="Upload your resume and discover verified live jobs first, then click 'Recalculate Matches' to score every opportunity."
          action={
            <>
              <Link href="/dashboard/jobs">
                <Button variant="secondary">Find Jobs</Button>
              </Link>
              <Button onClick={regenerate} loading={generating}>Generate Matches</Button>
            </>
          }
        />
      ) : (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
          {matches.map((m, idx) => (
            <JobCard
              key={m.id}
              job={m.job}
              matchScore={m.match_score}
              matchedSkills={m.matched_skills}
              missingSkills={m.missing_skills}
              highlighted={idx === 0 && sortBy === "score"}
              onSaveToggle={toggleSave}
              saving={savingId === m.job_id}
              selectable
              selected={selectedIds.includes(m.job_id)}
              onSelectToggle={toggleSelect}
            />
          ))}
        </div>
      )}

      {/* Compare Dialog */}
      <Dialog
        open={compareData !== null}
        onClose={() => setCompareData(null)}
        title="Compare Selected Opportunities"
        description="Side-by-side breakdown of scores, shared matched skills, and remaining skill gaps."
        maxWidth="max-w-4xl"
      >
        {compareData && (
          <div className="space-y-5">
            {compareData.shared_matched_skills.length > 0 && (
              <div>
                <p className="text-xs font-bold uppercase tracking-wider text-[#16845B] mb-2">
                  Shared Strengths Across Selected Roles
                </p>
                <div className="flex flex-wrap gap-1.5">
                  {compareData.shared_matched_skills.map((sk) => (
                    <Badge key={sk} variant="success">{sk}</Badge>
                  ))}
                </div>
              </div>
            )}

            <div className="overflow-x-auto">
              <table className="w-full text-left border-collapse text-xs">
                <thead>
                  <tr className="border-b border-[#E9E7DD] text-[#747B8B]">
                    <th className="py-2.5 pr-4">Role / Company</th>
                    <th className="py-2.5 px-3">Score</th>
                    <th className="py-2.5 px-3">Location</th>
                    <th className="py-2.5 px-3">Salary</th>
                    <th className="py-2.5 pl-3">Missing Skills</th>
                  </tr>
                </thead>
                <tbody>
                  {compareData.matches.map((m) => (
                    <tr key={m.job_id} className="border-b border-[#E9E7DD]/60 align-top">
                      <td className="py-3 pr-4">
                        <p className="font-bold text-[#15213D]">{m.job.title}</p>
                        <p className="text-[#747B8B]">{m.job.company}</p>
                      </td>
                      <td className="py-3 px-3 font-extrabold text-[#0047FF]">{Math.round(m.match_score)}/100</td>
                      <td className="py-3 px-3">{m.job.location}</td>
                      <td className="py-3 px-3">{m.job.salary || "Not published"}</td>
                      <td className="py-3 pl-3">
                        <div className="flex flex-wrap gap-1">
                          {m.missing_skills.length > 0
                            ? m.missing_skills.map((s) => <Badge key={s} variant="warning" className="text-[10px] px-2 py-0">{s}</Badge>)
                            : <span className="text-[#16845B] font-semibold">None</span>}
                        </div>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        )}
      </Dialog>
    </div>
  );
}
