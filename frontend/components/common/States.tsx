import React from "react";
import { AlertTriangle, Inbox } from "lucide-react";
import { Button } from "@/components/ui/button";

export function EmptyState({
  icon,
  title,
  description,
  action,
}: {
  icon?: React.ReactNode;
  title: string;
  description: string;
  action?: React.ReactNode;
}) {
  return (
    <div className="cm-card flex flex-col items-center justify-center px-6 py-14 text-center">
      <div className="flex h-14 w-14 items-center justify-center rounded-2xl border border-[#E9E7DD] bg-[#FFF8E7] text-[#0047FF] mb-4">
        {icon || <Inbox className="h-6 w-6" />}
      </div>
      <h3 className="font-[var(--font-display)] text-lg font-bold text-[#15213D]">
        {title}
      </h3>
      <p className="mt-2 max-w-md text-sm text-[#747B8B] leading-relaxed">
        {description}
      </p>
      {action && <div className="mt-6 flex flex-wrap justify-center gap-3">{action}</div>}
    </div>
  );
}

export function ErrorState({
  title = "Something went wrong",
  message,
  onRetry,
}: {
  title?: string;
  message: string;
  onRetry?: () => void;
}) {
  return (
    <div
      role="alert"
      className="rounded-[24px] border border-[#C83E3B]/30 bg-white px-6 py-10 text-center"
    >
      <div className="mx-auto flex h-12 w-12 items-center justify-center rounded-2xl bg-[#FCECEC] text-[#C83E3B] mb-3">
        <AlertTriangle className="h-6 w-6" />
      </div>
      <h3 className="font-[var(--font-display)] text-base font-bold text-[#15213D]">
        {title}
      </h3>
      <p className="mt-1.5 max-w-md mx-auto text-sm text-[#747B8B]">{message}</p>
      {onRetry && (
        <Button variant="secondary" size="sm" onClick={onRetry} className="mt-5">
          Try Again
        </Button>
      )}
    </div>
  );
}

export function VerificationBadge({
  status,
  lastVerifiedAt,
}: {
  status: string;
  lastVerifiedAt?: string;
}) {
  if (status === "verified") {
    return (
      <span
        className="inline-flex items-center gap-1.5 rounded-full border border-[#16845B]/30 bg-[#E8F5EF] px-2.5 py-0.5 text-[11px] font-semibold text-[#16845B]"
        title={lastVerifiedAt ? `Last verified: ${new Date(lastVerifiedAt).toLocaleString()}` : "Verified public source"}
      >
        <span className="h-1.5 w-1.5 rounded-full bg-[#16845B]" />
        Verified Source
      </span>
    );
  }
  if (status === "stale") {
    return (
      <span className="inline-flex items-center gap-1.5 rounded-full border border-[#D99A29]/35 bg-[#FDF5E4] px-2.5 py-0.5 text-[11px] font-semibold text-[#9A6B12]">
        <span className="h-1.5 w-1.5 rounded-full bg-[#D99A29]" />
        Stale — Verify Link
      </span>
    );
  }
  return (
    <span className="inline-flex items-center gap-1.5 rounded-full border border-[#E9E7DD] bg-[#FAF9F5] px-2.5 py-0.5 text-[11px] font-semibold text-[#747B8B]">
      Unverified
    </span>
  );
}
