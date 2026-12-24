"use client";

import { zodResolver } from "@hookform/resolvers/zod";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { AlertCircle, CheckCircle2, Loader2 } from "lucide-react";
import { useEffect, useState } from "react";
import { useForm } from "react-hook-form";

import { BrandLogo } from "@/components/layout/brand-logo";
import { LanguageSwitcher } from "@/components/layout/language-switcher";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { FieldError, Input, Select } from "@/components/ui/input";
import { useAuth } from "@/hooks/use-auth";
import { useLanguage } from "@/hooks/use-language";
import { ApiError, authApi } from "@/lib/api";
import { registerSchema, type RegisterFormValues } from "@/lib/validators";

export default function RegisterPage() {
  const router = useRouter();
  const { user, needsOnboarding, loading, setSessionData } = useAuth();
  const { locale, setLocale } = useLanguage();
  const [serverError, setServerError] = useState<string | null>(null);
  const [successMsg, setSuccessMsg] = useState<string | null>(null);

  const {
    register,
    handleSubmit,
    setValue,
    formState: { errors, isSubmitting },
  } = useForm<RegisterFormValues>({
    resolver: zodResolver(registerSchema),
    defaultValues: {
      full_name: "",
      email: "",
      phone: "",
      preferred_language: locale,
      password: "",
      confirm_password: "",
    },
  });

  useEffect(() => {
    setValue("preferred_language", locale);
  }, [locale, setValue]);

  useEffect(() => {
    if (!loading && user) {
      router.replace(needsOnboarding ? "/onboarding" : "/dashboard");
    }
  }, [loading, user, needsOnboarding, router]);

  const onSubmit = async (values: RegisterFormValues) => {
    setServerError(null);
    setSuccessMsg(null);
    try {
      const data = await authApi.register({
        full_name: values.full_name,
        email: values.email,
        phone: values.phone || undefined,
        preferred_language: values.preferred_language,
        password: values.password,
      });
      setSessionData(data);
      setLocale(data.user.preferred_language);
      setSuccessMsg("Account created! Taking you to business setup...");
      router.push("/onboarding");
    } catch (err) {
      if (err instanceof ApiError) {
        setServerError(err.message);
      } else {
        setServerError("Unable to create account right now. Please try again.");
      }
    }
  };

  return (
    <div className="flex min-h-screen flex-col items-center justify-center bg-surface-muted px-4 py-10">
      <div className="mb-6 flex w-full max-w-md items-center justify-between">
        <BrandLogo />
        <LanguageSwitcher />
      </div>

      <Card className="w-full max-w-md">
        <h1 className="text-2xl font-bold text-navy">Create your LocalLift account</h1>
        <p className="mt-1 text-sm text-text-secondary">
          Step 1 of 2: Register as a business owner, then set up your storefront.
        </p>

        {serverError && (
          <div
            role="alert"
            className="mt-4 flex items-start gap-2.5 rounded-xl border border-error/25 bg-error-soft p-3 text-sm text-error"
          >
            <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" />
            <span>{serverError}</span>
          </div>
        )}

        {successMsg && (
          <div className="mt-4 flex items-start gap-2.5 rounded-xl border border-success/25 bg-success-soft p-3 text-sm text-success">
            <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0" />
            <span>{successMsg}</span>
          </div>
        )}

        <form onSubmit={handleSubmit(onSubmit)} className="mt-6 space-y-4" noValidate>
          <div>
            <label htmlFor="full_name" className="mb-1.5 block text-sm font-medium text-navy">
              Full name
            </label>
            <Input
              id="full_name"
              placeholder="e.g., Ramesh Kulkarni"
              autoComplete="name"
              {...register("full_name")}
            />
            <FieldError message={errors.full_name?.message} />
          </div>

          <div>
            <label htmlFor="email" className="mb-1.5 block text-sm font-medium text-navy">
              Email address
            </label>
            <Input
              id="email"
              type="email"
              placeholder="owner@yourshop.in"
              autoComplete="email"
              {...register("email")}
            />
            <FieldError message={errors.email?.message} />
          </div>

          <div className="grid gap-4 sm:grid-cols-2">
            <div>
              <label htmlFor="phone" className="mb-1.5 block text-sm font-medium text-navy">
                Phone (optional)
              </label>
              <Input
                id="phone"
                type="tel"
                placeholder="+91 98XXXXXXXX"
                autoComplete="tel"
                {...register("phone")}
              />
              <FieldError message={errors.phone?.message} />
            </div>

            <div>
              <label
                htmlFor="preferred_language"
                className="mb-1.5 block text-sm font-medium text-navy"
              >
                Preferred language
              </label>
              <Select id="preferred_language" {...register("preferred_language")}>
                <option value="en">English</option>
                <option value="mr">मराठी (Marathi)</option>
                <option value="hi">हिंदी (Hindi)</option>
              </Select>
              <FieldError message={errors.preferred_language?.message} />
            </div>
          </div>

          <div>
            <label htmlFor="password" className="mb-1.5 block text-sm font-medium text-navy">
              Password
            </label>
            <Input
              id="password"
              type="password"
              placeholder="Min 8 chars, include a letter & number"
              autoComplete="new-password"
              {...register("password")}
            />
            <FieldError message={errors.password?.message} />
          </div>

          <div>
            <label
              htmlFor="confirm_password"
              className="mb-1.5 block text-sm font-medium text-navy"
            >
              Confirm password
            </label>
            <Input
              id="confirm_password"
              type="password"
              placeholder="Re-enter password"
              autoComplete="new-password"
              {...register("confirm_password")}
            />
            <FieldError message={errors.confirm_password?.message} />
          </div>

          <Button type="submit" className="w-full" size="lg" disabled={isSubmitting}>
            {isSubmitting ? (
              <>
                <Loader2 className="h-4 w-4 animate-spin" />
                Creating account...
              </>
            ) : (
              "Create Account & Continue"
            )}
          </Button>
        </form>

        <div className="mt-6 flex flex-col gap-2 border-t border-border-subtle pt-4 text-center text-sm text-text-secondary">
          <p>
            Already have an account?{" "}
            <Link href="/login" className="font-semibold text-primary hover:underline">
              Sign in
            </Link>
          </p>
          <Link href="/" className="text-xs text-text-secondary hover:text-navy">
            ← Back to Homepage
          </Link>
        </div>
      </Card>
    </div>
  );
}
