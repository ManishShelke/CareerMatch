"use client";

import React, { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { Award, BookOpen, ExternalLink, FolderGit2, TrendingUp } from "lucide-react";
import { Card, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Input, Label } from "@/components/ui/input";
import { Progress, Skeleton } from "@/components/ui/dialog";
import { ErrorState } from "@/components/common/States";
import { api, ApiError } from "@/lib/api";
import { safeExternalHref } from "@/lib/utils";
import type { GapAnalysisResponse } from "@/types";

export default function SkillsGapPage() {
  const [targetRole, setTargetRole] = useState("");
  const [data, setData] = useState<GapAnalysisResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const run = useCallback(async (role?: string) => {
    setLoading(true);
    setError(null);
    try {
      const res = await api.gapAnalysis({ target_role: role || undefined });
      setData(res);
      if (!role) setTargetRole(res.target_role);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not run skills gap analysis.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    run();
  }, [run]);

  return (
    <div className="space-y-7">
      <div className="flex flex-col sm:flex-row sm:items-end justify-between gap-4">
        <div>
          <Badge variant="electric" className="mb-2">Your Career Growth Plan</Badge>
          <h1 className="font-[var(--font-display)] text-3xl font-extrabold text-[#15213D]">
            Skills Gap Analysis
          </h1>
          <p className="mt-1 text-sm text-[#747B8B]">
            Clearly distinguishes skills extracted from your resume against skills requested by target roles.
          </p>
        </div>
        <Link href="/dashboard/roadmap">
          <Button size="sm">Build 30/60/90-Day Roadmap</Button>
        </Link>
      </div>

      {/* Role Selector */}
      <Card className="p-5">
        <form
          onSubmit={(e) => {
            e.preventDefault();
            run(targetRole);
          }}
          className="flex flex-col sm:flex-row sm:items-end gap-3"
        >
          <div className="flex-1">
            <Label htmlFor="gap-role">Target Role</Label>
            <Input
              id="gap-role"
              value={targetRole}
              onChange={(e) => setTargetRole(e.target.value)}
              placeholder="e.g. Backend Engineer, Full Stack Developer, Data Engineer, ML Engineer"
            />
          </div>
          <Button type="submit" loading={loading}>
            Analyze Gaps
          </Button>
        </form>
      </Card>

      {loading ? (
        <div className="space-y-5">
          <Skeleton className="h-36" />
          <Skeleton className="h-64" />
        </div>
      ) : error || !data ? (
        <ErrorState message={error || "Unavailable"} onRetry={() => run(targetRole)} />
      ) : (
        <>
          <Card className="space-y-3">
            <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2">
              <div>
                <p className="text-xs font-bold uppercase tracking-wider text-[#747B8B]">
                  Role Skill Coverage — {data.target_role}
                </p>
                <p className="text-sm text-[#747B8B] mt-0.5">{data.data_note}</p>
              </div>
              <span className="font-[var(--font-display)] text-3xl font-extrabold text-[#0047FF]">
                {Math.round(data.coverage_percent)}%
              </span>
            </div>
            <Progress value={data.coverage_percent} />
          </Card>

          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            <Card>
              <CardHeader>
                <CardTitle className="text-lg text-[#16845B]">
                  Skills Found in Your Resume ({data.existing_skills.length})
                </CardTitle>
                <CardDescription>Verified from your uploaded document or confirmed profile edits.</CardDescription>
              </CardHeader>
              {data.existing_skills.length > 0 ? (
                <div className="flex flex-wrap gap-2">
                  {data.existing_skills.map((s) => (
                    <Badge key={s} variant="success">{s}</Badge>
                  ))}
                </div>
              ) : (
                <p className="text-sm text-[#747B8B]">Upload your resume to populate verified skills.</p>
              )}
            </Card>

            <Card>
              <CardHeader>
                <CardTitle className="text-lg flex items-center gap-2 text-[#9A6B12]">
                  <TrendingUp className="h-5 w-5" />
                  Missing &amp; High-Priority Skills ({data.missing_skills.length})
                </CardTitle>
                <CardDescription>Market/system suggestions—not skills currently claimed on your resume.</CardDescription>
              </CardHeader>
              <div className="space-y-2.5 max-h-80 overflow-y-auto pr-1">
                {data.missing_skills.map((m) => (
                  <div key={m.skill} className="flex items-center justify-between gap-3 rounded-xl border border-[#E9E7DD] bg-[#FFF8E7]/50 px-3.5 py-2.5 text-xs">
                    <div>
                      <p className="font-bold text-[#15213D]">{m.skill}</p>
                      <p className="text-[#747B8B]">{m.category}</p>
                    </div>
                    <Badge variant={m.priority === "high" ? "danger" : m.priority === "medium" ? "warning" : "outline"}>
                      {m.priority}
                    </Badge>
                  </div>
                ))}
              </div>
            </Card>
          </div>

          {/* Learning Resources & Certifications */}
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            <Card>
              <CardHeader>
                <CardTitle className="text-lg flex items-center gap-2">
                  <BookOpen className="h-5 w-5 text-[#0047FF]" />
                  Verified Official Learning Resources
                </CardTitle>
              </CardHeader>
              <div className="space-y-2.5">
                {data.learning_resources.length > 0 ? (
                  data.learning_resources.map((r) => {
                    const href = safeExternalHref(r.url);
                    return (
                      <a
                        key={r.url}
                        href={href || "#"}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="flex items-center justify-between gap-3 rounded-2xl border border-[#E9E7DD] bg-[#FAF9F5] p-3.5 hover:border-[#0047FF] transition-colors text-sm"
                      >
                        <div>
                          <p className="font-semibold text-[#15213D]">{r.title}</p>
                          <p className="text-xs text-[#747B8B]">{r.skill} · official documentation</p>
                        </div>
                        <ExternalLink className="h-4 w-4 text-[#0047FF] shrink-0" />
                      </a>
                    );
                  })
                ) : (
                  <p className="text-sm text-[#747B8B]">No resource links needed for remaining gaps.</p>
                )}
              </div>
            </Card>

            <div className="space-y-6">
              <Card>
                <CardHeader>
                  <CardTitle className="text-lg flex items-center gap-2">
                    <Award className="h-5 w-5 text-[#0047FF]" />
                    Relevant Industry Certifications
                  </CardTitle>
                  <CardDescription>Well-known official certifications tied directly to your skill gaps.</CardDescription>
                </CardHeader>
                {data.recommended_certifications.length > 0 ? (
                  <ul className="space-y-2 text-sm text-[#15213D]">
                    {data.recommended_certifications.map((c, i) => (
                      <li key={i} className="rounded-xl bg-[#FFF8E7]/70 border border-[#E9E7DD] px-3.5 py-2.5 text-xs">
                        {c}
                      </li>
                    ))}
                  </ul>
                ) : (
                  <p className="text-sm text-[#747B8B]">
                    Hands-on portfolio projects provide stronger signal than general certificates for your current gaps.
                  </p>
                )}
              </Card>

              <Card>
                <CardHeader>
                  <CardTitle className="text-lg flex items-center gap-2">
                    <FolderGit2 className="h-5 w-5 text-[#0047FF]" />
                    Suggested Practical Projects
                  </CardTitle>
                </CardHeader>
                <div className="space-y-3">
                  {data.suggested_projects.map((p, i) => (
                    <div key={i} className="rounded-2xl border border-[#E9E7DD] bg-white p-4 space-y-1.5">
                      <div className="flex items-center justify-between gap-2">
                        <p className="font-[var(--font-display)] text-sm font-bold text-[#15213D]">{p.title}</p>
                        <Badge variant="cream" className="text-[10px]">{p.difficulty}</Badge>
                      </div>
                      <p className="text-xs text-[#747B8B] leading-relaxed">{p.description}</p>
                    </div>
                  ))}
                </div>
              </Card>
            </div>
          </div>
        </>
      )}
    </div>
  );
}
