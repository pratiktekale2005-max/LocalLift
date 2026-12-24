"use client";

import { Globe } from "lucide-react";

import { useLanguage } from "@/hooks/use-language";
import { LOCALE_LABELS, type Locale } from "@/lib/i18n/translations";
import { cn } from "@/lib/utils";

const LOCALES: Locale[] = ["en", "mr", "hi"];

export function LanguageSwitcher({
  className,
  onSelectLocale,
}: {
  className?: string;
  onSelectLocale?: (locale: Locale) => void;
}) {
  const { locale, setLocale } = useLanguage();

  return (
    <div
      className={cn(
        "inline-flex items-center gap-1 rounded-xl border border-border-subtle bg-surface-muted p-1",
        className
      )}
      role="group"
      aria-label="Select language"
    >
      <Globe className="ml-1.5 h-3.5 w-3.5 text-text-secondary shrink-0" />
      {LOCALES.map((code) => (
        <button
          key={code}
          type="button"
          onClick={() => {
            setLocale(code);
            onSelectLocale?.(code);
          }}
          className={cn(
            "rounded-lg px-2 py-1 text-xs font-medium transition-colors cursor-pointer",
            locale === code
              ? "bg-white text-primary shadow-xs"
              : "text-text-secondary hover:text-navy"
          )}
          aria-pressed={locale === code}
        >
          {LOCALE_LABELS[code]}
        </button>
      ))}
    </div>
  );
}
