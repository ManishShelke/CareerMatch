"use client";

import React, { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import {
  Globe,
  Plus,
  RefreshCw,
  Search,
  Sparkles,
  SlidersHorizontal,
} from "lucide-react";
import { Card, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Dialog, Skeleton } from "@/components/ui/dialog";
import { Input, Label, Select } from "@/components/ui/input";
import { EmptyState, ErrorState } from "@/components/common/States";
import { JobCard } from "@/components/jobs/JobCard";
import { useAuth } from "@/hooks/useAuth";
import { useToast } from "@/hooks/useToast";
import { api, ApiError } from "@/lib/api";
import { formatRelativeDate } from "@/lib/utils";
import type { DefaultATSSource, Job, JobDiscoverResponse, JobSourceRun } from "@/types";

export default function FindJobsPage() {
  const { user } = useAuth();
  const { toast } = useToast();

  const [jobs, setJobs] = useState<Job[]>([]);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(1);
  const [totalPages, setTotalPages] = useState(1);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [savingId, setSavingId] = useState<number | null>(null);

  // Filters
  const [query, setQuery] = useState("");
  const [location, setLocation] = useState("Bengaluru");
  const [company, setCompany] = useState("");
  const [skillsInput, setSkillsInput] = useState("");
  const [experienceLevel, setExperienceLevel] = useState("");
  const [employmentType, setEmploymentType] = useState("");
  const [workplaceType, setWorkplaceType] = useState("");
  const [fresherOnly, setFresherOnly] = useState(false);
  const [internshipOnly, setInternshipOnly] = useState(false);
  const [sortBy, setSortBy] = useState("newest");
  const [showFilters, setShowFilters] = useState(false);

  // Discovery dialog
  const [discoverOpen, setDiscoverOpen] = useState(false);
  const [discovering, setDiscovering] = useState(false);
  const [discoverQuery, setDiscoverQuery] = useState("");
  const [useDefaults, setUseDefaults] = useState(true);
  const [customPlatform, setCustomPlatform] = useState("greenhouse");
  const [customSlug, setCustomSlug] = useState("");
  const [customUrl, setCustomUrl] = useState("");
  const [useSearchApi, setUseSearchApi] = useState(false);
  const [defaultSources, setDefaultSources] = useState<DefaultATSSource[]>([]);
  const [runs, setRuns] = useState<JobSourceRun[]>([]);
  const [lastResult, setLastResult] = useState<JobDiscoverResponse | null>(null);
  const [matching, setMatching] = useState(false);

  const runSearch = useCallback(
    async (pageNum = 1, locOverride?: string) => {
      setLoading(true);
      setError(null);
      const effLoc = locOverride !== undefined ? locOverride : location;
      try {
        const res = await api.searchJobs({
          query: query || undefined,
          location: effLoc === "All Locations" ? undefined : effLoc || undefined,
          company: company || undefined,
          skills: skillsInput.split(",").map((s) => s.trim()).filter(Boolean),
          experience_level: experienceLevel || undefined,
          employment_type: employmentType || undefined,
          workplace_type: workplaceType || undefined,
          fresher_only: fresherOnly,
          internship_only: internshipOnly,
          sort_by: sortBy,
          page: pageNum,
          page_size: 12,
        });
        setJobs(res.items);
        setTotal(res.total);
        setPage(res.page);
        setTotalPages(res.total_pages);
      } catch (err) {
        setError(err instanceof ApiError ? err.message : "Failed to load jobs.");
      } finally {
        setLoading(false);
      }
    },
    [query, location, company, skillsInput, experienceLevel, employmentType, workplaceType, fresherOnly, internshipOnly, sortBy]
  );

  useEffect(() => {
    runSearch(1, "");
    api.getDefaultSources().then(setDefaultSources).catch(() => {});
    api.getSourceRuns(10).then(setRuns).catch(() => {});
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const handleSearchSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    runSearch(1);
  };

  const handleSaveToggle = async (job: Job) => {
    if (!user) {
      toast("Sign in to save jobs", { variant: "info" });
      return;
    }
    setSavingId(job.id);
    try {
      if (job.is_saved) {
        await api.deleteSavedJob(job.id);
        toast("Removed from saved jobs", { variant: "info" });
      } else {
        await api.saveJob(job.id);
        toast("Saved job!", { variant: "success" });
      }
      setJobs((prev) =>
        prev.map((j) => (j.id === job.id ? { ...j, is_saved: !j.is_saved } : j))
      );
    } catch (err) {
      toast("Action failed", {
        description: err instanceof ApiError ? err.message : "Could not update saved job.",
        variant: "error",
      });
    } finally {
      setSavingId(null);
    }
  };

  const handleDiscover = async () => {
    if (!user) {
      toast("Sign in to run live job discovery", { variant: "info" });
      return;
    }
    setDiscovering(true);
    setLastResult(null);
    try {
      const custom_ats_sources = customSlug.trim()
        ? [{ platform: customPlatform, identifier: customSlug.trim() }]
        : [];
      const career_page_urls = customUrl.trim() ? [customUrl.trim()] : [];
      const res = await api.discoverJobs({
        query: discoverQuery.trim() || undefined,
        location: location || "India",
        use_default_sources: useDefaults,
        custom_ats_sources,
        career_page_urls,
        use_search_provider: useSearchApi,
        max_jobs_per_source: 40,
      });
      setLastResult(res);
      setRuns(res.runs.slice(0, 10));
      toast(res.sources_succeeded > 0 ? "Discovery finished" : "Sources unreachable", {
        description: res.message,
        variant: res.sources_succeeded > 0 ? "success" : "error",
      });
      await runSearch(1, "");
    } catch (err) {
      toast("Discovery failed", {
        description: err instanceof ApiError ? err.message : "Could not discover jobs.",
        variant: "error",
      });
    } finally {
      setDiscovering(false);
    }
  };

  const handleGenerateMatches = async () => {
    if (!user) {
      toast("Sign in to match jobs with your resume", { variant: "info" });
      return;
    }
    setMatching(true);
    try {
      const res = await api.generateMatches(true);
      toast("Matches computed!", { description: res.message, variant: "success" });
      await runSearch(1, "");
    } catch (err) {
      toast("Matching failed", {
        description: err instanceof ApiError ? err.message : "Could not compute matches.",
        variant: "error",
      });
    } finally {
      setMatching(false);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-end justify-between gap-4">
        <div>
          <h1 className="font-[var(--font-display)] text-3xl font-extrabold text-[#15213D]">
            Find Live Jobs
          </h1>
          <p className="mt-1 text-sm text-[#747B8B]">
            Verified opportunities discovered from official public ATS boards and permitted career pages.
          </p>
        </div>

        <div className="flex flex-wrap gap-2.5">
          {user && (
            <>
              <Button variant="secondary" size="sm" loading={matching} onClick={handleGenerateMatches}>
                <Sparkles className="h-4 w-4 text-[#0047FF]" />
                Generate Matches
              </Button>
              <Button size="sm" onClick={() => setDiscoverOpen(true)}>
                <Globe className="h-4 w-4" />
                Discover Live Jobs
              </Button>
            </>
          )}
          {!user && (
            <Link href="/login">
              <Button size="sm">Sign in to Discover &amp; Match</Button>
            </Link>
          )}
        </div>
      </div>

      {/* Search Bar */}
      <Card className="p-5 sm:p-6">
        <form onSubmit={handleSearchSubmit} className="space-y-4">
          <div className="grid grid-cols-1 md:grid-cols-12 gap-3">
            <div className="md:col-span-5 relative">
              <Search className="h-4 w-4 text-[#747B8B] absolute left-4 top-3.5" />
              <Input
                value={query}
                onChange={(e) => setQuery(e.target.value)}
                placeholder="Job title, keyword, or tech stack..."
                className="pl-10"
              />
            </div>
            <div className="md:col-span-3">
              <Input
                value={location}
                onChange={(e) => setLocation(e.target.value)}
                placeholder="India, Bengaluru, Remote..."
              />
            </div>
            <div className="md:col-span-2">
              <Select value={sortBy} onChange={(e) => setSortBy(e.target.value)} aria-label="Sort jobs">
                <option value="newest">Newest</option>
                <option value="match">Compatibility</option>
                <option value="salary">Salary</option>
                <option value="company">Company</option>
              </Select>
            </div>
            <div className="md:col-span-2 flex gap-2">
              <Button type="submit" className="flex-1">Search</Button>
              <Button
                type="button"
                variant="secondary"
                size="icon"
                onClick={() => setShowFilters((v) => !v)}
                aria-label="Toggle advanced filters"
              >
                <SlidersHorizontal className="h-4 w-4" />
              </Button>
            </div>
          </div>

          {/* Quick pills */}
          <div className="flex flex-wrap items-center gap-2">
            {[
              { label: "All India", action: () => { setLocation("India"); runSearch(1, "India"); } },
              { label: "Bengaluru", action: () => { setLocation("Bengaluru"); runSearch(1, "Bengaluru"); } },
              { label: "Remote", action: () => setWorkplaceType(workplaceType === "Remote" ? "" : "Remote"), active: workplaceType === "Remote" },
              { label: "Fresher", action: () => setFresherOnly((v) => !v), active: fresherOnly },
              { label: "Internship", action: () => setInternshipOnly((v) => !v), active: internshipOnly },
              { label: "Clear Location", action: () => { setLocation(""); runSearch(1, ""); } },
            ].map((chip) => (
              <button
                key={chip.label}
                type="button"
                onClick={chip.action}
                className={`rounded-full border px-3 py-1 text-xs font-semibold transition-colors cursor-pointer ${
                  chip.active
                    ? "border-[#0047FF] bg-[#0047FF] text-white"
                    : "border-[#E9E7DD] bg-[#FFF8E7] text-[#15213D] hover:border-[#0047FF]"
                }`}
              >
                {chip.label}
              </button>
            ))}
          </div>

          {showFilters && (
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3 pt-4 border-t border-[#E9E7DD]">
              <div>
                <Label>Company</Label>
                <Input value={company} onChange={(e) => setCompany(e.target.value)} placeholder="e.g. GitLab, Razorpay" />
              </div>
              <div>
                <Label>Skills (comma-separated)</Label>
                <Input value={skillsInput} onChange={(e) => setSkillsInput(e.target.value)} placeholder="Python, React, SQL" />
              </div>
              <div>
                <Label>Experience Level</Label>
                <Select value={experienceLevel} onChange={(e) => setExperienceLevel(e.target.value)}>
                  <option value="">Any</option>
                  <option value="fresher">Fresher</option>
                  <option value="0-1">0–1 years</option>
                  <option value="1-3">1–3 years</option>
                  <option value="3-5">3–5 years</option>
                  <option value="5+">5+ years</option>
                </Select>
              </div>
              <div>
                <Label>Employment / Workplace</Label>
                <div className="grid grid-cols-2 gap-2">
                  <Select value={employmentType} onChange={(e) => setEmploymentType(e.target.value)}>
                    <option value="">Any Type</option>
                    <option value="Full-time">Full-time</option>
                    <option value="Part-time">Part-time</option>
                    <option value="Internship">Internship</option>
                    <option value="Contract">Contract</option>
                  </Select>
                  <Select value={workplaceType} onChange={(e) => setWorkplaceType(e.target.value)}>
                    <option value="">Any Mode</option>
                    <option value="Remote">Remote</option>
                    <option value="Hybrid">Hybrid</option>
                    <option value="On-site">On-site</option>
                  </Select>
                </div>
              </div>
            </div>
          )}
        </form>
      </Card>

      {/* Results count */}
      <div className="flex items-center justify-between text-xs text-[#747B8B]">
        <span>
          Showing <strong className="text-[#15213D]">{jobs.length}</strong> of{" "}
          <strong className="text-[#15213D]">{total}</strong> verified active listing(s)
        </span>
        {runs[0] && (
          <span>
            Last source check: {runs[0].source_platform}/{runs[0].source_identifier} ({formatRelativeDate(runs[0].started_at)})
          </span>
        )}
      </div>

      {/* Results */}
      {loading ? (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
          <Skeleton className="h-60" />
          <Skeleton className="h-60" />
          <Skeleton className="h-60" />
          <Skeleton className="h-60" />
        </div>
      ) : error ? (
        <ErrorState message={error} onRetry={() => runSearch(page)} />
      ) : jobs.length === 0 ? (
        <EmptyState
          icon={<Globe className="h-6 w-6" />}
          title="No verified listings match these filters yet"
          description="CareerMatch AI never fabricates job listings. Click 'Discover Live Jobs' to fetch real postings from official Greenhouse, Lever, and Ashby feeds or clear your location/search filters."
          action={
            <>
              <Button variant="secondary" onClick={() => { setQuery(""); setLocation(""); setCompany(""); setSkillsInput(""); setWorkplaceType(""); setEmploymentType(""); setFresherOnly(false); setInternshipOnly(false); runSearch(1, ""); }}>
                Reset Filters
              </Button>
              {user && (
                <Button onClick={() => setDiscoverOpen(true)}>
                  <Globe className="h-4 w-4" />
                  Discover Live Jobs
                </Button>
              )}
            </>
          }
        />
      ) : (
        <>
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
            {jobs.map((job) => (
              <JobCard
                key={job.id}
                job={job}
                onSaveToggle={user ? handleSaveToggle : undefined}
                saving={savingId === job.id}
              />
            ))}
          </div>

          {totalPages > 1 && (
            <div className="flex items-center justify-center gap-3 pt-4">
              <Button
                variant="secondary"
                size="sm"
                disabled={page <= 1}
                onClick={() => runSearch(page - 1)}
              >
                Previous
              </Button>
              <span className="text-xs font-semibold text-[#15213D]">
                Page {page} of {totalPages}
              </span>
              <Button
                variant="secondary"
                size="sm"
                disabled={page >= totalPages}
                onClick={() => runSearch(page + 1)}
              >
                Next
              </Button>
            </div>
          )}
        </>
      )}

      {/* Discover Live Jobs Modal */}
      <Dialog
        open={discoverOpen}
        onClose={() => setDiscoverOpen(false)}
        title="Discover Live Jobs"
        description="Queries official public ATS APIs and robots.txt-respecting career pages. Failures are logged transparently."
        maxWidth="max-w-2xl"
      >
        <div className="space-y-5">
          <div>
            <Label>Optional Role / Keyword Filter</Label>
            <Input
              value={discoverQuery}
              onChange={(e) => setDiscoverQuery(e.target.value)}
              placeholder="e.g. Python, Backend, Frontend, Intern (leave blank to import all)"
            />
          </div>

          <label className="flex items-center gap-3 rounded-2xl border border-[#E9E7DD] bg-[#FFF8E7]/60 p-4 cursor-pointer">
            <input
              type="checkbox"
              checked={useDefaults}
              onChange={(e) => setUseDefaults(e.target.checked)}
              className="h-4 w-4 accent-[#0047FF]"
            />
            <div className="text-xs">
              <p className="font-bold text-[#15213D]">
                Query {defaultSources.length} configured public ATS boards
              </p>
              <p className="text-[#747B8B] mt-0.5">
                {defaultSources.map((s) => s.company_name).join(", ")}
              </p>
            </div>
          </label>

          <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
            <div>
              <Label>Custom ATS</Label>
              <Select value={customPlatform} onChange={(e) => setCustomPlatform(e.target.value)}>
                <option value="greenhouse">Greenhouse</option>
                <option value="lever">Lever (US)</option>
                <option value="lever_eu">Lever (EU)</option>
                <option value="ashby">Ashby</option>
              </Select>
            </div>
            <div className="sm:col-span-2">
              <Label>Board Token / Site Slug (optional)</Label>
              <Input
                value={customSlug}
                onChange={(e) => setCustomSlug(e.target.value)}
                placeholder="e.g. cloudflare, postman, linear"
              />
            </div>
          </div>

          <div>
            <Label>Custom Official Career Page URL (JSON-LD, optional)</Label>
            <Input
              value={customUrl}
              onChange={(e) => setCustomUrl(e.target.value)}
              placeholder="https://company.example/careers"
            />
          </div>

          <label className="flex items-center gap-2.5 text-xs text-[#15213D] cursor-pointer">
            <input
              type="checkbox"
              checked={useSearchApi}
              onChange={(e) => setUseSearchApi(e.target.checked)}
              className="h-4 w-4 accent-[#0047FF]"
            />
            Also use configured Search Provider API (if `SEARCH_API_KEY` is set in `.env`)
          </label>

          <Button className="w-full" onClick={handleDiscover} loading={discovering}>
            <RefreshCw className="h-4 w-4" />
            {discovering ? "Querying Official Sources..." : "Run Live Discovery"}
          </Button>

          {lastResult && (
            <div className="rounded-2xl border border-[#E9E7DD] bg-[#FAF9F5] p-4 space-y-2 text-xs">
              <p className="font-bold text-[#15213D]">{lastResult.message}</p>
              <div className="max-h-40 overflow-y-auto space-y-1.5 pt-2 border-t border-[#E9E7DD]">
                {lastResult.runs.map((r) => (
                  <div key={r.id} className="flex items-center justify-between gap-2">
                    <span className="truncate font-mono text-[11px]">
                      {r.source_platform}/{r.source_identifier}
                    </span>
                    <div className="flex items-center gap-2 shrink-0">
                      <span className="text-[#747B8B]">{r.jobs_saved} saved</span>
                      <Badge
                        variant={r.status === "success" ? "success" : r.status === "blocked" ? "warning" : "danger"}
                        className="text-[10px] px-2 py-0"
                      >
                        {r.status}
                      </Badge>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      </Dialog>
    </div>
  );
}
