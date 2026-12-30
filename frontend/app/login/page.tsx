"use client";

import React, { Suspense, useState } from "react";
import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { AlertCircle, ArrowRight, KeyRound } from "lucide-react";
import { BrandLogo } from "@/components/layout/BrandLogo";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { Input, Label } from "@/components/ui/input";
import { useAuth } from "@/hooks/useAuth";
import { useToast } from "@/hooks/useToast";
import { api, ApiError } from "@/lib/api";
import {
  loginSchema,
  passwordResetConfirmSchema,
  passwordResetRequestSchema,
  type LoginFormValues,
} from "@/lib/validators";

function LoginFormContent() {
  const router = useRouter();
  const params = useSearchParams();
  const nextPath = params.get("next") || "/dashboard";
  const initialResetToken = params.get("reset_token") || "";

  const { login } = useAuth();
  const { toast } = useToast();
  const [serverError, setServerError] = useState<string | null>(null);
  const [mode, setMode] = useState<"login" | "request-reset" | "confirm-reset">(
    initialResetToken ? "confirm-reset" : "login"
  );
  const [resetEmail, setResetEmail] = useState("");
  const [resetToken, setResetToken] = useState(initialResetToken);
  const [newPassword, setNewPassword] = useState("");
  const [resetNotice, setResetNotice] = useState<string | null>(null);
  const [resetLoading, setResetLoading] = useState(false);

  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm<LoginFormValues>({
    resolver: zodResolver(loginSchema),
  });

  const onLogin = async (values: LoginFormValues) => {
    setServerError(null);
    try {
      await login(values.email, values.password);
      toast("Welcome back!", { variant: "success" });
      router.push(nextPath.startsWith("/") ? nextPath : "/dashboard");
    } catch (err) {
      setServerError(err instanceof ApiError ? err.message : "Could not sign in.");
    }
  };

  const handleRequestReset = async (e: React.FormEvent) => {
    e.preventDefault();
    setServerError(null);
    setResetNotice(null);
    const parsed = passwordResetRequestSchema.safeParse({ email: resetEmail });
    if (!parsed.success) {
      setServerError(parsed.error.issues[0]?.message || "Invalid email.");
      return;
    }
    setResetLoading(true);
    try {
      const res = await api.requestPasswordReset(resetEmail);
      setResetNotice(res.message);
      if (res.dev_reset_token) {
        setResetToken(res.dev_reset_token);
        setMode("confirm-reset");
        toast("Dev mode reset token ready", {
          description: "SMTP is not configured, so the local dev token was filled for you.",
          variant: "info",
        });
      }
    } catch (err) {
      setServerError(err instanceof ApiError ? err.message : "Reset request failed.");
    } finally {
      setResetLoading(false);
    }
  };

  const handleConfirmReset = async (e: React.FormEvent) => {
    e.preventDefault();
    setServerError(null);
    const parsed = passwordResetConfirmSchema.safeParse({
      token: resetToken,
      new_password: newPassword,
    });
    if (!parsed.success) {
      setServerError(parsed.error.issues[0]?.message || "Check token and password.");
      return;
    }
    setResetLoading(true);
    try {
      const res = await api.confirmPasswordReset(resetToken, newPassword);
      toast("Password updated", { description: res.message, variant: "success" });
      setMode("login");
      setResetNotice(res.message);
    } catch (err) {
      setServerError(err instanceof ApiError ? err.message : "Could not reset password.");
    } finally {
      setResetLoading(false);
    }
  };

  return (
    <div className="min-h-screen flex flex-col items-center justify-center px-4 py-12">
      <div className="mb-8">
        <BrandLogo />
      </div>

      <Card className="w-full max-w-md p-7 sm:p-9">
        {mode === "login" && (
          <>
            <h1 className="font-[var(--font-display)] text-2xl font-extrabold text-[#15213D]">
              Sign in to CareerMatch AI
            </h1>
            <p className="mt-1.5 text-sm text-[#747B8B]">
              Access your resume analysis, live job matches, and career roadmap.
            </p>

            {resetNotice && (
              <div className="mt-4 rounded-2xl border border-[#16845B]/30 bg-[#E8F5EF] px-4 py-3 text-xs text-[#16845B]">
                {resetNotice}
              </div>
            )}

            {serverError && (
              <div
                role="alert"
                className="mt-4 flex items-center gap-2 rounded-2xl border border-[#C83E3B]/30 bg-[#FCECEC] px-4 py-3 text-xs text-[#C83E3B]"
              >
                <AlertCircle className="h-4 w-4 shrink-0" />
                <span>{serverError}</span>
              </div>
            )}

            <form onSubmit={handleSubmit(onLogin)} className="mt-6 space-y-4">
              <div>
                <Label htmlFor="email">Email Address</Label>
                <Input id="email" type="email" autoComplete="email" placeholder="you@example.com" {...register("email")} />
                {errors.email && <p className="mt-1 text-xs text-[#C83E3B]">{errors.email.message}</p>}
              </div>

              <div>
                <div className="flex items-center justify-between mb-1.5">
                  <Label htmlFor="password" className="mb-0">Password</Label>
                  <button
                    type="button"
                    onClick={() => {
                      setServerError(null);
                      setMode("request-reset");
                    }}
                    className="text-xs font-semibold text-[#0047FF] hover:underline cursor-pointer"
                  >
                    Forgot password?
                  </button>
                </div>
                <Input id="password" type="password" autoComplete="current-password" placeholder="Enter your password" {...register("password")} />
                {errors.password && <p className="mt-1 text-xs text-[#C83E3B]">{errors.password.message}</p>}
              </div>

              <Button type="submit" className="w-full" size="md" loading={isSubmitting}>
                Sign In
                <ArrowRight className="h-4 w-4" />
              </Button>
            </form>

            <p className="mt-6 text-center text-sm text-[#747B8B]">
              New to CareerMatch AI?{" "}
              <Link href="/register" className="font-semibold text-[#0047FF] hover:underline">
                Create an account
              </Link>
            </p>
          </>
        )}

        {mode === "request-reset" && (
          <>
            <div className="flex h-11 w-11 items-center justify-center rounded-2xl bg-[#EEF3FF] text-[#0047FF] mb-4">
              <KeyRound className="h-5 w-5" />
            </div>
            <h1 className="font-[var(--font-display)] text-2xl font-extrabold text-[#15213D]">
              Reset your password
            </h1>
            <p className="mt-1.5 text-sm text-[#747B8B]">
              Enter your account email to generate a secure password reset token.
            </p>
            {serverError && (
              <div role="alert" className="mt-4 rounded-2xl border border-[#C83E3B]/30 bg-[#FCECEC] px-4 py-3 text-xs text-[#C83E3B]">
                {serverError}
              </div>
            )}
            {resetNotice && (
              <div className="mt-4 rounded-2xl border border-[#16845B]/30 bg-[#E8F5EF] px-4 py-3 text-xs text-[#16845B]">
                {resetNotice}
              </div>
            )}
            <form onSubmit={handleRequestReset} className="mt-5 space-y-4">
              <div>
                <Label htmlFor="reset-email">Account Email</Label>
                <Input id="reset-email" type="email" value={resetEmail} onChange={(e) => setResetEmail(e.target.value)} placeholder="you@example.com" />
              </div>
              <Button type="submit" className="w-full" loading={resetLoading}>Send Reset Instructions</Button>
              <Button type="button" variant="ghost" className="w-full" onClick={() => setMode("login")}>
                Back to Sign In
              </Button>
            </form>
          </>
        )}

        {mode === "confirm-reset" && (
          <>
            <h1 className="font-[var(--font-display)] text-2xl font-extrabold text-[#15213D]">
              Set a new password
            </h1>
            <p className="mt-1.5 text-sm text-[#747B8B]">
              Enter your reset token and choose a strong new password.
            </p>
            {serverError && (
              <div role="alert" className="mt-4 rounded-2xl border border-[#C83E3B]/30 bg-[#FCECEC] px-4 py-3 text-xs text-[#C83E3B]">
                {serverError}
              </div>
            )}
            <form onSubmit={handleConfirmReset} className="mt-5 space-y-4">
              <div>
                <Label htmlFor="reset-token">Reset Token</Label>
                <Input id="reset-token" value={resetToken} onChange={(e) => setResetToken(e.target.value)} />
              </div>
              <div>
                <Label htmlFor="new-password">New Password</Label>
                <Input id="new-password" type="password" value={newPassword} onChange={(e) => setNewPassword(e.target.value)} placeholder="8+ chars, letter + number" />
              </div>
              <Button type="submit" className="w-full" loading={resetLoading}>Update Password</Button>
              <Button type="button" variant="ghost" className="w-full" onClick={() => setMode("login")}>
                Back to Sign In
              </Button>
            </form>
          </>
        )}
      </Card>
    </div>
  );
}

export default function LoginPage() {
  return (
    <Suspense fallback={<div className="min-h-screen graph-paper-bg" />}>
      <LoginFormContent />
    </Suspense>
  );
}
