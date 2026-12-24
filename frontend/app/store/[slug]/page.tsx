import type { Metadata } from "next";
import { notFound } from "next/navigation";

import { PublicStorefrontView } from "@/features/storefront/public-storefront-view";
import type { PublicStorefront } from "@/lib/api";

const API_BASE_URL =
  process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000/api/v1";
const SITE_URL =
  process.env.NEXT_PUBLIC_SITE_URL ?? "http://localhost:3000";

async function loadPublicStorefront(slug: string): Promise<PublicStorefront | null> {
  try {
    const res = await fetch(
      `${API_BASE_URL}/storefront/public/${encodeURIComponent(slug)}`,
      { cache: "no-store" }
    );
    if (!res.ok) return null;
    const json = (await res.json()) as { data: PublicStorefront };
    return json.data;
  } catch {
    return null;
  }
}

export async function generateMetadata({
  params,
}: {
  params: Promise<{ slug: string }>;
}): Promise<Metadata> {
  const { slug } = await params;
  const store = await loadPublicStorefront(slug);
  if (!store) {
    return {
      title: "Storefront Not Found",
      robots: { index: false, follow: false },
    };
  }
  const title = store.seo_title || `${store.name} — Digital Storefront`;
  const description =
    store.seo_description ||
    store.headline ||
    store.description ||
    `Browse products and enquire online with ${store.name} on LocalLift.`;
  const canonical = `${SITE_URL.replace(/\/$/, "")}/store/${store.slug}`;
  return {
    title,
    description,
    alternates: { canonical },
    robots: { index: store.is_indexed, follow: store.is_indexed },
    openGraph: {
      title,
      description,
      url: canonical,
      type: "website",
    },
  };
}

export default async function PublicStorefrontPage({
  params,
}: {
  params: Promise<{ slug: string }>;
}) {
  const { slug } = await params;
  const store = await loadPublicStorefront(slug);
  if (!store) {
    notFound();
  }

  const structuredData = {
    "@context": "https://schema.org",
    "@type": "LocalBusiness",
    name: store.name,
    description: store.description || store.headline || undefined,
    url: `${SITE_URL.replace(/\/$/, "")}/store/${store.slug}`,
    telephone: store.phone || undefined,
    address: store.city
      ? {
          "@type": "PostalAddress",
          streetAddress: store.address || undefined,
          addressLocality: store.city,
          addressRegion: store.state || "Maharashtra",
          postalCode: store.pincode || undefined,
          addressCountry: "IN",
        }
      : undefined,
  };

  return (
    <>
      <script
        type="application/ld+json"
        dangerouslySetInnerHTML={{
          __html: JSON.stringify(structuredData).replace(/</g, "\\u003c"),
        }}
      />
      <PublicStorefrontView store={store} />
    </>
  );
}
