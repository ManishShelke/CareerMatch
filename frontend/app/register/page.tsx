"use client";

import React, { useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { AlertCircle, ArrowRight } from "lucide-react";
import { BrandLogo } from "@/components/layout/BrandLogo";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { Input, Label } from "@/components/ui/input";
import { useAuth } from "@/hooks/useAuth";
import { useToast } from "@/hooks/useToast";
import { ApiError } from "@/lib/api";
import { registerSchema, type RegisterFormValues } from "@/lib/validators";

export default function RegisterPage() {
  const router = useRouter();
  const { register: registerUser } = useAuth();
  const { toast } = useToast();
  const [serverError, setServerError] = useState<string | null>(null);

  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm<RegisterFormValues>({
    resolver: zodResolver(registerSchema),
  });

  const onSubmit = async (values: RegisterFormValues) => {
    setServerError(null);
    try {
      await registerUser(values.email, values.password, values.full_name);
      toast("Account created!", {
        description: "Next, upload your resume to analyze skills and match live jobs.",
        variant: "success",
      });
      router.push("/dashboard/resume");
    } catch (err) {
      setServerError(err instanceof ApiError ? err.message : "Could not create account.");
    }
  };

  return (
    <div className="min-h-screen flex flex-col items-center justify-center px-4 py-12">
      <div className="mb-8">
        <BrandLogo />
      </div>

      <Card className="w-full max-w-md p-7 sm:p-9">
        <h1 className="font-[var(--font-display)] text-2xl font-extrabold text-[#15213D]">
          Create your account
        </h1>
        <p className="mt-1.5 text-sm text-[#747B8B]">
          Start with your resume to unlock personalized job discovery and roadmaps.
        </p>

        {serverError && (
          <div
            role="alert"
            className="mt-4 flex items-center gap-2 rounded-2xl border border-[#C83E3B]/30 bg-[#FCECEC] px-4 py-3 text-xs text-[#C83E3B]"
          >
            <AlertCircle className="h-4 w-4 shrink-0" />
            <span>{serverError}</span>
          </div>
        )}

        <form onSubmit={handleSubmit(onSubmit)} className="mt-6 space-y-4">
          <div>
            <Label htmlFor="full_name">Full Name</Label>
            <Input id="full_name" placeholder="Aarav Sharma" {...register("full_name")} />
            {errors.full_name && <p className="mt-1 text-xs text-[#C83E3B]">{errors.full_name.message}</p>}
          </div>

          <div>
            <Label htmlFor="email">Email Address</Label>
            <Input id="email" type="email" autoComplete="email" placeholder="you@example.com" {...register("email")} />
            {errors.email && <p className="mt-1 text-xs text-[#C83E3B]">{errors.email.message}</p>}
          </div>

          <div>
            <Label htmlFor="password">Password</Label>
            <Input id="password" type="password" autoComplete="new-password" placeholder="At least 8 characters with letters & numbers" {...register("password")} />
            {errors.password && <p className="mt-1 text-xs text-[#C83E3B]">{errors.password.message}</p>}
          </div>

          <div>
            <Label htmlFor="confirmPassword">Confirm Password</Label>
            <Input id="confirmPassword" type="password" autoComplete="new-password" placeholder="Repeat your password" {...register("confirmPassword")} />
            {errors.confirmPassword && <p className="mt-1 text-xs text-[#C83E3B]">{errors.confirmPassword.message}</p>}
          </div>

          <Button type="submit" className="w-full" loading={isSubmitting}>
            Create Account
            <ArrowRight className="h-4 w-4" />
          </Button>
        </form>

        <p className="mt-6 text-center text-sm text-[#747B8B]">
          Already have an account?{" "}
          <Link href="/login" className="font-semibold text-[#0047FF] hover:underline">
            Sign in
          </Link>
        </p>
      </Card>
    </div>
  );
}
