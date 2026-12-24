"use client";

import { useRouter } from "next/navigation";
import { AlertCircle, ArrowLeft, ArrowRight, CheckCircle2, Loader2 } from "lucide-react";
import { useEffect, useState } from "react";

import { BrandLogo } from "@/components/layout/brand-logo";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { Input, Select, Textarea } from "@/components/ui/input";
import { useAuth } from "@/hooks/use-auth";
import { useLanguage } from "@/hooks/use-language";
import { ApiError, businessApi, productsApi, type BusinessCategory } from "@/lib/api";

const TOTAL_STEPS = 10;

const STEP_TITLES = {
  mr: [
    "भाषा निवडा",
    "व्यवसायाचे नाव",
    "व्यवसाय प्रकार",
    "फोन आणि व्हॉट्सॲप",
    "दुकानाचा पत्ता",
    "लोगो अपलोड करा",
    "पहिले प्रॉडक्ट जोडा",
    "स्टोअरफ्रंट माहिती",
    "दुकान प्रकाशित करा",
    "सुरू झाले!",
  ],
  en: [
    "Choose Language",
    "Business Name",
    "Business Category",
    "Phone & WhatsApp",
    "Business Location",
    "Upload Logo",
    "Add First Product",
    "Storefront Setup",
    "Publish Storefront",
    "All Set!",
  ],
  hi: [
    "भाषा चुनें",
    "व्यवसाय का नाम",
    "बिजनेस श्रेणी",
    "फोन और व्हाट्सऐप",
    "दुकान का पता",
    "लोगो अपलोड करें",
    "पहला प्रोडक्ट जोड़ें",
    "स्टोरफ्रंट सेटअप",
    "स्टोर पब्लिश करें",
    "शुरू हुआ!",
  ],
};

export default function MarathiFirstOnboardingPage() {
  const router = useRouter();
  const { user, needsOnboarding, loading, refreshAuth } = useAuth();
  const { locale, setLocale } = useLanguage();

  const [step, setStep] = useState(1);
  const [categories, setCategories] = useState<BusinessCategory[]>([]);
  const [name, setName] = useState("");
  const [categoryId, setCategoryId] = useState("");
  const [phone, setPhone] = useState("");
  const [whatsapp, setWhatsapp] = useState("");
  const [city, setCity] = useState("");
  const [address, setAddress] = useState("");
  const [logoFile, setLogoFile] = useState<File | null>(null);
  const [prodName, setProdName] = useState("");
  const [prodPrice, setProdPrice] = useState("");
  const [description, setDescription] = useState("");
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  // Default to Marathi on onboarding entry unless user explicitly switched
  useEffect(() => {
    if (typeof window !== "undefined" && !window.localStorage.getItem("locallift_locale")) {
      setLocale("mr");
    }
  }, [setLocale]);

  useEffect(() => {
    if (!loading && !user) {
      router.replace("/login");
    } else if (!loading && user && !needsOnboarding && step < 10) {
      router.replace("/dashboard");
    }
  }, [loading, user, needsOnboarding, router, step]);

  useEffect(() => {
    businessApi
      .listCategories()
      .then((list) => setCategories(list))
      .catch(() => setError("व्यवसाय प्रकार लोड होऊ शकले नाहीत. / Could not load categories."));
  }, []);

  const title = STEP_TITLES[locale][step - 1] ?? "";
  const pct = Math.round((step / TOTAL_STEPS) * 100);

  const handlePublish = async () => {
    setSaving(true);
    setError(null);
    try {
      await businessApi.create({
        name: name.trim(),
        category_id: categoryId,
        phone: phone || undefined,
        whatsapp_number: whatsapp || phone || undefined,
        city: city || undefined,
        address: address || undefined,
        description: description || undefined,
      });
      if (logoFile) {
        await businessApi.uploadLogo(logoFile).catch(() => undefined);
      }
      if (prodName.trim() && prodPrice) {
        await productsApi
          .create({
            name: prodName.trim(),
            price: Number(prodPrice) || 0,
            stock_quantity: 10,
            status: "active",
            is_featured: true,
          })
          .catch(() => undefined);
      }
      await refreshAuth();
      setStep(10);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to publish business.");
    } finally {
      setSaving(false);
    }
  };

  if (loading || !user) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-surface-muted">
        <Loader2 className="h-6 w-6 animate-spin text-primary" />
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-surface-muted px-4 py-8">
      <div className="mx-auto max-w-xl space-y-5">
        <div className="flex items-center justify-between">
          <BrandLogo />
          <span className="text-xs font-semibold text-primary">
            {step} / {TOTAL_STEPS}
          </span>
        </div>

        <div className="h-2 w-full overflow-hidden rounded-full bg-slate-200">
          <div className="h-full rounded-full bg-primary transition-all" style={{ width: `${pct}%` }} />
        </div>

        <Card className="space-y-5">
          <h1 className="text-xl font-bold text-navy">{title}</h1>

          {error && (
            <div role="alert" className="flex items-center gap-2 rounded-xl border border-error/25 bg-error-soft p-3 text-sm text-error">
              <AlertCircle className="h-4 w-4 shrink-0" />
              <span>{error}</span>
            </div>
          )}

          {step === 1 && (
            <div className="grid gap-3">
              {[
                { code: "mr" as const, label: "मराठी (Marathi) — शिफारस केलेले" },
                { code: "en" as const, label: "English" },
                { code: "hi" as const, label: "हिंदी (Hindi)" },
              ].map((opt) => (
                <button
                  key={opt.code}
                  type="button"
                  onClick={() => setLocale(opt.code)}
                  className={`rounded-xl border p-4 text-left text-sm font-semibold cursor-pointer ${
                    locale === opt.code ? "border-primary bg-primary-soft text-primary" : "border-border-subtle bg-white text-navy"
                  }`}
                >
                  {opt.label}
                </button>
              ))}
            </div>
          )}

          {step === 2 && (
            <div>
              <Input
                placeholder="उदा. सह्याद्री फूड्स अँड मसाले"
                value={name}
                onChange={(e) => setName(e.target.value)}
              />
              <p className="mt-2 text-xs text-text-secondary">
                हे नाव तुमच्या डिजिटल दुकानावर दिसेल.
              </p>
            </div>
          )}

          {step === 3 && (
            <Select value={categoryId} onChange={(e) => setCategoryId(e.target.value)}>
              <option value="">व्यवसाय प्रकार निवडा...</option>
              {categories.map((cat) => (
                <option key={cat.id} value={cat.id}>
                  {locale === "mr" ? cat.name_mr : locale === "hi" ? cat.name_hi : cat.name_en}
                </option>
              ))}
            </Select>
          )}

          {step === 4 && (
            <div className="space-y-3">
              <Input placeholder="फोन नंबर (+91...)" value={phone} onChange={(e) => setPhone(e.target.value)} />
              <Input placeholder="व्हॉट्सॲप नंबर (ऐच्छिक)" value={whatsapp} onChange={(e) => setWhatsapp(e.target.value)} />
            </div>
          )}

          {step === 5 && (
            <div className="space-y-3">
              <Input placeholder="शहर (उदा. करमाळा / पुणे)" value={city} onChange={(e) => setCity(e.target.value)} />
              <Input placeholder="पत्ता / लँडमार्क" value={address} onChange={(e) => setAddress(e.target.value)} />
            </div>
          )}

          {step === 6 && (
            <div className="space-y-2">
              <input
                type="file"
                accept="image/png,image/jpeg,image/webp"
                onChange={(e) => setLogoFile(e.target.files?.[0] ?? null)}
                className="block w-full text-sm text-navy"
              />
              <p className="text-xs text-text-secondary">ऐच्छिक: PNG, JPEG किंवा WebP (Max 2 MB). आता स्किप करू शकता.</p>
            </div>
          )}

          {step === 7 && (
            <div className="space-y-3">
              <Input placeholder="पहिल्या प्रॉडक्टचे नाव (ऐच्छिक)" value={prodName} onChange={(e) => setProdName(e.target.value)} />
              <Input type="number" min="0" placeholder="किंमत ₹ (उदा. 145)" value={prodPrice} onChange={(e) => setProdPrice(e.target.value)} />
            </div>
          )}

          {step === 8 && (
            <Textarea
              placeholder="तुमच्या व्यवसायाबद्दल थोडक्यात माहिती लिहा..."
              value={description}
              onChange={(e) => setDescription(e.target.value)}
            />
          )}

          {step === 9 && (
            <div className="space-y-2 rounded-2xl bg-surface-muted p-4 text-sm text-navy">
              <p><strong>नाव:</strong> {name}</p>
              <p><strong>शहर:</strong> {city || "—"}</p>
              <p><strong>पहिले प्रॉडक्ट:</strong> {prodName || "नंतर जोडू शकता"}</p>
              <p className="text-xs text-text-secondary">खालील बटण दाबल्यानंतर तुमचे डिजिटल दुकान तयार होईल.</p>
            </div>
          )}

          {step === 10 && (
            <div className="py-4 text-center">
              <CheckCircle2 className="mx-auto h-12 w-12 text-success" />
              <h2 className="mt-3 text-lg font-bold text-navy">अभिनंदन! तुमचे दुकान तयार आहे.</h2>
              <p className="mt-1 text-sm text-text-secondary">
                आता डॅशबोर्डवर जाऊन प्रॉडक्ट्स, चौकशी आणि QR कोड सांभाळा.
              </p>
              <Button className="mt-5 w-full" onClick={() => router.push("/dashboard")}>
                डॅशबोर्डवर जा
              </Button>
            </div>
          )}

          {step < 10 && (
            <div className="flex items-center justify-between pt-2">
              <Button
                variant="outline"
                disabled={step === 1}
                onClick={() => setStep((s) => Math.max(1, s - 1))}
              >
                <ArrowLeft className="h-4 w-4" /> मागे
              </Button>

              {step === 9 ? (
                <Button disabled={saving || !name.trim() || !categoryId} onClick={() => void handlePublish()}>
                  {saving ? <Loader2 className="h-4 w-4 animate-spin" /> : null}
                  दुकान प्रकाशित करा
                </Button>
              ) : (
                <Button
                  onClick={() => {
                    if (step === 2 && name.trim().length < 2) {
                      setError("कृपया व्यवसायाचे नाव लिहा.");
                      return;
                    }
                    if (step === 3 && !categoryId) {
                      setError("कृपया व्यवसाय प्रकार निवडा.");
                      return;
                    }
                    setError(null);
                    setStep((s) => s + 1);
                  }}
                >
                  पुढे <ArrowRight className="h-4 w-4" />
                </Button>
              )}
            </div>
          )}
        </Card>
      </div>
    </div>
  );
}
