import { Suspense } from "react";
import Link from "next/link";
import type { Metadata } from "next";
import { ArrowLeft, ArrowRight, Search } from "lucide-react";
import { ProductCard } from "@/components/product-card";
import { apiFetch, SITE_URL } from "@/lib/api";
import type { Category, Paged, Product } from "@/lib/types";

export const dynamic = "force-dynamic";

export const metadata: Metadata = {
  title: "Product Catalogue",
  description:
    "Browse the Sanzira Healthcare product catalogue. Search by product name, product code, brand or manufacturer, and request verified product information.",
  alternates: { canonical: `${SITE_URL}/products` },
  robots: { index: true, follow: true },
};

type SearchParams = { q?: string; category?: string; page?: string };

function pageHref(params: SearchParams, page: number): string {
  const query = new URLSearchParams();
  if (params.q) query.set("q", params.q);
  if (params.category) query.set("category", params.category);
  if (page > 1) query.set("page", String(page));
  const qs = query.toString();
  return qs ? `/products?${qs}` : "/products";
}

async function Catalogue({ params }: { params: SearchParams }) {
  const page = Math.max(1, Number(params.page) || 1);
  const query = new URLSearchParams({ page: String(page), page_size: "12" });
  if (params.q) query.set("q", params.q);
  if (params.category) query.set("category", params.category);

  const [data, categories] = await Promise.all([
    apiFetch<Paged<Product>>(`/api/products?${query.toString()}`, { revalidate: 15 }),
    apiFetch<Category[]>("/api/categories", { revalidate: 60 }),
  ]);

  const items = data?.items ?? [];
  const activeCategory = categories?.find((c) => c.id === params.category);

  return (
    <>
      <form action="/products" method="get" role="search" className="mt-8 grid gap-3 border border-line p-4 sm:grid-cols-[1fr_auto_auto] sm:items-end sm:gap-4 sm:p-5">
        <div>
          <label className="label" htmlFor="q">
            Search the catalogue
          </label>
          <div className="relative">
            <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-ink-soft" aria-hidden />
            <input
              id="q"
              name="q"
              type="search"
              defaultValue={params.q ?? ""}
              className="field pl-9"
              placeholder="Product name, brand, manufacturer or product code"
            />
          </div>
        </div>
        <div>
          <label className="label" htmlFor="category">
            Category
          </label>
          <select id="category" name="category" defaultValue={params.category ?? ""} className="field min-w-[190px]">
            <option value="">All categories</option>
            {(categories ?? []).map((category) => (
              <option key={category.id} value={category.id}>
                {category.name} ({category.product_count})
              </option>
            ))}
          </select>
        </div>
        <button type="submit" className="btn btn-primary">
          Search
        </button>
      </form>

      <div className="mt-6 flex flex-wrap items-baseline justify-between gap-3">
        <p className="text-sm text-ink-soft" role="status" aria-live="polite">
          <span className="tabular-nums font-medium text-ink">{data?.total ?? 0}</span>{" "}
          {(data?.total ?? 0) === 1 ? "product" : "products"}
          {params.q ? (
            <>
              {" "}
              matching <span className="font-medium text-ink">“{params.q}”</span>
            </>
          ) : null}
          {activeCategory ? (
            <>
              {" "}
              in <span className="font-medium text-ink">{activeCategory.name}</span>
            </>
          ) : null}
        </p>
        {(params.q || params.category) && (
          <Link href="/products" className="text-sm text-accent hover:text-accent-deep">
            Clear filters
          </Link>
        )}
      </div>

      {items.length > 0 ? (
        <div className="mt-6 grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
          {items.map((product) => (
            <ProductCard key={product.id} product={product} />
          ))}
        </div>
      ) : (
        <div className="mt-6 border border-dashed border-line p-10 text-center">
          <p className="font-display text-xl">No products match this search.</p>
          <p className="mx-auto mt-2 max-w-md text-sm text-ink-soft">
            Try a shorter product name, the product code printed on the pack, or clear the category filter.
            You can also send us an enquiry and we will tell you what is available.
          </p>
          <div className="mt-5 flex flex-wrap justify-center gap-3">
            <Link href="/products" className="btn btn-outline">
              View all products
            </Link>
            <Link href="/contact" className="btn btn-primary">
              Send an enquiry
            </Link>
          </div>
        </div>
      )}

      {data && data.pages > 1 && (
        <nav aria-label="Pagination" className="mt-10 flex items-center justify-between border-t border-line pt-6">
          {page > 1 ? (
            <Link href={pageHref(params, page - 1)} className="btn btn-outline" rel="prev">
              <ArrowLeft className="h-4 w-4" aria-hidden /> Previous
            </Link>
          ) : (
            <span />
          )}
          <p className="text-sm tabular-nums text-ink-soft">
            Page {page} of {data.pages}
          </p>
          {page < data.pages ? (
            <Link href={pageHref(params, page + 1)} className="btn btn-outline" rel="next">
              Next <ArrowRight className="h-4 w-4" aria-hidden />
            </Link>
          ) : (
            <span />
          )}
        </nav>
      )}
    </>
  );
}

export default async function ProductsPage({ searchParams }: { searchParams: Promise<SearchParams> }) {
  const params = await searchParams;

  return (
    <div className="container-x py-10 md:py-14">
      <nav aria-label="Breadcrumb" className="text-xs text-ink-soft">
        <ol className="flex items-center gap-2">
          <li>
            <Link href="/" className="hover:text-ink">
              Home
            </Link>
          </li>
          <li aria-hidden>/</li>
          <li className="text-ink">Products</li>
        </ol>
      </nav>

      <header className="mt-5 max-w-3xl">
        <h1>Product catalogue</h1>
        <p className="lede mt-3">
          Published products only. Every product below has its own page with composition, strength,
          formulation and packing. Nothing here is for online purchase — submit an enquiry and our team
          responds directly.
        </p>
      </header>

      <Suspense fallback={<p className="mt-10 text-sm text-ink-soft">Loading catalogue…</p>}>
        <Catalogue params={params} />
      </Suspense>
    </div>
  );
}
