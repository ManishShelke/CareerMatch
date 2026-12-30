"use client";

import React, { useCallback, useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { CheckCircle2, ShieldAlert, Trash2 } from "lucide-react";
import { Card, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Dialog, Skeleton } from "@/components/ui/dialog";
import { Input, Label, Select } from "@/components/ui/input";
import { ErrorState } from "@/components/common/States";
import { useAuth } from "@/hooks/useAuth";
import { useToast } from "@/hooks/useToast";
import { api, ApiError } from "@/lib/api";
import type { CandidateProfile } from "@/types";

export default function SettingsPage() {
  const router = useRouter();
  const { user, logout } = useAuth();
  const { toast } = useToast();

  const [profile, setProfile] = useState<CandidateProfile | null>(null);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [deleteOpen, setDeleteOpen] = useState(false);
  const [deleting, setDeleting] = useState(false);

  const [targetRoles, setTargetRoles] = useState("");
  const [prefLocations, setPrefLocations] = useState("India, Bengaluru");
  const [workplaces, setWorkplaces] = useState<string[]>([]);
  const [empTypes, setEmpTypes] = useState<string[]>([]);
  const [minSalary, setMinSalary] = useState("");
  const [currency, setCurrency] = useState("INR");
  const [openRelocate, setOpenRelocate] = useState(true);
  const [isFresher, setIsFresher] = useState(false);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const p = await api.getProfile();
      setProfile(p);
      const cp = p.career_preferences || {};
      setTargetRoles((cp.target_roles || []).join(", "));
      setPrefLocations((cp.preferred_locations || ["India", "Bengaluru"]).join(", "));
      setWorkplaces(cp.workplace_types || []);
      setEmpTypes(cp.employment_types || []);
      setMinSalary(cp.min_salary != null ? String(cp.min_salary) : "");
      setCurrency(cp.salary_currency || "INR");
      setOpenRelocate(cp.open_to_relocation ?? true);
      setIsFresher(cp.is_fresher ?? false);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not load settings.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  const toggleItem = (list: string[], setter: (v: string[]) => void, item: string) => {
    setter(list.includes(item) ? list.filter((x) => x !== item) : [...list, item]);
  };

  const savePrefs = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaving(true);
    try {
      await api.updateProfile({
        career_preferences: {
          target_roles: targetRoles.split(",").map((x) => x.trim()).filter(Boolean),
          preferred_locations: prefLocations.split(",").map((x) => x.trim()).filter(Boolean),
          workplace_types: workplaces,
          employment_types: empTypes,
          min_salary: minSalary.trim() ? Number(minSalary) : null,
          salary_currency: currency,
          open_to_relocation: openRelocate,
          is_fresher: isFresher,
        },
      });
      toast("Career preferences saved!", {
        description: "Recalculate matches to apply updated preferences to scores.",
        variant: "success",
      });
    } catch (err) {
      toast("Save failed", { description: err instanceof ApiError ? err.message : "Error.", variant: "error" });
    } finally {
      setSaving(false);
    }
  };

  const handleDeleteAccount = async () => {
    setDeleting(true);
    try {
      await api.deleteAccount();
      await logout();
      toast("Account permanently deleted", { variant: "info" });
      router.push("/");
    } catch (err) {
      toast("Deletion failed", { description: err instanceof ApiError ? err.message : "Error.", variant: "error" });
    } finally {
      setDeleting(false);
    }
  };

  if (loading) return <Skeleton className="h-96" />;
  if (error || !profile) return <ErrorState message={error || "Unavailable"} onRetry={load} />;

  return (
    <div className="space-y-7 max-w-4xl">
      <div>
        <h1 className="font-[var(--font-display)] text-3xl font-extrabold text-[#15213D]">
          Profile &amp; Settings
        </h1>
        <p className="mt-1 text-sm text-[#747B8B]">
          Account: <strong className="text-[#15213D]">{user?.email}</strong>
        </p>
      </div>

      <Card>
        <CardHeader>
          <CardTitle>Career &amp; Matching Preferences</CardTitle>
          <CardDescription>
            Preferences account for 10% of compatibility scoring. Protected personal attributes are never requested or used.
          </CardDescription>
        </CardHeader>

        <form onSubmit={savePrefs} className="space-y-5">
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div>
              <Label>Target Roles (comma-separated)</Label>
              <Input value={targetRoles} onChange={(e) => setTargetRoles(e.target.value)} placeholder="Software Engineer, Backend Engineer" />
            </div>
            <div>
              <Label>Preferred Locations (comma-separated)</Label>
              <Input value={prefLocations} onChange={(e) => setPrefLocations(e.target.value)} placeholder="India, Bengaluru, Remote" />
            </div>
            <div>
              <Label>Minimum Expected Salary (optional)</Label>
              <Input type="number" min="0" value={minSalary} onChange={(e) => setMinSalary(e.target.value)} placeholder="e.g. 1200000" />
            </div>
            <div>
              <Label>Currency</Label>
              <Select value={currency} onChange={(e) => setCurrency(e.target.value)}>
                <option value="INR">INR (₹)</option>
                <option value="USD">USD ($)</option>
                <option value="EUR">EUR (€)</option>
                <option value="GBP">GBP (£)</option>
              </Select>
            </div>
          </div>

          <div className="space-y-2">
            <Label>Workplace Preference</Label>
            <div className="flex flex-wrap gap-2">
              {["Remote", "Hybrid", "On-site"].map((w) => (
                <button
                  key={w}
                  type="button"
                  onClick={() => toggleItem(workplaces, setWorkplaces, w)}
                  className={`rounded-full border px-4 py-1.5 text-xs font-semibold cursor-pointer ${
                    workplaces.includes(w)
                      ? "border-[#0047FF] bg-[#0047FF] text-white"
                      : "border-[#E9E7DD] bg-[#FFF8E7] text-[#15213D]"
                  }`}
                >
                  {w}
                </button>
              ))}
            </div>
          </div>

          <div className="space-y-2">
            <Label>Employment Type Preference</Label>
            <div className="flex flex-wrap gap-2">
              {["Full-time", "Part-time", "Internship", "Contract"].map((t) => (
                <button
                  key={t}
                  type="button"
                  onClick={() => toggleItem(empTypes, setEmpTypes, t)}
                  className={`rounded-full border px-4 py-1.5 text-xs font-semibold cursor-pointer ${
                    empTypes.includes(t)
                      ? "border-[#0047FF] bg-[#0047FF] text-white"
                      : "border-[#E9E7DD] bg-[#FFF8E7] text-[#15213D]"
                  }`}
                >
                  {t}
                </button>
              ))}
            </div>
          </div>

          <div className="flex flex-wrap gap-6 text-sm text-[#15213D]">
            <label className="inline-flex items-center gap-2 cursor-pointer">
              <input type="checkbox" checked={openRelocate} onChange={(e) => setOpenRelocate(e.target.checked)} className="h-4 w-4 accent-[#0047FF]" />
              Open to relocation
            </label>
            <label className="inline-flex items-center gap-2 cursor-pointer">
              <input type="checkbox" checked={isFresher} onChange={(e) => setIsFresher(e.target.checked)} className="h-4 w-4 accent-[#0047FF]" />
              Fresher / student seeking entry-level or internship roles
            </label>
          </div>

          <Button type="submit" loading={saving}>
            <CheckCircle2 className="h-4 w-4" />
            Save Preferences
          </Button>
        </form>
      </Card>

      {/* Danger Zone */}
      <Card className="border-[#C83E3B]/35 space-y-4">
        <div className="flex items-start gap-3">
          <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-[#FCECEC] text-[#C83E3B]">
            <ShieldAlert className="h-5 w-5" />
          </div>
          <div>
            <h2 className="font-[var(--font-display)] text-lg font-bold text-[#15213D]">
              Privacy &amp; Permanent Data Deletion
            </h2>
            <p className="mt-1 text-sm text-[#747B8B]">
              Permanently deletes your account, uploaded PDF/DOCX files from disk, extracted profile, job matches, saved bookmarks, and roadmaps. This cannot be undone.
            </p>
          </div>
        </div>
        <Button variant="danger" size="sm" onClick={() => setDeleteOpen(true)}>
          <Trash2 className="h-4 w-4" />
          Delete My Account &amp; Data
        </Button>
      </Card>

      <Dialog
        open={deleteOpen}
        onClose={() => setDeleteOpen(false)}
        title="Confirm Permanent Deletion"
        description="Are you sure you want to delete your CareerMatch AI account and all stored resume files?"
        maxWidth="max-w-md"
      >
        <div className="flex flex-wrap justify-end gap-3 pt-2">
          <Button variant="secondary" onClick={() => setDeleteOpen(false)}>Cancel</Button>
          <Button variant="danger" loading={deleting} onClick={handleDeleteAccount}>
            Yes, Delete Everything
          </Button>
        </div>
      </Dialog>
    </div>
  );
}
