"use client";

import React, { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import {
  AlertCircle,
  CheckCircle2,
  FileText,
  Info,
  Lightbulb,
  RefreshCw,
  XCircle,
} from "lucide-react";
import { Card, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Progress, Skeleton } from "@/components/ui/dialog";
import { EmptyState, ErrorState } from "@/components/common/States";
import { ScoreRing } from "@/components/matches/ScoreRing";
import { useToast } from "@/hooks/useToast";
import { api, ApiError } from "@/lib/api";
import { formatDate } from "@/lib/utils";
import type { Resume, ResumeAnalysis } from "@/types";

const DIM_LABELS: Record<string, string> = {
  completeness: "Resume Completeness",
  skill_coverage: "Skill Coverage",
  experience_relevance: "Experience Relevance",
  project_relevance: "Project Relevance",
  education_relevance: "Education Relevance",
  readability: "Readability",
  ats_friendly_structure: "ATS-Friendly Structure",
};

export default function ResumeAnalysisPage() {
  const { toast } = useToast();
  const [resume, setResume] = useState<Resume | null>(null);
  const [analysis, setAnalysis] = useState<ResumeAnalysis | null>(null);
  const [loading, setLoading] = useState(true);
  const [running, setRunning] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const list = await api.listResumes();
      const latest = list[0] || null;
      setResume(latest);
      setAnalysis(latest?.latest_analysis || null);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not load analysis.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  const rerun = async () => {
    if (!resume) return;
    setRunning(true);
    try {
      const fresh = await api.analyzeResume(resume.id);
      setAnalysis(fresh);
      toast("Resume analysis updated!", { variant: "success" });
    } catch (err) {
      toast("Analysis failed", {
        description: err instanceof ApiError ? err.message : "Please try again.",
        variant: "error",
      });
    } finally {
      setRunning(false);
    }
  };

  if (loading) {
    return (
      <div className="space-y-6">
        <Skeleton className="h-14 w-64" />
        <Skeleton className="h-44" />
        <Skeleton className="h-72" />
      </div>
    );
  }

  if (error) return <ErrorState message={error} onRetry={load} />;

  if (!resume) {
    return (
      <EmptyState
        icon={<FileText className="h-6 w-6" />}
        title="No resume uploaded yet"
        description="Upload a PDF or DOCX resume to receive an explainable quality score, structural checks, and tailored recommendations."
        action={
          <Link href="/dashboard/resume">
            <Button>Upload Your Resume</Button>
          </Link>
        }
      />
    );
  }

  return (
    <div className="space-y-7">
      <div className="flex flex-col sm:flex-row sm:items-end justify-between gap-4">
        <div>
          <h1 className="font-[var(--font-display)] text-3xl font-extrabold text-[#15213D]">
            Resume Analysis
          </h1>
          <p className="mt-1 text-sm text-[#747B8B]">
            Evaluation of <span className="font-semibold text-[#15213D]">{resume.original_filename}</span>
            {analysis ? ` · Generated ${formatDate(analysis.generated_at)}` : ""}
          </p>
        </div>
        <Button variant="secondary" size="sm" loading={running} onClick={rerun}>
          <RefreshCw className="h-4 w-4" />
          Re-run Analysis
        </Button>
      </div>

      {!analysis ? (
        <EmptyState
          title="Analysis not generated yet"
          description="Run the evaluator to inspect strengths, gaps, and formatting checks."
          action={<Button onClick={rerun} loading={running}>Analyze Resume</Button>}
        />
      ) : (
        <>
          {/* Hero Score Card */}
          <div className="cm-electric-card p-7 sm:p-9 flex flex-col md:flex-row md:items-center justify-between gap-6">
            <div className="space-y-2.5 max-w-2xl">
              <Badge variant="inverse">Internal Quality Index · {analysis.analysis_method}</Badge>
              <h2 className="font-[var(--font-display)] text-2xl sm:text-3xl font-extrabold text-white">
                {analysis.overall_score >= 80
                  ? "Strong, well-structured resume foundation."
                  : analysis.overall_score >= 60
                  ? "Solid baseline with clear opportunities to sharpen impact."
                  : "High-leverage improvements available before applying."}
              </h2>
              <p className="text-xs text-white/85 flex items-start gap-2 leading-relaxed">
                <Info className="h-4 w-4 shrink-0 mt-0.5" />
                {analysis.disclaimer}
              </p>
            </div>
            <ScoreRing score={analysis.overall_score} size={118} strokeWidth={8} inverse />
          </div>

          {/* Dimension Scores */}
          <Card>
            <CardHeader>
              <CardTitle>Quality Dimension Breakdown</CardTitle>
              <CardDescription>Scored deterministically across seven structural and content dimensions.</CardDescription>
            </CardHeader>
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
              {Object.entries(analysis.dimension_scores).map(([key, value]) => (
                <div key={key} className="rounded-2xl border border-[#E9E7DD] bg-[#FFF8E7]/50 p-4 space-y-2">
                  <div className="flex items-center justify-between gap-2 text-xs font-semibold">
                    <span className="text-[#15213D]">{DIM_LABELS[key] || key}</span>
                    <span className="text-[#0047FF] font-bold">{Math.round(value)}/100</span>
                  </div>
                  <Progress
                    value={value}
                    indicatorClassName={
                      value >= 75 ? "bg-[#0047FF]" : value >= 50 ? "bg-[#16845B]" : "bg-[#D99A29]"
                    }
                  />
                </div>
              ))}
            </div>
          </Card>

          {/* Strengths & Weaknesses */}
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            <Card>
              <CardHeader>
                <CardTitle className="flex items-center gap-2 text-[#16845B]">
                  <CheckCircle2 className="h-5 w-5" />
                  Key Strengths
                </CardTitle>
              </CardHeader>
              <ul className="space-y-2.5 text-sm text-[#15213D]">
                {analysis.strengths.map((s, i) => (
                  <li key={i} className="rounded-xl bg-[#E8F5EF]/70 px-3.5 py-2.5">
                    {s}
                  </li>
                ))}
              </ul>
            </Card>
            <Card>
              <CardHeader>
                <CardTitle className="flex items-center gap-2 text-[#9A6B12]">
                  <AlertCircle className="h-5 w-5" />
                  Areas to Strengthen
                </CardTitle>
              </CardHeader>
              <ul className="space-y-2.5 text-sm text-[#15213D]">
                {analysis.weaknesses.map((w, i) => (
                  <li key={i} className="rounded-xl bg-[#FDF5E4]/80 px-3.5 py-2.5">
                    {w}
                  </li>
                ))}
              </ul>
            </Card>
          </div>

          {/* Recommendations with Reasons */}
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <Lightbulb className="h-5 w-5 text-[#0047FF]" />
                Explainable Recommendations
              </CardTitle>
              <CardDescription>Every suggestion includes the exact reason it was triggered.</CardDescription>
            </CardHeader>
            <div className="space-y-4">
              {analysis.recommendations.map((rec, i) => (
                <div key={i} className="rounded-2xl border border-[#E9E7DD] bg-white p-5 space-y-2">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <h3 className="font-[var(--font-display)] text-base font-bold text-[#15213D]">
                      {rec.title}
                    </h3>
                    <Badge
                      variant={
                        rec.priority === "high"
                          ? "danger"
                          : rec.priority === "medium"
                          ? "warning"
                          : "outline"
                      }
                    >
                      {rec.priority} priority
                    </Badge>
                  </div>
                  <p className="text-sm text-[#15213D]">{rec.recommendation}</p>
                  <p className="text-xs text-[#747B8B] bg-[#FFF8E7]/70 rounded-xl px-3 py-2 border border-[#E9E7DD]">
                    <span className="font-semibold text-[#15213D]">Why: </span>
                    {rec.reason}
                  </p>
                </div>
              ))}
            </div>
          </Card>

          {/* ATS-Friendly Structural Checks */}
          <Card>
            <CardHeader>
              <CardTitle>ATS-Friendly Structure Checklist</CardTitle>
              <CardDescription>
                General document hygiene checks—not affiliated with or predictive of any specific employer ATS.
              </CardDescription>
            </CardHeader>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
              {analysis.ats_checks.map((chk, i) => (
                <div key={i} className="flex items-start gap-3 rounded-2xl border border-[#E9E7DD] bg-[#FAF9F5] p-4">
                  {chk.passed ? (
                    <CheckCircle2 className="h-5 w-5 shrink-0 text-[#16845B] mt-0.5" />
                  ) : (
                    <XCircle className="h-5 w-5 shrink-0 text-[#C83E3B] mt-0.5" />
                  )}
                  <div>
                    <p className="text-sm font-semibold text-[#15213D]">{chk.check}</p>
                    <p className="text-xs text-[#747B8B] mt-0.5">{chk.detail}</p>
                  </div>
                </div>
              ))}
            </div>
          </Card>

          {/* Keywords & Suggested Skills */}
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            <Card>
              <CardHeader>
                <CardTitle className="text-lg">Missing Market Keywords</CardTitle>
                <CardDescription>From active discovered jobs in your database.</CardDescription>
              </CardHeader>
              {analysis.missing_keywords.length > 0 ? (
                <div className="flex flex-wrap gap-2">
                  {analysis.missing_keywords.map((kw) => (
                    <Badge key={kw} variant="warning">{kw}</Badge>
                  ))}
                </div>
              ) : (
                <p className="text-sm text-[#747B8B]">
                  Discover live jobs first to compare your resume against real market keywords.
                </p>
              )}
            </Card>
            <Card>
              <CardHeader>
                <CardTitle className="text-lg">Suggested Skills to Consider</CardTitle>
                <CardDescription>Only add skills to your resume once you genuinely build fluency.</CardDescription>
              </CardHeader>
              <div className="flex flex-wrap gap-2">
                {analysis.suggested_skills.map((sk) => (
                  <Badge key={sk} variant="electric">{sk}</Badge>
                ))}
              </div>
            </Card>
          </div>
        </>
      )}
    </div>
  );
}
