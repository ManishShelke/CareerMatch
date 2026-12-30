"use client";

import React, { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import {
  AlertTriangle,
  CheckCircle2,
  Download,
  FileText,
  Plus,
  Sparkles,
  Trash2,
  X,
} from "lucide-react";
import { Card, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Input, Label, Textarea } from "@/components/ui/input";
import { Skeleton } from "@/components/ui/dialog";
import { ResumeDropzone } from "@/components/resume/ResumeDropzone";
import { ErrorState } from "@/components/common/States";
import { useToast } from "@/hooks/useToast";
import { api, ApiError } from "@/lib/api";
import { formatDate, formatFileSize } from "@/lib/utils";
import type { CandidateProfile, Resume, SkillItem } from "@/types";

export default function ResumePage() {
  const { toast } = useToast();
  const [resumes, setResumes] = useState<Resume[]>([]);
  const [profile, setProfile] = useState<CandidateProfile | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [uploading, setUploading] = useState(false);
  const [progress, setProgress] = useState(0);
  const [stageLabel, setStageLabel] = useState("");
  const [saving, setSaving] = useState(false);
  const [showRawText, setShowRawText] = useState(false);

  // Editable profile state
  const [fullName, setFullName] = useState("");
  const [phone, setPhone] = useState("");
  const [location, setLocation] = useState("");
  const [linkedinUrl, setLinkedinUrl] = useState("");
  const [githubUrl, setGithubUrl] = useState("");
  const [portfolioUrl, setPortfolioUrl] = useState("");
  const [summary, setSummary] = useState("");
  const [expYears, setExpYears] = useState<string>("");
  const [skills, setSkills] = useState<SkillItem[]>([]);
  const [newSkill, setNewSkill] = useState("");
  const [targetRoles, setTargetRoles] = useState("");
  const [prefLocations, setPrefLocations] = useState("India, Bengaluru");

  const hydrateForm = (p: CandidateProfile) => {
    setFullName(p.name || "");
    setPhone(p.phone || "");
    setLocation(p.location || "");
    setLinkedinUrl(p.linkedin_url || "");
    setGithubUrl(p.github_url || "");
    setPortfolioUrl(p.portfolio_url || "");
    setSummary(p.summary || "");
    setExpYears(p.experience_years != null ? String(p.experience_years) : "");
    setSkills(p.skills || []);
    setTargetRoles((p.career_preferences?.target_roles || []).join(", "));
    setPrefLocations((p.career_preferences?.preferred_locations || ["India", "Bengaluru"]).join(", "));
  };

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [resList, prof] = await Promise.all([api.listResumes(), api.getProfile()]);
      setResumes(resList);
      setProfile(prof);
      hydrateForm(prof);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not load resume data.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  const handleUpload = async (file: File) => {
    setUploading(true);
    setProgress(22);
    setStageLabel("Validating file signature and uploading privately...");
    const timer = setInterval(() => {
      setProgress((prev) => (prev < 82 ? prev + 12 : prev));
    }, 350);

    try {
      setStageLabel("Extracting structured profile & running quality analysis...");
      const uploaded = await api.uploadResume(file);
      setProgress(100);
      toast("Resume analyzed!", {
        description: `Extracted ${uploaded.structured_data?.skills?.length || 0} skill(s) from ${uploaded.original_filename}.`,
        variant: "success",
      });
      await load();
    } catch (err) {
      toast("Upload failed", {
        description: err instanceof ApiError ? err.message : "Could not parse resume.",
        variant: "error",
      });
    } finally {
      clearInterval(timer);
      setTimeout(() => {
        setUploading(false);
        setProgress(0);
      }, 300);
    }
  };

  const addSkill = () => {
    const trimmed = newSkill.trim();
    if (!trimmed) return;
    if (skills.some((s) => s.name.toLowerCase() === trimmed.toLowerCase())) {
      setNewSkill("");
      return;
    }
    setSkills([...skills, { name: trimmed, category: "Other", source: "user_confirmed" }]);
    setNewSkill("");
  };

  const removeSkill = (name: string) => {
    setSkills((prev) => prev.filter((s) => s.name !== name));
  };

  const handleSaveProfile = async (confirm: boolean) => {
    setSaving(true);
    try {
      const payload = {
        full_name: fullName,
        phone,
        location,
        linkedin_url: linkedinUrl,
        github_url: githubUrl,
        portfolio_url: portfolioUrl,
        summary,
        experience_years: expYears === "" ? null : Number(expYears),
        skills,
        career_preferences: {
          ...(profile?.career_preferences || {}),
          target_roles: targetRoles.split(",").map((x) => x.trim()).filter(Boolean),
          preferred_locations: prefLocations.split(",").map((x) => x.trim()).filter(Boolean),
          salary_currency: profile?.career_preferences?.salary_currency || "INR",
          open_to_relocation: profile?.career_preferences?.open_to_relocation ?? true,
          is_fresher: (expYears !== "" && Number(expYears) <= 0.5) || Boolean(profile?.career_preferences?.is_fresher),
          workplace_types: profile?.career_preferences?.workplace_types || [],
          employment_types: profile?.career_preferences?.employment_types || [],
        },
        profile_confirmed: confirm ? true : profile?.profile_confirmed,
      };
      const updated = resumes[0]
        ? await api.patchResumeProfile(resumes[0].id, payload)
        : await api.updateProfile(payload);
      setProfile(updated);
      hydrateForm(updated);
      toast(confirm ? "Profile confirmed!" : "Profile saved", {
        description: confirm
          ? "Your verified skills and preferences are ready for job matching."
          : "Your edits were saved.",
        variant: "success",
      });
    } catch (err) {
      toast("Save failed", {
        description: err instanceof ApiError ? err.message : "Check form fields.",
        variant: "error",
      });
    } finally {
      setSaving(false);
    }
  };

  const handleDeleteResume = async (id: number) => {
    try {
      await api.deleteResume(id);
      toast("Resume deleted", { variant: "info" });
      await load();
    } catch (err) {
      toast("Delete failed", {
        description: err instanceof ApiError ? err.message : "Could not delete resume.",
        variant: "error",
      });
    }
  };

  if (loading) {
    return (
      <div className="space-y-6">
        <Skeleton className="h-12 w-60" />
        <Skeleton className="h-56" />
        <Skeleton className="h-80" />
      </div>
    );
  }

  if (error) {
    return <ErrorState message={error} onRetry={load} />;
  }

  const latest = resumes[0] || null;

  return (
    <div className="space-y-7">
      <div className="flex flex-col sm:flex-row sm:items-end justify-between gap-4">
        <div>
          <h1 className="font-[var(--font-display)] text-3xl font-extrabold text-[#15213D]">
            My Resume &amp; Profile
          </h1>
          <p className="mt-1 text-sm text-[#747B8B]">
            Upload your PDF or DOCX resume, review every extracted field, and confirm your profile before matching.
          </p>
        </div>
        {latest && (
          <Link href="/dashboard/analysis">
            <Button variant="secondary" size="sm">
              <Sparkles className="h-4 w-4 text-[#0047FF]" />
              View Resume Analysis
            </Button>
          </Link>
        )}
      </div>

      {/* Upload Dropzone */}
      <ResumeDropzone
        onUpload={handleUpload}
        uploading={uploading}
        progress={progress}
        stageLabel={stageLabel}
      />

      {/* Latest Resume Summary */}
      {latest && (
        <Card className="space-y-4">
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
            <div className="flex items-center gap-3.5 min-w-0">
              <div className="flex h-12 w-12 shrink-0 items-center justify-center rounded-2xl bg-[#EEF3FF] text-[#0047FF]">
                <FileText className="h-6 w-6" />
              </div>
              <div className="min-w-0">
                <p className="font-[var(--font-display)] text-base font-bold text-[#15213D] truncate">
                  {latest.original_filename}
                </p>
                <p className="text-xs text-[#747B8B]">
                  {formatFileSize(latest.file_size_bytes)} · Uploaded {formatDate(latest.uploaded_at)} · Parser:{" "}
                  <code className="font-mono">{latest.parser_method}</code>
                </p>
              </div>
            </div>
            <div className="flex flex-wrap gap-2">
              <Button variant="cream" size="sm" onClick={() => setShowRawText((v) => !v)}>
                {showRawText ? "Hide Preview" : "Preview Extracted Text"}
              </Button>
              <a href={api.resumeFileUrl(latest.id)} target="_blank" rel="noopener noreferrer">
                <Button variant="secondary" size="sm">
                  <Download className="h-3.5 w-3.5" />
                  Download
                </Button>
              </a>
              <Button variant="ghost" size="sm" onClick={() => handleDeleteResume(latest.id)} aria-label="Delete resume">
                <Trash2 className="h-4 w-4 text-[#C83E3B]" />
              </Button>
            </div>
          </div>

          {latest.extraction_warnings?.length > 0 && (
            <div className="rounded-2xl border border-[#D99A29]/35 bg-[#FDF5E4] p-4 space-y-1 text-xs text-[#9A6B12]">
              <p className="font-bold flex items-center gap-1.5">
                <AlertTriangle className="h-4 w-4" />
                Extraction Notes
              </p>
              {latest.extraction_warnings.map((w, i) => (
                <p key={i}>• {w}</p>
              ))}
            </div>
          )}

          {showRawText && (
            <pre className="max-h-72 overflow-y-auto whitespace-pre-wrap rounded-2xl border border-[#E9E7DD] bg-[#FFF8E7]/60 p-4 text-xs text-[#15213D] font-mono leading-relaxed">
              {latest.extracted_text || "No selectable text extracted."}
            </pre>
          )}
        </Card>
      )}

      {/* Editable Candidate Profile Confirmation */}
      <Card>
        <CardHeader className="flex-row flex-wrap items-center justify-between gap-3">
          <div>
            <CardTitle>Review &amp; Confirm Extracted Profile</CardTitle>
            <CardDescription>
              Edit any inaccuracies below—missing fields are never guessed automatically.
            </CardDescription>
          </div>
          {profile?.profile_confirmed ? (
            <Badge variant="success">
              <CheckCircle2 className="h-3.5 w-3.5" />
              Confirmed
            </Badge>
          ) : (
            <Badge variant="warning">Pending Confirmation</Badge>
          )}
        </CardHeader>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          <div>
            <Label htmlFor="p-name">Full Name</Label>
            <Input id="p-name" value={fullName} onChange={(e) => setFullName(e.target.value)} placeholder="Your name" />
          </div>
          <div>
            <Label htmlFor="p-phone">Phone Number</Label>
            <Input id="p-phone" value={phone} onChange={(e) => setPhone(e.target.value)} placeholder="+91 ..." />
          </div>
          <div>
            <Label htmlFor="p-loc">Current Location</Label>
            <Input id="p-loc" value={location} onChange={(e) => setLocation(e.target.value)} placeholder="Bengaluru, India" />
          </div>
          <div>
            <Label htmlFor="p-exp">Years of Experience (0 for Fresher)</Label>
            <Input id="p-exp" type="number" step="0.5" min="0" max="50" value={expYears} onChange={(e) => setExpYears(e.target.value)} placeholder="e.g. 0 or 2.5" />
          </div>
          <div>
            <Label htmlFor="p-li">LinkedIn URL</Label>
            <Input id="p-li" value={linkedinUrl} onChange={(e) => setLinkedinUrl(e.target.value)} placeholder="https://linkedin.com/in/..." />
          </div>
          <div>
            <Label htmlFor="p-gh">GitHub URL</Label>
            <Input id="p-gh" value={githubUrl} onChange={(e) => setGithubUrl(e.target.value)} placeholder="https://github.com/..." />
          </div>
          <div className="md:col-span-2">
            <Label htmlFor="p-port">Portfolio URL</Label>
            <Input id="p-port" value={portfolioUrl} onChange={(e) => setPortfolioUrl(e.target.value)} placeholder="https://..." />
          </div>
          <div className="md:col-span-2">
            <Label htmlFor="p-summary">Professional Summary</Label>
            <Textarea id="p-summary" value={summary} onChange={(e) => setSummary(e.target.value)} placeholder="Brief summary of your skills, projects, and goals..." />
          </div>
          <div>
            <Label htmlFor="p-roles">Target Roles (comma-separated)</Label>
            <Input id="p-roles" value={targetRoles} onChange={(e) => setTargetRoles(e.target.value)} placeholder="Backend Engineer, Full Stack Developer" />
          </div>
          <div>
            <Label htmlFor="p-plocs">Preferred Locations (comma-separated)</Label>
            <Input id="p-plocs" value={prefLocations} onChange={(e) => setPrefLocations(e.target.value)} placeholder="India, Bengaluru, Remote" />
          </div>
        </div>

        {/* Skills editor */}
        <div className="mt-6 pt-5 border-t border-[#E9E7DD]">
          <Label>Skills ({skills.length})</Label>
          <div className="flex flex-wrap gap-2 mb-3">
            {skills.map((sk) => (
              <span
                key={sk.name}
                className="inline-flex items-center gap-1.5 rounded-full border border-[#0047FF]/30 bg-[#EEF3FF] px-3 py-1 text-xs font-medium text-[#0047FF]"
              >
                {sk.name}
                <button
                  type="button"
                  onClick={() => removeSkill(sk.name)}
                  aria-label={`Remove ${sk.name}`}
                  className="hover:text-[#C83E3B] cursor-pointer"
                >
                  <X className="h-3 w-3" />
                </button>
              </span>
            ))}
            {skills.length === 0 && (
              <span className="text-xs text-[#747B8B]">No skills extracted yet. Add skills manually or upload a resume.</span>
            )}
          </div>
          <div className="flex flex-col sm:flex-row gap-2 max-w-md">
            <Input
              value={newSkill}
              onChange={(e) => setNewSkill(e.target.value)}
              onKeyDown={(e) => {
                if (e.key === "Enter") {
                  e.preventDefault();
                  addSkill();
                }
              }}
              placeholder="Add a verified skill (e.g. Kubernetes)"
            />
            <Button type="button" variant="secondary" onClick={addSkill}>
              <Plus className="h-4 w-4" />
              Add
            </Button>
          </div>
        </div>

        {/* Extracted Sections Readout */}
        {profile && (profile.education.length > 0 || profile.experience.length > 0 || profile.projects.length > 0) && (
          <div className="mt-6 pt-5 border-t border-[#E9E7DD] grid grid-cols-1 lg:grid-cols-3 gap-4">
            <div className="rounded-2xl bg-[#FFF8E7]/60 border border-[#E9E7DD] p-4">
              <p className="text-xs font-bold uppercase tracking-wider text-[#747B8B] mb-2">
                Experience &amp; Internships ({profile.experience.length + profile.internships.length})
              </p>
              <ul className="space-y-2 text-xs text-[#15213D]">
                {[...profile.experience, ...profile.internships].slice(0, 4).map((e, i) => (
                  <li key={i}>
                    <p className="font-semibold">{e.title || "Role"}</p>
                    <p className="text-[#747B8B]">{[e.company, e.duration].filter(Boolean).join(" · ") || "Details in resume"}</p>
                  </li>
                ))}
              </ul>
            </div>
            <div className="rounded-2xl bg-[#FFF8E7]/60 border border-[#E9E7DD] p-4">
              <p className="text-xs font-bold uppercase tracking-wider text-[#747B8B] mb-2">
                Projects ({profile.projects.length})
              </p>
              <ul className="space-y-2 text-xs text-[#15213D]">
                {profile.projects.slice(0, 4).map((p, i) => (
                  <li key={i}>
                    <p className="font-semibold">{p.name || "Project"}</p>
                    <p className="text-[#747B8B] line-clamp-2">{p.description}</p>
                  </li>
                ))}
              </ul>
            </div>
            <div className="rounded-2xl bg-[#FFF8E7]/60 border border-[#E9E7DD] p-4">
              <p className="text-xs font-bold uppercase tracking-wider text-[#747B8B] mb-2">
                Education ({profile.education.length})
              </p>
              <ul className="space-y-2 text-xs text-[#15213D]">
                {profile.education.slice(0, 3).map((e, i) => (
                  <li key={i}>
                    <p className="font-semibold">{e.degree || e.institution || "Degree"}</p>
                    <p className="text-[#747B8B]">{[e.end_year, e.gpa_or_score].filter(Boolean).join(" · ")}</p>
                  </li>
                ))}
              </ul>
            </div>
          </div>
        )}

        <div className="mt-6 flex flex-wrap gap-3">
          <Button onClick={() => handleSaveProfile(true)} loading={saving}>
            <CheckCircle2 className="h-4 w-4" />
            Save &amp; Confirm Profile
          </Button>
          <Button variant="secondary" onClick={() => handleSaveProfile(false)} loading={saving}>
            Save Draft
          </Button>
        </div>
      </Card>
    </div>
  );
}
