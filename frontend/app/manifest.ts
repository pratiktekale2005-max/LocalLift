import type { MetadataRoute } from "next";

export default function manifest(): MetadataRoute.Manifest {
  return {
    name: "LocalLift — Small Business Growth SaaS",
    short_name: "LocalLift",
    description: "From Local Business to Digital Brand. Digital storefront, CRM, orders, inventory, and AI tools.",
    start_url: "/",
    display: "standalone",
    background_color: "#F5F7FC",
    theme_color: "#2455D6",
    orientation: "portrait",
    icons: [
      {
        src: "/icons/icon-192.svg",
        sizes: "192x192",
        type: "image/svg+xml",
        purpose: "any",
      },
      {
        src: "/icons/icon-512.svg",
        sizes: "512x512",
        type: "image/svg+xml",
        purpose: "maskable",
      },
    ],
  };
}
