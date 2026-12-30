"use client";

import React, { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { Bookmark, Trash2 } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/dialog";
import { EmptyState, ErrorState } from "@/components/common/States";
import { JobCard } from "@/components/jobs/JobCard";
import { useToast } from "@/hooks/useToast";
import { api, ApiError } from "@/lib/api";
import type { SavedJob } from "@/types";

export default function SavedJobsPage() {
  const { toast } = useToast();
  const [saved, setSaved] = useState<SavedJob[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [removingId, setRemovingId] = useState<number | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const list = await api.listSavedJobs();
      setSaved(list);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not load saved jobs.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  const remove = async (item: SavedJob) => {
    setRemovingId(item.id);
    try {
      await api.deleteSavedJob(item.id);
      setSaved((prev) => prev.filter((s) => s.id !== item.id));
      toast("Removed from saved jobs", { variant: "info" });
    } catch (err) {
      toast("Error", { description: err instanceof ApiError ? err.message : "Failed to remove.", variant: "error" });
    } finally {
      setRemovingId(null);
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="font-[var(--font-display)] text-3xl font-extrabold text-[#15213D]">
          Saved Jobs
        </h1>
        <p className="mt-1 text-sm text-[#747B8B]">
          Keep track of verified job opportunities you want to apply to or revisit later.
        </p>
      </div>

      {loading ? (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
          <Skeleton className="h-56" />
          <Skeleton className="h-56" />
        </div>
      ) : error ? (
        <ErrorState message={error} onRetry={load} />
      ) : saved.length === 0 ? (
        <EmptyState
          icon={<Bookmark className="h-6 w-6" />}
          title="No saved jobs yet"
          description="Bookmark promising opportunities from Find Jobs or Recommended Jobs to review them here."
          action={
            <Link href="/dashboard/jobs">
              <Button>Explore Live Jobs</Button>
            </Link>
          }
        />
      ) : (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
          {saved.map((item) => (
            <div key={item.id} className="space-y-2">
              <JobCard
                job={item.job}
                onSaveToggle={() => remove(item)}
                saving={removingId === item.id}
              />
              {item.notes && (
                <p className="text-xs text-[#747B8B] px-3">Note: {item.notes}</p>
              )}
              <div className="flex justify-end px-2">
                <button
                  type="button"
                  onClick={() => remove(item)}
                  className="inline-flex items-center gap-1 text-[11px] font-semibold text-[#C83E3B] hover:underline cursor-pointer"
                >
                  <Trash2 className="h-3 w-3" />
                  Remove bookmark
                </button>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
