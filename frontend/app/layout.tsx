import type { Metadata } from "next";
import { Archivo_Narrow, Inter } from "next/font/google";
import { SITE_URL } from "@/lib/api";
import "./globals.css";

const display = Archivo_Narrow({
  subsets: ["latin"],
  weight: ["500", "600", "700"],
  variable: "--font-display",
  display: "swap",
});

const body = Inter({
  subsets: ["latin"],
  variable: "--font-body",
  display: "swap",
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
