import { z } from "zod";

export const loginSchema = z.object({
  email: z.string().trim().email("Enter a valid email address."),
  password: z.string().min(1, "Password is required."),
});

export type LoginFormValues = z.infer<typeof loginSchema>;

export const registerSchema = z
  .object({
    full_name: z.string().trim().min(2, "Enter your full name (at least 2 characters)."),
    email: z.string().trim().email("Enter a valid email address."),
    phone: z.string().trim().max(20, "Phone number is too long.").optional().or(z.literal("")),
    preferred_language: z.enum(["en", "mr", "hi"]),
    password: z
      .string()
      .min(8, "Password must be at least 8 characters.")
      .refine((v) => /[A-Za-z]/.test(v) && /\d/.test(v), {
        message: "Include at least one letter and one number.",
      }),
    confirm_password: z.string(),
  })
  .refine((data) => data.password === data.confirm_password, {
    path: ["confirm_password"],
    message: "Passwords do not match.",
  });

export type RegisterFormValues = z.infer<typeof registerSchema>;

export const businessOnboardingSchema = z.object({
  name: z.string().trim().min(2, "Enter your business name.").max(160),
  category_id: z.string().min(1, "Select a business category."),
  slug: z
    .string()
    .trim()
    .toLowerCase()
    .max(100)
    .refine(
      (v) => v === "" || /^[a-z0-9]+(?:-[a-z0-9]+)*$/.test(v),
      "Use lowercase letters, numbers, and hyphens only."
    )
    .optional()
    .or(z.literal("")),
  description: z.string().trim().max(2000).optional().or(z.literal("")),
  phone: z.string().trim().max(20).optional().or(z.literal("")),
  whatsapp_number: z.string().trim().max(20).optional().or(z.literal("")),
  email: z
    .string()
    .trim()
    .email("Enter a valid business email.")
    .optional()
    .or(z.literal("")),
  address: z.string().trim().max(500).optional().or(z.literal("")),
  city: z.string().trim().max(100).optional().or(z.literal("")),
  state: z.string().trim().max(100).optional().or(z.literal("")),
  pincode: z.string().trim().max(12).optional().or(z.literal("")),
});

export type BusinessOnboardingValues = z.infer<typeof businessOnboardingSchema>;

export const businessUpdateSchema = businessOnboardingSchema.extend({
  gstin: z.string().trim().max(20).optional().or(z.literal("")),
  is_public: z.boolean().optional(),
  is_indexed: z.boolean().optional(),
});

export type BusinessUpdateValues = z.infer<typeof businessUpdateSchema>;
