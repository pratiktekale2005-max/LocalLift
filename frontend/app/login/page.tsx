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
import { FieldError, Input } from "@/components/ui/input";
import { useAuth } from "@/hooks/use-auth";
import { useLanguage } from "@/hooks/use-language";
import { ApiError, authApi } from "@/lib/api";
import { loginSchema, type LoginFormValues } from "@/lib/validators";

export default function LoginPage() {
  const router = useRouter();
  const { user, needsOnboarding, loading, setSessionData } = useAuth();
  const { setLocale } = useLanguage();
  const [serverError, setServerError] = useState<string | null>(null);
  const [successMsg, setSuccessMsg] = useState<string | null>(null);

  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm<LoginFormValues>({
    resolver: zodResolver(loginSchema),
    defaultValues: { email: "", password: "" },
  });

  useEffect(() => {
    if (!loading && user) {
      router.replace(needsOnboarding ? "/onboarding" : "/dashboard");
    }
  }, [loading, user, needsOnboarding, router]);

  const onSubmit = async (values: LoginFormValues) => {
    setServerError(null);
    setSuccessMsg(null);
    try {
      const data = await authApi.login(values);
      setSessionData(data);
      setLocale(data.user.preferred_language);
      setSuccessMsg("Signed in successfully. Redirecting...");
      router.push(data.needs_onboarding ? "/onboarding" : "/dashboard");
    } catch (err) {
      if (err instanceof ApiError) {
        setServerError(err.message);
      } else {
        setServerError("Unable to sign in right now. Please try again.");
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
        <h1 className="text-2xl font-bold text-navy">Sign in to LocalLift</h1>
        <p className="mt-1 text-sm text-text-secondary">
          Access your business dashboard, storefront, and settings.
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
            <label htmlFor="email" className="mb-1.5 block text-sm font-medium text-navy">
              Email address
            </label>
            <Input
              id="email"
              type="email"
              autoComplete="email"
              placeholder="owner@yourshop.in"
              {...register("email")}
            />
            <FieldError message={errors.email?.message} />
          </div>

          <div>
            <label htmlFor="password" className="mb-1.5 block text-sm font-medium text-navy">
              Password
            </label>
            <Input
              id="password"
              type="password"
              autoComplete="current-password"
              placeholder="Enter your password"
              {...register("password")}
            />
            <FieldError message={errors.password?.message} />
          </div>

          <Button type="submit" className="w-full" size="lg" disabled={isSubmitting}>
            {isSubmitting ? (
              <>
                <Loader2 className="h-4 w-4 animate-spin" />
                Signing in...
              </>
            ) : (
              "Sign In"
            )}
          </Button>
        </form>

        <div className="mt-6 flex flex-col gap-2 border-t border-border-subtle pt-4 text-center text-sm text-text-secondary">
          <p>
            New to LocalLift?{" "}
            <Link href="/register" className="font-semibold text-primary hover:underline">
              Create your free account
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
