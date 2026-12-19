import Link from "next/link";
import { Plus, Search } from "lucide-react";
import { apiFetch, formatDate } from "@/lib/api";
import { EmptyState, StatusChip } from "@/components/admin/ui";
import { ProductActions } from "@/components/admin/product-actions";
import type { Category, Paged, Product } from "@/lib/types";

export const dynamic = "force-dynamic";

export const metadata = {
  title: "Products · Administration",
  robots: { index: false, follow: false },
};

const STATUS_TABS = [
  { value: "ALL", label: "All" },
  { value: "PUBLISHED", label: "Published" },
  { value: "DRAFT", label: "Drafts" },
  { value: "ARCHIVED", label: "Archived" },
] as const;

type SearchParams = Promise<Record<string, string | string[] | undefined>>;

function one(value: string | string[] | undefined): string {
  return Array.isArray(value) ? (value[0] ?? "") : (value ?? "");
}

export default async function AdminProductsPage({ searchParams }: { searchParams: SearchParams }) {
  const params = await searchParams;
  const q = one(params.q).trim();
  const status = one(params.status) || "ALL";
  const category = one(params.category);
  const page = Math.max(1, Number(one(params.page)) || 1);

  const query = new URLSearchParams({ page: String(page), page_size: "20" });
  if (q) query.set("q", q);
  if (status && status !== "ALL") query.set("status", status);
  if (category) query.set("category", category);

  const [list, categories] = await Promise.all([
    apiFetch<Paged<Product>>(`/api/admin/products?${query.toString()}`, { auth: true, cache: "no-store" }),
    apiFetch<Category[]>("/api/admin/categories", { auth: true, cache: "no-store" }),
  ]);

  function hrefWith(patch: Record<string, string | number | undefined>) {
    const next = new URLSearchParams();
    if (q) next.set("q", q);
    if (status !== "ALL") next.set("status", status);
    if (category) next.set("category", category);
    for (const [key, value] of Object.entries(patch)) {
      if (value === undefined || value === "") next.delete(key);
      else next.set(key, String(value));
    }
    const search = next.toString();
    return `/admin/products${search ? `?${search}` : ""}`;
  }

  return (
    <div className="space-y-6">
      <header className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <p className="eyebrow">Catalogue</p>
          <h1 className="mt-1.5 text-[1.75rem]">Products</h1>
          <p className="mt-1 text-sm text-ink-soft">
            {list ? `${list.total} product${list.total === 1 ? "" : "s"} in this view.` : "The catalogue could not be loaded."}
          </p>
        </div>
        <Link href="/admin/products/new" className="btn btn-primary">
          <Plus className="h-4 w-4" aria-hidden /> Add product
        </Link>
      </header>

      <nav aria-label="Filter by status" className="flex flex-wrap gap-1 border-b border-line">
        {STATUS_TABS.map((tab) => {
          const active = status === tab.value;
          return (
            <Link
              key={tab.value}
              href={hrefWith({ status: tab.value === "ALL" ? undefined : tab.value, page: undefined })}
              aria-current={active ? "page" : undefined}
              className={`-mb-px border-b-2 px-3 py-2 text-sm transition-colors ${
                active
                  ? "border-accent font-medium text-ink"
                  : "border-transparent text-ink-soft hover:text-ink"
              }`}
            >
              {tab.label}
            </Link>
          );
        })}
      </nav>

      <form method="get" className="flex flex-wrap items-end gap-3 border border-line bg-paper p-4">
        {status !== "ALL" ? <input type="hidden" name="status" value={status} /> : null}
        <div className="min-w-[220px] flex-1">
          <label className="label" htmlFor="q">
            Search
          </label>
          <div className="relative">
            <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-ink-soft" aria-hidden />
            <input
              id="q"
              name="q"
              defaultValue={q}
              className="field pl-9"
              placeholder="Name, SKU, brand or manufacturer"
            />
          </div>
        </div>
        <div className="min-w-[180px]">
          <label className="label" htmlFor="category">
            Category
          </label>
          <select id="category" name="category" defaultValue={category} className="field">
            <option value="">All categories</option>
            {(categories ?? []).map((item) => (
              <option key={item.id} value={item.id}>
                {item.name}
              </option>
            ))}
          </select>
        </div>
        <button type="submit" className="btn btn-outline">
          Apply
        </button>
        {q || category ? (
          <Link href={hrefWith({ q: undefined, category: undefined, page: undefined })} className="btn btn-ghost">
            Clear
          </Link>
        ) : null}
      </form>

      {!list ? (
        <div className="border border-danger/30 bg-danger/5 p-6 text-sm text-danger">
          The product list could not be loaded. Check that the API service is running.
        </div>
      ) : list.items.length === 0 ? (
        <EmptyState
          title={q || category || status !== "ALL" ? "No products match this view" : "No products yet"}
          body={
            q || category || status !== "ALL"
              ? "Try a different search term, category or status."
              : "Add your first product — its SEO page, slug and sitemap entry are created automatically."
          }
          action={
            <Link href="/admin/products/new" className="btn btn-primary">
              Add product
            </Link>
          }
        />
      ) : (
        <div className="overflow-x-auto border border-line bg-paper">
          <table className="w-full min-w-[820px] text-left text-sm">
            <thead>
              <tr className="border-b border-line text-[0.75rem] uppercase tracking-[0.08em] text-ink-soft">
                <th scope="col" className="px-4 py-3 font-medium">Product</th>
                <th scope="col" className="px-4 py-3 font-medium">Category</th>
                <th scope="col" className="px-4 py-3 font-medium">Status</th>
                <th scope="col" className="px-4 py-3 font-medium">Updated</th>
                <th scope="col" className="px-4 py-3 text-right font-medium">Actions</th>
              </tr>
            </thead>
            <tbody>
              {list.items.map((product) => (
                <tr key={product.id} className="border-b border-line last:border-0 align-top">
                  <td className="px-4 py-3">
                    <Link href={`/admin/products/${product.id}`} className="font-medium hover:text-accent">
                      {product.name}
                    </Link>
                    <span className="mt-0.5 block text-xs tabular-nums text-ink-soft">
                      {product.sku}
                      {product.is_featured ? " · featured" : ""}
                    </span>
                  </td>
                  <td className="px-4 py-3 text-ink-soft">{product.category_name || "—"}</td>
                  <td className="px-4 py-3">
                    <StatusChip status={product.publication_status} />
                  </td>
                  <td className="px-4 py-3 text-xs tabular-nums text-ink-soft">
                    {formatDate(product.updated_at, true)}
                  </td>
                  <td className="px-4 py-3">
                    <div className="flex justify-end">
                      <ProductActions id={product.id} status={product.publication_status} />
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {list && list.pages > 1 ? (
        <nav aria-label="Pagination" className="flex items-center justify-between border-t border-line pt-4 text-sm">
          <p className="text-ink-soft">
            Page {list.page} of {list.pages}
          </p>
          <div className="flex gap-2">
            {list.page > 1 ? (
              <Link href={hrefWith({ page: list.page - 1 })} className="btn btn-outline">
                Previous
              </Link>
            ) : null}
            {list.page < list.pages ? (
              <Link href={hrefWith({ page: list.page + 1 })} className="btn btn-outline">
                Next
              </Link>
            ) : null}
          </div>
        </nav>
      ) : null}
    </div>
  );
}
