import React from "react";
import { describe, expect, it, vi } from "vitest";
import { fireEvent, render, screen } from "@testing-library/react";
import { JobCard } from "@/components/jobs/JobCard";
import { ResumeDropzone } from "@/components/resume/ResumeDropzone";
import { ErrorState } from "@/components/common/States";
import { ScoreRing } from "@/components/matches/ScoreRing";
import { loginSchema, registerSchema } from "@/lib/validators";
import type { Job } from "@/types";

const sampleJob: Job = {
  id: 42,
  title: "Full Stack Engineer",
  company: "VerifiedCorp",
  description: "Build React and FastAPI apps.",
  responsibilities: [],
  required_qualifications: [],
  location: "Bengaluru, India",
  country: "India",
  salary: "INR 15 - 22 LPA",
  experience_min: 1,
  experience_max: 3,
  employment_type: "Full-time",
  workplace_type: "Hybrid",
  source_platform: "greenhouse",
  source_url: "https://boards.greenhouse.io/verifiedcorp/jobs/42",
  apply_url: "https://boards.greenhouse.io/verifiedcorp/jobs/42",
  retrieved_at: new Date().toISOString(),
  last_verified_at: new Date().toISOString(),
  verification_status: "verified",
  status: "active",
  required_skills: ["Python", "React", "PostgreSQL"],
  preferred_skills: ["Docker"],
  is_saved: false,
  match_score: 84,
};

describe("CareerMatch AI UI Components", () => {
  it("renders JobCard with verified badge, score, skills, and official apply link", () => {
    const onSave = vi.fn();
    render(
      <JobCard
        job={sampleJob}
        matchedSkills={["Python", "React"]}
        missingSkills={["PostgreSQL"]}
        highlighted
        onSaveToggle={onSave}
      />
    );
    expect(screen.getByText("Full Stack Engineer")).toBeInTheDocument();
    expect(screen.getByText("VerifiedCorp")).toBeInTheDocument();
    expect(screen.getByText("Verified Source")).toBeInTheDocument();
    expect(screen.getByText("84")).toBeInTheDocument();
    expect(screen.getByText("Python")).toBeInTheDocument();
    expect(screen.getByText("Gap: PostgreSQL")).toBeInTheDocument();

    const applyLink = screen.getByRole("link", { name: /apply/i });
    expect(applyLink).toHaveAttribute("href", sampleJob.apply_url);

    fireEvent.click(screen.getByRole("button", { name: /save job/i }));
    expect(onSave).toHaveBeenCalledWith(sampleJob);
  });

  it("renders ScoreRing with accessible label", () => {
    render(<ScoreRing score={78.6} />);
    expect(screen.getByLabelText("Score 79 out of 100")).toBeInTheDocument();
  });

  it("validates invalid resume extension in ResumeDropzone", () => {
    const onUpload = vi.fn().mockResolvedValue(undefined);
    const { container } = render(
      <ResumeDropzone onUpload={onUpload} uploading={false} progress={0} />
    );
    const input = container.querySelector('input[type="file"]') as HTMLInputElement;
    const badFile = new File(["hello"], "resume.txt", { type: "text/plain" });
    fireEvent.change(input, { target: { files: [badFile] } });
    expect(screen.getByRole("alert")).toHaveTextContent(/unsupported file type/i);
    expect(onUpload).not.toHaveBeenCalled();
  });

  it("accepts valid PDF resume in ResumeDropzone and reveals upload trigger", () => {
    const onUpload = vi.fn().mockResolvedValue(undefined);
    const { container } = render(
      <ResumeDropzone onUpload={onUpload} uploading={false} progress={0} />
    );
    const input = container.querySelector('input[type="file"]') as HTMLInputElement;
    const pdf = new File(["%PDF-1.4 content"], "my_resume.pdf", { type: "application/pdf" });
    fireEvent.change(input, { target: { files: [pdf] } });
    expect(screen.getByText("my_resume.pdf")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /upload & analyze/i })).toBeInTheDocument();
  });

  it("renders ErrorState and invokes retry callback", () => {
    const onRetry = vi.fn();
    render(<ErrorState message="Backend unreachable" onRetry={onRetry} />);
    expect(screen.getByRole("alert")).toHaveTextContent("Backend unreachable");
    fireEvent.click(screen.getByRole("button", { name: /try again/i }));
    expect(onRetry).toHaveBeenCalledTimes(1);
  });

  it("validates auth forms with Zod schemas", () => {
    expect(loginSchema.safeParse({ email: "bad", password: "" }).success).toBe(false);
    expect(loginSchema.safeParse({ email: "ok@example.com", password: "Password123" }).success).toBe(true);
    expect(
      registerSchema.safeParse({
        full_name: "Test User",
        email: "ok@example.com",
        password: "Password123",
        confirmPassword: "DifferentPassword123",
      }).success
    ).toBe(false);
  });
});
