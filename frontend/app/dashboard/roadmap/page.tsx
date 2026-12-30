"use client";

import React, { useCallback, useEffect, useState } from "react";
import { Calendar, CheckCircle2, ExternalLink, Map, Sparkles } from "lucide-react";
import { Card, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Input, Label } from "@/components/ui/input";
import { Skeleton } from "@/components/ui/dialog";
import { EmptyState, ErrorState } from "@/components/common/States";
import { useToast } from "@/hooks/useToast";
import { api, ApiError } from "@/lib/api";
import { formatDate, safeExternalHref } from "@/lib/utils";
import type { CareerRoadmap } from "@/types";

export default function CareerRoadmapPage() {
  const { toast } = useToast();
  const [roadmaps, setRoadmaps] = useState<CareerRoadmap[]>([]);
  const [active, setActive] = useState<CareerRoadmap | null>(null);
  const [targetRole, setTargetRole] = useState("Full Stack Engineer");
  const [hoursPerWeek, setHoursPerWeek] = useState(10);
  const [loading, setLoading] = useState(true);
  const [generating, setGenerating] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const list = await api.getRoadmaps();
      setRoadmaps(list);
      setActive(list[0] || null);
      if (list[0]) setTargetRole(list[0].target_role);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not load roadmaps.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  const generate = async (e: React.FormEvent) => {
    e.preventDefault();
    setGenerating(true);
    try {
      const created = await api.createRoadmap({
        target_role: targetRole.trim() || undefined,
        hours_per_week: hoursPerWeek,
        use_llm: true,
      });
      setRoadmaps((prev) => [created, ...prev]);
      setActive(created);
      toast("30/60/90-day roadmap generated!", { variant: "success" });
    } catch (err) {
      toast("Failed to generate roadmap", {
        description: err instanceof ApiError ? err.message : "Please try again.",
        variant: "error",
      });
    } finally {
      setGenerating(false);
    }
  };

  return (
    <div className="space-y-7">
      <div>
        <h1 className="font-[var(--font-display)] text-3xl font-extrabold text-[#15213D]">
          Career Roadmap
        </h1>
        <p className="mt-1 text-sm text-[#747B8B]">
          Personalized 30-day, 60-day, and 90-day learning plan anchored to real skill gaps.
        </p>
      </div>

      {/* Generator Form */}
      <Card className="p-5 sm:p-6">
        <form onSubmit={generate} className="grid grid-cols-1 sm:grid-cols-12 gap-3 items-end">
          <div className="sm:col-span-6">
            <Label htmlFor="rm-role">Target Role</Label>
            <Input
              id="rm-role"
              value={targetRole}
              onChange={(e) => setTargetRole(e.target.value)}
              placeholder="Backend Engineer, ML Engineer, Full Stack Engineer..."
            />
          </div>
          <div className="sm:col-span-3">
            <Label htmlFor="rm-hrs">Study Hours / Week</Label>
            <Input
              id="rm-hrs"
              type="number"
              min={2}
              max={50}
              value={hoursPerWeek}
              onChange={(e) => setHoursPerWeek(Number(e.target.value) || 10)}
            />
          </div>
          <div className="sm:col-span-3">
            <Button type="submit" className="w-full" loading={generating}>
              <Sparkles className="h-4 w-4" />
              Generate Plan
            </Button>
          </div>
        </form>
      </Card>

      {loading ? (
        <Skeleton className="h-80" />
      ) : error ? (
        <ErrorState message={error} onRetry={load} />
      ) : !active ? (
        <EmptyState
          icon={<Map className="h-6 w-6" />}
          title="No career roadmap generated yet"
          description="Enter your target role above and click 'Generate Plan' to create a structured 30/60/90-day learning roadmap with weekly tasks and official docs."
        />
      ) : (
        <div className="space-y-6">
          {/* History switcher */}
          {roadmaps.length > 1 && (
            <div className="flex flex-wrap gap-2">
              {roadmaps.map((rm) => (
                <button
                  key={rm.id}
                  type="button"
                  onClick={() => setActive(rm)}
                  className={`rounded-full border px-3.5 py-1.5 text-xs font-semibold cursor-pointer ${
                    active.id === rm.id
                      ? "border-[#0047FF] bg-[#0047FF] text-white"
                      : "border-[#E9E7DD] bg-white text-[#15213D]"
                  }`}
                >
                  {rm.target_role} · {formatDate(rm.generated_at)}
                </button>
              ))}
            </div>
          )}

          {/* Provenance summary */}
          <Card className="grid grid-cols-1 md:grid-cols-2 gap-5">
            <div>
              <p className="text-xs font-bold uppercase tracking-wider text-[#16845B] mb-2">
                From Your Resume (Verified)
              </p>
              <div className="flex flex-wrap gap-1.5">
                {active.existing_skills_from_resume.length > 0 ? (
                  active.existing_skills_from_resume.map((s) => (
                    <Badge key={s} variant="success">{s}</Badge>
                  ))
                ) : (
                  <span className="text-xs text-[#747B8B]">None confirmed yet.</span>
                )}
              </div>
            </div>
            <div>
              <p className="text-xs font-bold uppercase tracking-wider text-[#0047FF] mb-2">
                Suggested Focus Skills (Plan Target)
              </p>
              <div className="flex flex-wrap gap-1.5">
                {active.suggested_target_skills.map((s) => (
                  <Badge key={s} variant="electric">{s}</Badge>
                ))}
              </div>
            </div>
            <p className="md:col-span-2 text-[11px] text-[#747B8B] border-t border-[#E9E7DD] pt-3">
              {active.disclaimer}
            </p>
          </Card>

          {/* 30 / 60 / 90 Phases */}
          <div className="space-y-6">
            {active.phases.map((phase, pIdx) => (
              <Card key={phase.phase} className={pIdx === 0 ? "border-[#0047FF]/40" : ""}>
                <CardHeader className="flex-row flex-wrap items-center justify-between gap-3">
                  <div>
                    <Badge variant={pIdx === 0 ? "electricSolid" : "cream"} className="mb-2">
                      <Calendar className="h-3.5 w-3.5" />
                      {phase.phase}
                    </Badge>
                    <CardTitle>{phase.goal}</CardTitle>
                  </div>
                  <div className="flex flex-wrap gap-1.5">
                    {phase.focus_skills.map((sk) => (
                      <Badge key={sk} variant="electric">{sk}</Badge>
                    ))}
                  </div>
                </CardHeader>

                <div className="grid grid-cols-1 md:grid-cols-2 gap-4 mb-5">
                  {phase.weekly_plan.map((wk) => (
                    <div key={wk.week} className="rounded-2xl border border-[#E9E7DD] bg-[#FFF8E7]/50 p-4 space-y-2">
                      <div className="flex items-center justify-between gap-2">
                        <span className="text-xs font-extrabold text-[#0047FF]">{wk.week}</span>
                        <span className="text-[11px] text-[#747B8B] font-mono">{wk.hours} hrs</span>
                      </div>
                      <p className="text-sm font-bold text-[#15213D]">{wk.focus}</p>
                      <ul className="space-y-1 text-xs text-[#747B8B]">
                        {wk.tasks.map((t, i) => (
                          <li key={i}>• {t}</li>
                        ))}
                      </ul>
                    </div>
                  ))}
                </div>

                <div className="rounded-2xl bg-[#E8F5EF]/60 border border-[#16845B]/25 p-4">
                  <p className="text-xs font-bold uppercase tracking-wider text-[#16845B] mb-2">
                    Milestone Deliverables
                  </p>
                  <ul className="space-y-1.5 text-xs text-[#15213D]">
                    {phase.deliverables.map((d, i) => (
                      <li key={i} className="flex items-start gap-2">
                        <CheckCircle2 className="h-3.5 w-3.5 text-[#16845B] shrink-0 mt-0.5" />
                        <span>{d}</span>
                      </li>
                    ))}
                  </ul>
                </div>
              </Card>
            ))}
          </div>

          {active.learning_resources.length > 0 && (
            <Card>
              <CardHeader>
                <CardTitle className="text-lg">Official Documentation References</CardTitle>
              </CardHeader>
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                {active.learning_resources.map((r) => (
                  <a
                    key={r.url}
                    href={safeExternalHref(r.url) || "#"}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="flex items-center justify-between gap-2 rounded-xl border border-[#E9E7DD] bg-[#FAF9F5] px-4 py-3 text-xs hover:border-[#0047FF]"
                  >
                    <span className="font-semibold text-[#15213D] truncate">{r.title}</span>
                    <ExternalLink className="h-3.5 w-3.5 text-[#0047FF] shrink-0" />
                  </a>
                ))}
              </div>
            </Card>
          )}
        </div>
      )}
    </div>
  );
}
