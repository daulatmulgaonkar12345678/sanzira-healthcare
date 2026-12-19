import Link from "next/link";
import { notFound } from "next/navigation";
import { ExternalLink, ShieldAlert } from "lucide-react";
import { apiFetch, absoluteUrl, formatDate } from "@/lib/api";
import { ProductForm } from "@/components/admin/product-form";
import { ProductActions } from "@/components/admin/product-actions";
import { StatusChip } from "@/components/admin/ui";
import type { Category, Product } from "@/lib/types";

export const dynamic = "force-dynamic";

export const metadata = {
  title: "Edit product · Administration",
  robots: { index: false, follow: false },
};

type Params = Promise<{ id: string }>;
type SearchParams = Promise<Record<string, string | string[] | undefined>>;

export default async function EditProductPage({
  params,
  searchParams,
}: {
  params: Params;
  searchParams: SearchParams;
}) {
  const { id } = await params;
  const search = await searchParams;
  const [product, categories] = await Promise.all([
    apiFetch<Product>(`/api/admin/products/${id}`, { auth: true, cache: "no-store" }),
    apiFetch<Category[]>("/api/admin/categories", { auth: true, cache: "no-store" }),
  ]);

  if (!product) notFound();

  const saved = search.saved === "1";
  const canonical = product.seo?.canonical_url || absoluteUrl(`/products/${product.slug}`);

  return (
    <div className="space-y-6">
      {saved ? (
        <p className="border border-accent/30 bg-accent-tint/40 p-3 text-sm text-accent-deep">
          Product saved. SEO metadata, canonical URL and sitemap entry were regenerated from the saved data.
        </p>
      ) : null}

      {product.compliance_status !== "APPROVED" &&
      product.publication_status === "PUBLISHED" &&
      (product.prescription_required || ["H", "H1", "X"].includes(product.schedule_class)) ? (
        <p className="flex items-start gap-2 border border-danger/30 bg-danger/5 p-3 text-sm text-danger">
          <ShieldAlert className="mt-0.5 h-4 w-4 shrink-0" aria-hidden />
          This is a regulated product that is published without a recorded compliance approval. Record the review
          before leaving it public.
        </p>
      ) : null}

      <div className="grid gap-4 border border-line bg-paper p-4 md:grid-cols-[1.2fr_1fr]">
        <div>
          <p className="eyebrow">Record</p>
          <div className="mt-2 flex flex-wrap items-center gap-x-4 gap-y-2 text-sm">
            <StatusChip status={product.publication_status} />
            <span className="text-ink-soft">
              SKU <span className="tabular-nums text-ink">{product.sku}</span>
            </span>
            <span className="text-ink-soft">
              Created <span className="text-ink">{formatDate(product.created_at)}</span>
            </span>
            <span className="text-ink-soft">
              Updated <span className="text-ink">{formatDate(product.updated_at, true)}</span>
            </span>
          </div>
          <div className="mt-3 flex flex-wrap items-center gap-3 text-sm">
            <Link
              href={`/products/${product.slug}`}
              target="_blank"
              rel="noreferrer"
              className="inline-flex items-center gap-1.5 text-accent hover:text-accent-deep"
            >
              View public page <ExternalLink className="h-3.5 w-3.5" aria-hidden />
            </Link>
            <span className="text-xs text-ink-soft">
              /products/<span className="tabular-nums">{product.slug}</span>
            </span>
          </div>
        </div>
        <div className="md:border-l md:border-line md:pl-4">
          <p className="eyebrow">Lifecycle</p>
          <div className="mt-2">
            <ProductActions id={product.id} status={product.publication_status} />
          </div>
        </div>
      </div>

      <ProductForm product={product} categories={categories ?? []} />

      <section aria-labelledby="seo-readout" className="border border-line bg-paper p-5">
        <div className="flex flex-wrap items-baseline justify-between gap-2">
          <h2 id="seo-readout" className="text-[1.0625rem]">
            Generated SEO
          </h2>
          <p className="text-xs text-ink-soft">
            {product.seo?.auto_generated === false
              ? "Partially overridden by the administrator."
              : "Fully generated from product data — no manual editing required."}
          </p>
        </div>

        <dl className="mt-4 grid gap-3 text-sm sm:grid-cols-2">
          <div className="sm:col-span-2">
            <dt className="text-xs uppercase tracking-[0.08em] text-ink-soft">Title tag</dt>
            <dd className="mt-0.5 break-words">{product.seo?.title || "—"}</dd>
          </div>
          <div className="sm:col-span-2">
            <dt className="text-xs uppercase tracking-[0.08em] text-ink-soft">Meta description</dt>
            <dd className="mt-0.5">{product.seo?.description || "—"}</dd>
          </div>
          <div className="sm:col-span-2">
            <dt className="text-xs uppercase tracking-[0.08em] text-ink-soft">Canonical URL</dt>
            <dd className="mt-0.5 break-all font-mono text-xs">{canonical}</dd>
          </div>
          <div>
            <dt className="text-xs uppercase tracking-[0.08em] text-ink-soft">Robots</dt>
            <dd className="mt-0.5 font-mono text-xs">{product.seo?.robots || "noindex,nofollow"}</dd>
          </div>
          <div>
            <dt className="text-xs uppercase tracking-[0.08em] text-ink-soft">In sitemap</dt>
            <dd className="mt-0.5">{product.publication_status === "PUBLISHED" ? "Yes" : "No — not published"}</dd>
          </div>
          <div className="sm:col-span-2">
            <dt className="text-xs uppercase tracking-[0.08em] text-ink-soft">Open Graph image</dt>
            <dd className="mt-0.5 break-all text-xs">
              {product.seo?.og_image || "No image uploaded — the site default is used."}
            </dd>
          </div>
        </dl>
      </section>
    </div>
  );
}
