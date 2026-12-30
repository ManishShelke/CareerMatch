"use client";

import React, { createContext, useCallback, useContext, useState } from "react";
import { AlertCircle, CheckCircle2, Info, X } from "lucide-react";
import { cn } from "@/lib/utils";

type ToastVariant = "success" | "error" | "info";

interface ToastItem {
  id: string;
  title: string;
  description?: string;
  variant: ToastVariant;
}

interface ToastContextValue {
  toast: (title: string, opts?: { description?: string; variant?: ToastVariant }) => void;
}

const ToastContext = createContext<ToastContextValue | null>(null);

export function ToastProvider({ children }: { children: React.ReactNode }) {
  const [items, setItems] = useState<ToastItem[]>([]);

  const dismiss = useCallback((id: string) => {
    setItems((prev) => prev.filter((item) => item.id !== id));
  }, []);

  const toast = useCallback(
    (title: string, opts?: { description?: string; variant?: ToastVariant }) => {
      const id = `${Date.now()}-${Math.random().toString(36).slice(2, 7)}`;
      const entry: ToastItem = {
        id,
        title,
        description: opts?.description,
        variant: opts?.variant || "info",
      };
      setItems((prev) => [...prev.slice(-3), entry]);
      setTimeout(() => dismiss(id), 4500);
    },
    [dismiss]
  );

  return (
    <ToastContext.Provider value={{ toast }}>
      {children}
      <div
        aria-live="polite"
        className="fixed bottom-5 right-5 z-50 flex flex-col gap-2.5 max-w-sm w-full pointer-events-none px-4 sm:px-0"
      >
        {items.map((item) => (
          <div
            key={item.id}
            role="status"
            className={cn(
              "pointer-events-auto flex items-start gap-3 rounded-2xl border bg-white px-4 py-3.5 shadow-lg transition-all",
              item.variant === "success" && "border-[#16845B]/30",
              item.variant === "error" && "border-[#C83E3B]/35",
              item.variant === "info" && "border-[#0047FF]/25"
            )}
          >
            {item.variant === "success" && (
              <CheckCircle2 className="h-5 w-5 shrink-0 text-[#16845B] mt-0.5" />
            )}
            {item.variant === "error" && (
              <AlertCircle className="h-5 w-5 shrink-0 text-[#C83E3B] mt-0.5" />
            )}
            {item.variant === "info" && (
              <Info className="h-5 w-5 shrink-0 text-[#0047FF] mt-0.5" />
            )}
            <div className="min-w-0 flex-1">
              <p className="text-sm font-semibold text-[#15213D]">{item.title}</p>
              {item.description && (
                <p className="mt-0.5 text-xs text-[#747B8B] leading-relaxed">{item.description}</p>
              )}
            </div>
            <button
              type="button"
              onClick={() => dismiss(item.id)}
              className="rounded-full p-1 text-[#747B8B] hover:bg-[#FFF8E7] hover:text-[#15213D]"
              aria-label="Dismiss notification"
            >
              <X className="h-4 w-4" />
            </button>
          </div>
        ))}
      </div>
    </ToastContext.Provider>
  );
}

export function useToast() {
  const ctx = useContext(ToastContext);
  if (!ctx) throw new Error("useToast must be used inside ToastProvider");
  return ctx;
}
