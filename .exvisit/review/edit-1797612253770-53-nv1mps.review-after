import type { MetadataRoute } from "next";
import { apiFetch, SITE_URL } from "@/lib/api";

type SitemapData = {
  site: string;
  products: { slug: string; lastmod: string; name: string; image?: string | null }[];
};

export const dynamic = "force-dynamic";
export const revalidate = 0;

/** Sitemap is generated from MongoDB on every request, so publishing changes it immediately. */
export default async function sitemap(): Promise<MetadataRoute.Sitemap> {
  const base = (process.env.NEXT_PUBLIC_SITE_URL || SITE_URL).replace(/\/$/, "");
  const data = await apiFetch<SitemapData>("/api/sitemap", { cache: "no-store" });
  const now = new Date();

  const staticPages: MetadataRoute.Sitemap = [
    { url: `${base}/`, lastModified: now, changeFrequency: "weekly", priority: 1 },
    { url: `${base}/products`, lastModified: now, changeFrequency: "daily", priority: 0.9 },
    { url: `${base}/about`, lastModified: now, changeFrequency: "monthly", priority: 0.6 },
    { url: `${base}/contact`, lastModified: now, changeFrequency: "monthly", priority: 0.7 },
    { url: `${base}/privacy-policy`, lastModified: now, changeFrequency: "yearly", priority: 0.2 },
    { url: `${base}/terms-and-conditions`, lastModified: now, changeFrequency: "yearly", priority: 0.2 },
    { url: `${base}/pharmaceutical-disclaimer`, lastModified: now, changeFrequency: "yearly", priority: 0.3 },
  ];

  const productPages: MetadataRoute.Sitemap = (data?.products ?? []).map((product) => ({
    url: `${base}/products/${product.slug}`,
    lastModified: product.lastmod ? new Date(product.lastmod) : now,
    changeFrequency: "weekly",
    priority: 0.8,
    ...(product.image
      ? {
          images: [
            product.image.startsWith("http") ? product.image : `${base}${product.image}`,
          ],
        }
      : {}),
  }));

  return [...staticPages, ...productPages];
}
