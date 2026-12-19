import Link from "next/link";
import { ArrowRight, Plus } from "lucide-react";
import { apiFetch, formatDate } from "@/lib/api";
import { AdminCard, EmptyState, StatusChip } from "@/components/admin/ui";
import type { Stats } from "@/lib/types";

export const dynamic = "force-dynamic";

export default async function AdminDashboard() {
  const stats = await apiFetch<Stats>("/api/admin/stats", { auth: true, cache: "no-store" });

  if (!stats) {
    return (
      <div className="border border-danger/30 bg-danger/5 p-6 text-sm text-danger">
        The dashboard could not load the statistics. Check that the API service is running.
      </div>
    );
  }

  return (
    <div className="space-y-8">
      <header className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <p className="eyebrow">Overview</p>
          <h1 className="mt-1.5 text-[1.75rem]">Dashboard</h1>
          <p className="mt-1 text-sm text-ink-soft">Live counts from the Sanzira database.</p>
        </div>
        <Link href="/admin/products/new" className="btn btn-primary">
          <Plus className="h-4 w-4" aria-hidden /> Add product
        </Link>
      </header>

      <section aria-label="Key numbers" className="grid gap-3 sm:grid-cols-2 xl:grid-cols-3">
        <AdminCard label="Total products" value={stats.total_products} hint={`${stats.featured_products} featured`} />
        <AdminCard label="Published" value={stats.published_products} hint="Visible and indexable" />
        <AdminCard label="Drafts" value={stats.draft_products} hint="Not publicly visible" />
        <AdminCard label="New enquiries" value={stats.new_enquiries} accent={stats.new_enquiries > 0} hint="Status NEW" />
        <AdminCard label="Total enquiries" value={stats.total_enquiries} hint={`${stats.resolved_enquiries} resolved`} />
        <AdminCard label="Categories" value={stats.categories} hint={`${stats.archived_products} archived products`} />
      </section>

      <div className="grid gap-6 xl:grid-cols-2 [&>*]:min-w-0">
        <section className="border border-line bg-paper">
          <div className="flex items-center justify-between border-b border-line px-5 py-4">
            <h2 className="text-[1.0625rem]">Recently added products</h2>
            <Link href="/admin/products" className="text-sm text-accent hover:text-accent-deep">
              View all
            </Link>
          </div>
          {stats.recent_products.length > 0 ? (
            <ul>
              {stats.recent_products.map((product) => (
                <li key={product.id} className="border-b border-line last:border-0">
                  <Link
                    href={`/admin/products/${product.id}`}
                    className="flex items-center justify-between gap-4 px-5 py-3.5 hover:bg-paper-2"
                  >
                    <span className="min-w-0 flex-1">
                      <span className="block truncate text-sm font-medium">{product.name}</span>
                      <span className="block truncate text-xs tabular-nums text-ink-soft">
                        {product.sku} · {formatDate(product.updated_at, true)}
                      </span>
                    </span>
                    <StatusChip status={product.status} />
                  </Link>
                </li>
              ))}
            </ul>
          ) : (
            <div className="p-5">
              <EmptyState
                title="No products yet"
                body="Add the first product to publish it and generate its SEO page automatically."
                action={
                  <Link href="/admin/products/new" className="btn btn-primary">
                    Add product
                  </Link>
                }
              />
            </div>
          )}
        </section>

        <section className="border border-line bg-paper">
          <div className="flex items-center justify-between border-b border-line px-5 py-4">
            <h2 className="text-[1.0625rem]">Latest enquiries</h2>
            <Link href="/admin/enquiries" className="text-sm text-accent hover:text-accent-deep">
              Open inbox
            </Link>
          </div>
          {stats.recent_enquiries.length > 0 ? (
            <ul>
              {stats.recent_enquiries.map((enquiry) => (
                <li key={enquiry.id} className="border-b border-line last:border-0">
                  <Link
                    href={`/admin/enquiries?open=${enquiry.id}`}
                    className="flex items-center justify-between gap-4 px-5 py-3.5 hover:bg-paper-2"
                  >
                    <span className="min-w-0 flex-1">
                      <span className="block truncate text-sm font-medium">{enquiry.customer_name}</span>
                      <span className="block truncate text-xs tabular-nums text-ink-soft">
                        {enquiry.reference_number} · {formatDate(enquiry.created_at, true)}
                      </span>
                    </span>
                    <StatusChip status={enquiry.status} />
                  </Link>
                </li>
              ))}
            </ul>
          ) : (
            <p className="px-5 py-8 text-sm text-ink-soft">
              No enquiries yet. Submissions from the public contact and product forms appear here immediately as
              NEW.
            </p>
          )}
        </section>
      </div>

      <section className="border border-line bg-paper">
        <div className="flex items-center justify-between border-b border-line px-5 py-4">
          <h2 className="text-[1.0625rem]">SEO attention list</h2>
          <Link href="/admin/seo" className="inline-flex items-center gap-1.5 text-sm text-accent hover:text-accent-deep">
            SEO overview <ArrowRight className="h-3.5 w-3.5" aria-hidden />
          </Link>
        </div>
        {stats.seo_issues.length > 0 ? (
          <ul className="divide-y divide-line">
            {stats.seo_issues.map((issue) => (
              <li key={`${issue.id}-${issue.issue}`} className="flex items-center justify-between gap-4 px-5 py-3">
                <Link href={`/admin/products/${issue.id}`} className="text-sm hover:text-accent">
                  {issue.name}
                </Link>
                <span className={issue.level === "error" ? "text-sm text-danger" : "text-sm text-warn"}>
                  {issue.issue}
                </span>
              </li>
            ))}
          </ul>
        ) : (
          <p className="px-5 py-8 text-sm text-ink-soft">
            No SEO issues found in published products. Every published product has an auto-generated title,
            description and canonical URL.
          </p>
        )}
      </section>
    </div>
  );
}
