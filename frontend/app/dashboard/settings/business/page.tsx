"use client";

import { zodResolver } from "@hookform/resolvers/zod";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { AlertCircle, ArrowLeft, CheckCircle2, Loader2, Upload } from "lucide-react";
import { useEffect, useState, type ChangeEvent } from "react";
import { useForm } from "react-hook-form";

import { BrandLogo } from "@/components/layout/brand-logo";
import { LanguageSwitcher } from "@/components/layout/language-switcher";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { FieldError, Input, Select, Textarea } from "@/components/ui/input";
import { useAuth } from "@/hooks/use-auth";
import { useLanguage } from "@/hooks/use-language";
import {
  ApiError,
  businessApi,
  resolveBackendAssetUrl,
  type BusinessCategory,
  type BusinessProfile,
} from "@/lib/api";
import { businessUpdateSchema, type BusinessUpdateValues } from "@/lib/validators";

export default function BusinessSettingsPage() {
  const router = useRouter();
  const { user, needsOnboarding, loading, refreshAuth } = useAuth();
  const { locale } = useLanguage();
  const [business, setBusiness] = useState<BusinessProfile | null>(null);
  const [categories, setCategories] = useState<BusinessCategory[]>([]);
  const [fetching, setFetching] = useState(true);
  const [uploadingLogo, setUploadingLogo] = useState(false);
  const [serverError, setServerError] = useState<string | null>(null);
  const [successMsg, setSuccessMsg] = useState<string | null>(null);

  const {
    register,
    handleSubmit,
    reset,
    formState: { errors, isSubmitting },
  } = useForm<BusinessUpdateValues>({
    resolver: zodResolver(businessUpdateSchema),
  });

  useEffect(() => {
    if (!loading && !user) {
      router.replace("/login");
    } else if (!loading && user && needsOnboarding) {
      router.replace("/onboarding");
    }
  }, [loading, user, needsOnboarding, router]);

  useEffect(() => {
    if (!user || needsOnboarding) return;
    let active = true;
    Promise.all([businessApi.getCurrent(), businessApi.listCategories()])
      .then(([biz, cats]) => {
        if (!active) return;
        setBusiness(biz);
        setCategories(cats);
        reset({
          name: biz.name,
          category_id: biz.category_id,
          slug: biz.slug,
          description: biz.description ?? "",
          phone: biz.phone ?? "",
          whatsapp_number: biz.whatsapp_number ?? "",
          email: biz.email ?? "",
          address: biz.address ?? "",
          city: biz.city ?? "",
          state: biz.state ?? "",
          pincode: biz.pincode ?? "",
          gstin: biz.gstin ?? "",
          is_public: biz.is_public,
          is_indexed: biz.is_indexed,
        });
      })
      .catch((err) => {
        if (active) {
          setServerError(err instanceof ApiError ? err.message : "Failed to load settings.");
        }
      })
      .finally(() => {
        if (active) setFetching(false);
      });
    return () => {
      active = false;
    };
  }, [user, needsOnboarding, reset]);

  const isOwner = business?.member_role === "owner";

  const onSubmit = async (values: BusinessUpdateValues) => {
    if (!isOwner) return;
    setServerError(null);
    setSuccessMsg(null);
    try {
      const updated = await businessApi.updateCurrent({
        name: values.name,
        category_id: values.category_id,
        description: values.description || "",
        phone: values.phone || "",
        whatsapp_number: values.whatsapp_number || "",
        email: values.email || "",
        address: values.address || "",
        city: values.city || "",
        state: values.state || "",
        pincode: values.pincode || "",
        gstin: values.gstin || "",
        is_public: values.is_public,
        is_indexed: values.is_indexed,
      });
      setBusiness(updated);
      await refreshAuth();
      setSuccessMsg("Business profile updated successfully.");
    } catch (err) {
      setServerError(err instanceof ApiError ? err.message : "Update failed.");
    }
  };

  const handleLogoUpload = async (event: ChangeEvent<HTMLInputElement>) => {
    const file = event.target.files?.[0];
    if (!file || !isOwner) return;
    setUploadingLogo(true);
    setServerError(null);
    setSuccessMsg(null);
    try {
      const res = await businessApi.uploadLogo(file);
      setBusiness((prev) => (prev ? { ...prev, logo_url: res.logo_url } : prev));
      setSuccessMsg("Logo uploaded successfully.");
    } catch (err) {
      setServerError(err instanceof ApiError ? err.message : "Logo upload failed.");
    } finally {
      setUploadingLogo(false);
    }
  };

  if (loading || fetching) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-surface-muted">
        <Loader2 className="h-6 w-6 animate-spin text-primary" />
      </div>
    );
  }

  const logoSrc = resolveBackendAssetUrl(business?.logo_url ?? null);

  return (
    <div className="min-h-screen bg-surface-muted px-4 py-8">
      <div className="mx-auto max-w-2xl space-y-6">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <BrandLogo />
          <div className="flex items-center gap-3">
            <LanguageSwitcher />
            <Link
              href="/dashboard"
              className="inline-flex h-10 items-center gap-1.5 rounded-xl border border-border-subtle bg-white px-3.5 text-sm font-medium text-navy hover:bg-surface-muted"
            >
              <ArrowLeft className="h-4 w-4" />
              Dashboard
            </Link>
          </div>
        </div>

        <Card>
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h1 className="text-xl font-bold text-navy sm:text-2xl">Business Profile Settings</h1>
            <Badge variant={isOwner ? "primary" : "warning"}>
              Role: {business?.member_role ?? "viewer"}
            </Badge>
          </div>
          {!isOwner && (
            <p className="mt-2 text-sm text-warning">
              Only the Business Owner can modify these settings.
            </p>
          )}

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

          <div className="mt-6 flex flex-wrap items-center gap-4 rounded-2xl border border-border-subtle bg-surface-muted p-4">
            {logoSrc ? (
              // eslint-disable-next-line @next/next/no-img-element
              <img
                src={logoSrc}
                alt="Current business logo"
                className="h-16 w-16 rounded-2xl border border-border-subtle object-cover"
              />
            ) : (
              <div className="flex h-16 w-16 items-center justify-center rounded-2xl bg-white text-xs text-text-secondary border border-border-subtle">
                No Logo
              </div>
            )}
            <div>
              <label
                htmlFor="settings_logo"
                className={`inline-flex h-10 items-center gap-2 rounded-xl border border-border-subtle bg-white px-4 text-sm font-medium text-navy ${
                  isOwner ? "cursor-pointer hover:bg-slate-50" : "opacity-50"
                }`}
              >
                {uploadingLogo ? (
                  <Loader2 className="h-4 w-4 animate-spin" />
                ) : (
                  <Upload className="h-4 w-4" />
                )}
                {uploadingLogo ? "Uploading..." : "Upload Logo"}
              </label>
              <input
                id="settings_logo"
                type="file"
                accept="image/png,image/jpeg,image/webp"
                className="sr-only"
                disabled={!isOwner || uploadingLogo}
                onChange={handleLogoUpload}
              />
              <p className="mt-1 text-xs text-text-secondary">
                PNG, JPEG, or WebP · Max 2 MB · Validated server-side
              </p>
            </div>
          </div>

          <form onSubmit={handleSubmit(onSubmit)} className="mt-6 space-y-4" noValidate>
            <div className="grid gap-4 sm:grid-cols-2">
              <div className="sm:col-span-2">
                <label className="mb-1.5 block text-sm font-medium text-navy">Business name</label>
                <Input disabled={!isOwner} {...register("name")} />
                <FieldError message={errors.name?.message} />
              </div>

              <div>
                <label className="mb-1.5 block text-sm font-medium text-navy">Category</label>
                <Select disabled={!isOwner} {...register("category_id")}>
                  {categories.map((cat) => (
                    <option key={cat.id} value={cat.id}>
                      {locale === "mr" ? cat.name_mr : locale === "hi" ? cat.name_hi : cat.name_en}
                    </option>
                  ))}
                </Select>
                <FieldError message={errors.category_id?.message} />
              </div>

              <div>
                <label className="mb-1.5 block text-sm font-medium text-navy">
                  Storefront URL (read-only)
                </label>
                <Input disabled value={`locallift.in/store/${business?.slug ?? ""}`} />
              </div>
            </div>

            <div>
              <label className="mb-1.5 block text-sm font-medium text-navy">Description</label>
              <Textarea disabled={!isOwner} {...register("description")} />
            </div>

            <div className="grid gap-4 sm:grid-cols-3">
              <div>
                <label className="mb-1.5 block text-sm font-medium text-navy">Phone</label>
                <Input disabled={!isOwner} {...register("phone")} />
              </div>
              <div>
                <label className="mb-1.5 block text-sm font-medium text-navy">WhatsApp</label>
                <Input disabled={!isOwner} {...register("whatsapp_number")} />
              </div>
              <div>
                <label className="mb-1.5 block text-sm font-medium text-navy">Email</label>
                <Input disabled={!isOwner} type="email" {...register("email")} />
                <FieldError message={errors.email?.message} />
              </div>
            </div>

            <div>
              <label className="mb-1.5 block text-sm font-medium text-navy">Address</label>
              <Input disabled={!isOwner} {...register("address")} />
            </div>

            <div className="grid gap-4 sm:grid-cols-3">
              <div>
                <label className="mb-1.5 block text-sm font-medium text-navy">City</label>
                <Input disabled={!isOwner} {...register("city")} />
              </div>
              <div>
                <label className="mb-1.5 block text-sm font-medium text-navy">State</label>
                <Input disabled={!isOwner} {...register("state")} />
              </div>
              <div>
                <label className="mb-1.5 block text-sm font-medium text-navy">PIN code</label>
                <Input disabled={!isOwner} {...register("pincode")} />
              </div>
            </div>

            <div className="grid gap-4 sm:grid-cols-2">
              <div>
                <label className="mb-1.5 block text-sm font-medium text-navy">
                  GSTIN (optional)
                </label>
                <Input disabled={!isOwner} placeholder="27AAAAA0000A1Z5" {...register("gstin")} />
              </div>
              <div className="flex flex-col justify-center gap-2 text-sm text-navy">
                <label className="inline-flex items-center gap-2">
                  <input type="checkbox" disabled={!isOwner} {...register("is_public")} />
                  Public storefront enabled
                </label>
                <label className="inline-flex items-center gap-2">
                  <input type="checkbox" disabled={!isOwner} {...register("is_indexed")} />
                  Allow search engine indexing
                </label>
              </div>
            </div>

            {isOwner && (
              <Button type="submit" size="lg" className="w-full" disabled={isSubmitting}>
                {isSubmitting ? (
                  <>
                    <Loader2 className="h-4 w-4 animate-spin" />
                    Saving changes...
                  </>
                ) : (
                  "Save Business Profile"
                )}
              </Button>
            )}
          </form>
        </Card>
      </div>
    </div>
  );
}
