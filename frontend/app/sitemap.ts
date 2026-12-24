import type { MetadataRoute } from "next";

const SITE_URL = process.env.NEXT_PUBLIC_SITE_URL ?? "http://localhost:3000";
const API_BASE_URL =
  process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000/api/v1";

export default async function sitemap(): Promise<MetadataRoute.Sitemap> {
  const entries: MetadataRoute.Sitemap = [
    { url: `${SITE_URL}/`, lastModified: new Date() },
    { url: `${SITE_URL}/login`, lastModified: new Date() },
    { url: `${SITE_URL}/register`, lastModified: new Date() },
  ];

  try {
    const res = await fetch(`${API_BASE_URL}/storefront/public-sitemap`, {
      cache: "no-store",
    });
    if (res.ok) {
      const json = (await res.json()) as {
        data: Array<{ slug: string; updated_at: string }>;
      };
      for (const item of json.data) {
        entries.push({
          url: `${SITE_URL}/store/${item.slug}`,
          lastModified: new Date(item.updated_at),
        });
      }
    }
  } catch {
    // API unavailable at build time; static pages still listed
  }

  return entries;
}
