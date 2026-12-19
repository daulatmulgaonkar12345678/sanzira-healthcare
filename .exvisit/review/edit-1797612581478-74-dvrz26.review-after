import Link from "next/link";
import { AlertTriangle, CheckCircle2, ExternalLink, Info } from "lucide-react";
import { apiFetch, formatDate } from "@/lib/api";
import type { SeoOverview } from "@/lib/types";

export const dynamic = "force-dynamic";

export const metadata = {
  title: "SEO overview · Administration",
  robots: { index: false, follow: false },
};

const CONSOLE_STEPS = [
  "Verify the domain in Google Search Console (DNS or HTML file).",
  "Submit the sitemap URL shown above under Sitemaps.",
  "Use URL Inspection on a product URL to request crawling after publishing.",
  "Check Index coverage weekly; fix anything reported as duplicate or excluded.",
  "Validate structured data with the Rich Results Test before and after changes.",
];

export default async function AdminSeoPage() {
  const seo = await apiFetch<SeoOverview>("/api/admin/seo", { auth: true, cache: "no-store" });

  if (!seo) {
    return (
      <div className="border border-danger/30 bg-danger/5 p-6 text-sm text-danger">
        The SEO overview could not be loaded. Check that the API service is running.
      </div>
    );
  }

  const errors = seo.issues.filter((issue) => issue.level === "error");
  const warnings = seo.issues.filter((issue) => issue.level !== "error");
  const coverage = [
    { label: "Published products", value: seo.published_products, of: seo.published_products },
    { label: "With canonical URL", value: seo.with_canonical, of: seo.published_products },
    { label: "With meta description", value: seo.with_meta_description, of: seo.published_products },
    { label: "With Open Graph image", value: seo.with_og_image, of: seo.published_products },
  ];

  return (
    <div className="space-y-6">
      <header>
        <p className="eyebrow">Discoverability</p>
        <h1 className="mt-1.5 text-[1.75rem]">SEO overview</h1>
        <p className="mt-1 text-sm text-ink-soft">
          Every published product gets a slug, title, description, canonical URL and sitemap entry automatically.
          This page reports what the database actually contains.
        </p>
      </header>

      <section aria-label="Site files" className="grid gap-3 border border-line bg-paper p-5 sm:grid-cols-2">
        <div>
          <p className="label">Canonical site URL</p>
          <p className="break-all font-mono text-sm">{seo.site_url}</p>
        </div>
        <div>
          <p className="label">Last audit</p>
          <p className="text-sm">{formatDate(seo.last_audit, true)}</p>
        </div>
        <div className="sm:col-span-2 flex flex-wrap gap-4 text-sm">
          <a
            href={seo.sitemap_url}
            target="_blank"
            rel="noreferrer"
            className="inline-flex items-center gap-1.5 text-accent hover:text-accent-deep"
          >
            Open sitemap.xml <ExternalLink className="h-3.5 w-3.5" aria-hidden />
          </a>
          <a
            href={seo.robots_url}
            target="_blank"
            rel="noreferrer"
            className="inline-flex items-center gap-1.5 text-accent hover:text-accent-deep"
          >
            Open robots.txt <ExternalLink className="h-3.5 w-3.5" aria-hidden />
          </a>
        </div>
      </section>

      <section aria-label="SEO coverage" className="grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
        {coverage.map((item) => (
          <div key={item.label} className="border border-line bg-paper p-5">
            <p className="text-[0.75rem] font-medium uppercase tracking-[0.1em] text-ink-soft">{item.label}</p>
            <p className="mt-2 font-display text-[2rem] leading-none tabular-nums">{item.value}</p>
            <p className="mt-2 text-xs text-ink-soft">
              {item.of > 0 ? `${Math.round((item.value / item.of) * 100)}% of published products` : "No published products yet"}
            </p>
          </div>
        ))}
      </section>

      <section className="border border-line bg-paper">
        <div className="flex flex-wrap items-center justify-between gap-2 border-b border-line px-5 py-4">
          <h2 className="text-[1.0625rem]">Issues found in published products</h2>
          <p className="text-xs text-ink-soft">
            {errors.length} error{errors.length === 1 ? "" : "s"} · {warnings.length} warning
            {warnings.length === 1 ? "" : "s"}
          </p>
        </div>
        {seo.issues.length === 0 ? (
          <p className="flex items-center gap-2 px-5 py-8 text-sm text-accent-deep">
            <CheckCircle2 className="h-4 w-4" aria-hidden /> No issues found. Every published product has a complete
            generated metadata set.
          </p>
        ) : (
          <ul className="divide-y divide-line">
            {seo.issues.map((issue, index) => (
              <li
                key={`${issue.id}-${issue.issue}-${index}`}
                className="flex flex-wrap items-center justify-between gap-3 px-5 py-3 text-sm"
              >
                <Link href={`/admin/products/${issue.id}`} className="font-medium hover:text-accent">
                  {issue.name}
                </Link>
                <span
                  className={`inline-flex items-center gap-1.5 ${
                    issue.level === "error" ? "text-danger" : "text-warn"
                  }`}
                >
                  {issue.level === "error" ? (
                    <AlertTriangle className="h-3.5 w-3.5" aria-hidden />
                  ) : (
                    <Info className="h-3.5 w-3.5" aria-hidden />
                  )}
                  {issue.issue}
                </span>
              </li>
            ))}
          </ul>
        )}
      </section>

      <div className="grid gap-6 xl:grid-cols-2">
        <section className="border border-line bg-paper p-5">
          <h2 className="text-[1.0625rem]">Google Search Console</h2>
          <ol className="mt-3 space-y-2 text-sm text-ink-soft">
            {CONSOLE_STEPS.map((step) => (
              <li key={step} className="border-l-2 border-accent/25 pl-3">
                {step}
              </li>
            ))}
          </ol>
          <p className="mt-4 border-t border-line pt-3 text-xs text-ink-soft">
            Submitting a sitemap does not guarantee indexing or ranking. Google crawls and decides independently, and
            a new product page can take days or weeks to appear.
          </p>
        </section>

        <section className="border border-line bg-paper">
          <h2 className="border-b border-line px-5 py-4 text-[1.0625rem]">Permanent redirects from old slugs</h2>
          {seo.slug_redirects.length === 0 ? (
            <p className="px-5 py-8 text-sm text-ink-soft">
              No product URL has changed yet. When a slug changes, the previous URL keeps resolving with a permanent
              redirect so existing links and search results do not break.
            </p>
          ) : (
            <ul className="divide-y divide-line text-sm">
              {seo.slug_redirects.map((redirect) => (
                <li key={`${redirect.old_slug}-${redirect.new_slug}`} className="px-5 py-3">
                  <p className="break-all font-mono text-xs">/products/{redirect.old_slug}</p>
                  <p className="break-all font-mono text-xs text-accent-deep">→ /products/{redirect.new_slug}</p>
                  <p className="mt-1 text-xs text-ink-soft">{formatDate(redirect.created_at, true)}</p>
                </li>
              ))}
            </ul>
          )}
        </section>
      </div>
    </div>
  );
}
