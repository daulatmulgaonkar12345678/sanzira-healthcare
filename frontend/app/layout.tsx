import type { Metadata } from "next";
import localFont from "next/font/local";
import { SITE_URL } from "@/lib/api";
import "./globals.css";

/**
 * Fonts are bundled with the repository (SIL Open Font License) instead of
 * fetched from Google at build time: a network hop to fonts.googleapis.com
 * made the Vercel build fail whenever that request could not be completed.
 */
const display = localFont({
  src: [
    {
      path: "../fonts/archivo-narrow-latin.woff2",
      // One variable file covers the whole weight range used by the site.
      weight: "400 700",
      style: "normal",
    },
    {
      path: "../fonts/archivo-narrow-latin-ext.woff2",
      weight: "400 700",
      style: "normal",
    },
  ],
  variable: "--font-display",
  display: "swap",
  fallback: ["Archivo Narrow", "Arial Narrow", "system-ui", "sans-serif"],
});

const body = localFont({
  src: [
    { path: "../fonts/inter-latin.woff2", weight: "100 900", style: "normal" },
    { path: "../fonts/inter-latin-ext.woff2", weight: "100 900", style: "normal" },
  ],
  variable: "--font-body",
  display: "swap",
  fallback: ["Inter", "system-ui", "-apple-system", "Segoe UI", "sans-serif"],
});

export const metadata: Metadata = {
  metadataBase: new URL(SITE_URL),
  title: {
    default: "Sanzira Healthcare | Pharmaceutical Products, Pune",
    template: "%s | Sanzira Healthcare",
  },
  description:
    "SANZIRA HEALTHCARE PRIVATE LIMITED, Pune. Browse the Sanzira pharmaceutical product catalogue and request verified product information.",
  applicationName: "Sanzira Healthcare",
  robots: { index: true, follow: true },
  icons: { icon: "/icon.svg" },
  openGraph: {
    type: "website",
    siteName: "Sanzira Healthcare",
    locale: "en_IN",
    url: SITE_URL,
    title: "Sanzira Healthcare | Pharmaceutical Products, Pune",
    description:
      "SANZIRA HEALTHCARE PRIVATE LIMITED, Pune. Browse the Sanzira pharmaceutical product catalogue and request verified product information.",
    images: [{ url: "/og-default.png", width: 1200, height: 630, alt: "Sanzira Healthcare Private Limited" }],
  },
  twitter: {
    card: "summary_large_image",
    title: "Sanzira Healthcare | Pharmaceutical Products, Pune",
    description:
      "SANZIRA HEALTHCARE PRIVATE LIMITED, Pune. Browse the Sanzira pharmaceutical product catalogue and request verified product information.",
    images: ["/og-default.png"],
  },
};

/**
 * Root layout: the document shell only.
 *
 * The public site chrome lives in the (site) route group and the administration
 * chrome in /admin, so the two never bleed into each other.
 */
export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en-IN" className={`${display.variable} ${body.variable}`}>
      <body className="flex min-h-screen flex-col">{children}</body>
    </html>
  );
}
