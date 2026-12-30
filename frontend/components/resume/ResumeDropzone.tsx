"use client";

import React, { useRef, useState } from "react";
import { AlertCircle, CheckCircle2, FileText, UploadCloud } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Progress } from "@/components/ui/dialog";
import { cn, formatFileSize } from "@/lib/utils";

const MAX_MB = 10;
const ACCEPTED_EXTS = [".pdf", ".docx"];

interface ResumeDropzoneProps {
  onUpload: (file: File) => Promise<void>;
  uploading: boolean;
  progress: number;
  stageLabel?: string;
}

export function ResumeDropzone({
  onUpload,
  uploading,
  progress,
  stageLabel,
}: ResumeDropzoneProps) {
  const inputRef = useRef<HTMLInputElement | null>(null);
  const [dragActive, setDragActive] = useState(false);
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [validationError, setValidationError] = useState<string | null>(null);

  const validateAndPick = (file: File | undefined) => {
    setValidationError(null);
    if (!file) return;
    const lower = file.name.toLowerCase();
    const okExt = ACCEPTED_EXTS.some((ext) => lower.endsWith(ext));
    if (!okExt) {
      setValidationError("Unsupported file type. Please choose a PDF (.pdf) or Word (.docx) resume.");
      return;
    }
    if (file.size === 0) {
      setValidationError("This file is empty. Please choose a valid resume document.");
      return;
    }
    if (file.size > MAX_MB * 1024 * 1024) {
      setValidationError(`File exceeds the ${MAX_MB} MB limit (${formatFileSize(file.size)}).`);
      return;
    }
    setSelectedFile(file);
  };

  const handleDrop = (e: React.DragEvent) => {
    e.preventDefault();
    setDragActive(false);
    validateAndPick(e.dataTransfer.files?.[0]);
  };

  const submit = async () => {
    if (!selectedFile) return;
    await onUpload(selectedFile);
  };

  return (
    <div className="space-y-4">
      <div
        onDragOver={(e) => {
          e.preventDefault();
          setDragActive(true);
        }}
        onDragLeave={() => setDragActive(false)}
        onDrop={handleDrop}
        onClick={() => inputRef.current?.click()}
        role="button"
        tabIndex={0}
        onKeyDown={(e) => {
          if (e.key === "Enter" || e.key === " ") {
            e.preventDefault();
            inputRef.current?.click();
          }
        }}
        aria-label="Drop PDF or DOCX resume file here or click to browse"
        className={cn(
          "rounded-[28px] border-2 border-dashed p-8 sm:p-12 text-center transition-all cursor-pointer",
          dragActive
            ? "border-[#0047FF] bg-[#EEF3FF]"
            : "border-[#D8D4C5] bg-white hover:border-[#0047FF]/60 hover:bg-[#FFF8E7]/40"
        )}
      >
        <input
          ref={inputRef}
          type="file"
          accept=".pdf,.docx,application/pdf,application/vnd.openxmlformats-officedocument.wordprocessingml.document"
          className="hidden"
          onChange={(e) => validateAndPick(e.target.files?.[0])}
        />
        <div className="mx-auto flex h-16 w-16 items-center justify-center rounded-2xl bg-[#EEF3FF] text-[#0047FF] mb-4">
          <UploadCloud className="h-8 w-8" />
        </div>
        <h3 className="font-[var(--font-display)] text-lg font-bold text-[#15213D]">
          Drag & drop your resume here
        </h3>
        <p className="mt-1.5 text-sm text-[#747B8B]">
          Supports PDF and DOCX documents up to {MAX_MB} MB. Files are stored privately—never exposed publicly.
        </p>
        <Button
          type="button"
          variant="secondary"
          size="sm"
          className="mt-5"
          onClick={(e) => {
            e.stopPropagation();
            inputRef.current?.click();
          }}
        >
          Browse Files
        </Button>
      </div>

      {validationError && (
        <div
          role="alert"
          className="flex items-center gap-2.5 rounded-2xl border border-[#C83E3B]/30 bg-[#FCECEC] px-4 py-3 text-sm text-[#C83E3B]"
        >
          <AlertCircle className="h-4 w-4 shrink-0" />
          <span>{validationError}</span>
        </div>
      )}

      {selectedFile && !validationError && (
        <div className="cm-card p-4 sm:p-5 flex flex-col sm:flex-row sm:items-center justify-between gap-4">
          <div className="flex items-center gap-3 min-w-0">
            <div className="flex h-11 w-11 shrink-0 items-center justify-center rounded-xl bg-[#EEF3FF] text-[#0047FF]">
              <FileText className="h-5 w-5" />
            </div>
            <div className="min-w-0">
              <p className="text-sm font-semibold text-[#15213D] truncate">
                {selectedFile.name}
              </p>
              <p className="text-xs text-[#747B8B]">
                {formatFileSize(selectedFile.size)} • Ready to extract & analyze
              </p>
            </div>
          </div>
          <Button onClick={submit} loading={uploading}>
            {uploading ? "Processing..." : "Upload & Analyze"}
          </Button>
        </div>
      )}

      {uploading && (
        <div className="cm-card p-5 space-y-2.5">
          <div className="flex items-center justify-between text-xs font-semibold text-[#15213D]">
            <span className="inline-flex items-center gap-2">
              <CheckCircle2 className="h-4 w-4 text-[#0047FF]" />
              {stageLabel || "Uploading and running AI/NLP extraction..."}
            </span>
            <span>{Math.round(progress)}%</span>
          </div>
          <Progress value={progress} />
        </div>
      )}
    </div>
  );
}
