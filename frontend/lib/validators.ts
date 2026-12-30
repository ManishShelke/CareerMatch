import { z } from "zod";

export const loginSchema = z.object({
  email: z.string().email("Enter a valid email address."),
  password: z.string().min(1, "Password is required."),
});

export const registerSchema = z
  .object({
    full_name: z.string().min(2, "Enter your full name.").max(120),
    email: z.string().email("Enter a valid email address."),
    password: z
      .string()
      .min(8, "Use at least 8 characters.")
      .regex(/[A-Za-z]/, "Include at least one letter.")
      .regex(/[0-9]/, "Include at least one number."),
    confirmPassword: z.string(),
  })
  .refine((data) => data.password === data.confirmPassword, {
    message: "Passwords do not match.",
    path: ["confirmPassword"],
  });

export const passwordResetRequestSchema = z.object({
  email: z.string().email("Enter a valid email address."),
});

export const passwordResetConfirmSchema = z.object({
  token: z.string().min(16, "Enter the full reset token."),
  new_password: z
    .string()
    .min(8, "Use at least 8 characters.")
    .regex(/[A-Za-z]/, "Include at least one letter.")
    .regex(/[0-9]/, "Include at least one number."),
});

export const profileEditSchema = z.object({
  full_name: z.string().max(255).optional().or(z.literal("")),
  phone: z.string().max(64).optional().or(z.literal("")),
  location: z.string().max(255).optional().or(z.literal("")),
  linkedin_url: z.string().url("Enter a valid URL").optional().or(z.literal("")),
  github_url: z.string().url("Enter a valid URL").optional().or(z.literal("")),
  portfolio_url: z.string().url("Enter a valid URL").optional().or(z.literal("")),
  summary: z.string().max(2000).optional().or(z.literal("")),
  experience_years: z.coerce.number().min(0).max(50).optional(),
});

export const discoverCustomUrlSchema = z.object({
  career_url: z.string().url("Enter a full public https:// career page URL."),
});

export type LoginFormValues = z.infer<typeof loginSchema>;
export type RegisterFormValues = z.infer<typeof registerSchema>;
export type ProfileEditFormValues = z.infer<typeof profileEditSchema>;
