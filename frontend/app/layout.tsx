import type { Metadata } from "next";
import { Inter, Noto_Sans_Devanagari } from "next/font/google";

import { PwaManager } from "@/components/pwa/pwa-manager";
import { AuthProvider } from "@/hooks/use-auth";
import { LanguageProvider } from "@/hooks/use-language";
import "./globals.css";

const inter = Inter({
  subsets: ["latin"],
  weight: ["400", "500", "600", "700"],
  variable: "--font-inter",
  display: "swap",
});

const notoDevanagari = Noto_Sans_Devanagari({
  subsets: ["devanagari"],
  weight: ["400", "500", "600", "700"],
  variable: "--font-devanagari",
  display: "swap",
});

export const metadata: Metadata = {
  title: {
    default: "LocalLift — From Local Business to Digital Brand",
    template: "%s | LocalLift",
  },
  description:
    "AI-powered storefront, product catalogue, simple CRM, order tracking, and Marathi/Hindi/English marketing assistant for Indian small businesses.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en" className={`${inter.variable} ${notoDevanagari.variable}`}>
      <body className="min-h-screen bg-surface text-text-primary antialiased">
        <LanguageProvider>
          <AuthProvider>{children}</AuthProvider>
          <PwaManager />
        </LanguageProvider>
      </body>
    </html>
  );
}
