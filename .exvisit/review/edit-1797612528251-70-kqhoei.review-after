import Link from "next/link";
import { Download, Search } from "lucide-react";
import { apiFetch, formatDate } from "@/lib/api";
import { EmptyState, StatusChip } from "@/components/admin/ui";
import { EnquiryDetail } from "@/components/admin/enquiry-detail";
import type { Enquiry, Paged, Stats } from "@/lib/types";

export const dynamic = "force-dynamic";

export const metadata = {
  title: "Enquiries · Administration",
  robots: { index: false, follow: false },
};

const STATUS_TABS = [
  { value: "ALL", label: "All" },
  { value: "NEW", label: "New" },
  { value: "CONTACTED", label: "Contacted" },
  { value: "RESOLVED", label: "Resolved" },
  { value: "ARCHIVED", label: "Archived" },
] as const;

type SearchParams = Promise<Record<string, string | string[] | undefined>>;

function one(value: string | string[] | undefined): string {
  return Array.isArray(value) ? (value[0] ?? "") : (value ?? "");
}

export default async function AdminEnquiriesPage({ searchParams }: { searchParams: SearchParams }) {
  const params = await searchParams;
  const q = one(params.q).trim();
  const status = one(params.status) || "ALL";
  const dateFrom = one(params.date_from);
  const dateTo = one(params.date_to);
  const page = Math.max(1, Number(one(params.page)) || 1);
  const openId = one(params.open);

  const query = new URLSearchParams({ page: String(page), page_size: "20" });
  if (q) query.set("q", q);
  if (status !== "ALL") query.set("status", status);
  if (dateFrom) query.set("date_from", dateFrom);
  if (dateTo) query.set("date_to", dateTo);

  const [list, stats, selected] = await Promise.all([
    apiFetch<Paged<Enquiry>>(`/api/admin/enquiries?${query.toString()}`, { auth: true, cache: "no-store" }),
    apiFetch<Stats>("/api/admin/stats", { auth: true, cache: "no-store" }),
    openId ? apiFetch<Enquiry>(`/api/admin/enquiries/${openId}`, { auth: true, cache: "no-store" }) : null,
  ]);

  function hrefWith(patch: Record<string, string | number | undefined>) {
    const next = new URLSearchParams();
    if (q) next.set("q", q);
    if (status !== "ALL") next.set("status", status);
    if (dateFrom) next.set("date_from", dateFrom);
    if (dateTo) next.set("date_to", dateTo);
    for (const [key, value] of Object.entries(patch)) {
      if (value === undefined || value === "") next.delete(key);
      else next.set(key, String(value));
    }
    const search = next.toString();
    return `/admin/enquiries${search ? `?${search}` : ""}`;
  }

  const exportHref = `/api/admin/enquiries/export.csv?${new URLSearchParams({
    ...(q ? { q } : {}),
    ...(status !== "ALL" ? { status } : {}),
  }).toString()}`;

  return (
    <div className="space-y-6">
      <header className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <p className="eyebrow">Inbox</p>
          <h1 className="mt-1.5 text-[1.75rem]">Enquiries</h1>
          <p className="mt-1 text-sm text-ink-soft">
            {stats
              ? `${stats.new_enquiries} new · ${stats.contacted_enquiries} contacted · ${stats.resolved_enquiries} resolved · ${stats.total_enquiries} total`
              : "Every submitted form is stored here before any email is sent."}
          </p>
        </div>
        <a href={exportHref} className="btn btn-outline" download>
          <Download className="h-4 w-4" aria-hidden /> Export CSV
        </a>
      </header>

      <nav aria-label="Filter by status" className="flex flex-wrap gap-1 border-b border-line">
        {STATUS_TABS.map((tab) => {
          const active = status === tab.value;
          return (
            <Link
              key={tab.value}
              href={hrefWith({ status: tab.value === "ALL" ? undefined : tab.value, page: undefined, open: undefined })}
              aria-current={active ? "page" : undefined}
              className={`-mb-px border-b-2 px-3 py-2 text-sm transition-colors ${
                active ? "border-accent font-medium text-ink" : "border-transparent text-ink-soft hover:text-ink"
              }`}
            >
              {tab.label}
            </Link>
          );
        })}
      </nav>

      <form method="get" className="grid gap-3 border border-line bg-paper p-4 sm:grid-cols-2 lg:grid-cols-[1.6fr_1fr_1fr_auto_auto]">
        {status !== "ALL" ? <input type="hidden" name="status" value={status} /> : null}
        <div>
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
              placeholder="Name, phone, email or reference"
            />
          </div>
        </div>
        <div>
          <label className="label" htmlFor="date_from">
            From
          </label>
          <input id="date_from" name="date_from" type="date" defaultValue={dateFrom} className="field" />
        </div>
        <div>
          <label className="label" htmlFor="date_to">
            To
          </label>
          <input id="date_to" name="date_to" type="date" defaultValue={dateTo} className="field" />
        </div>
        <div className="flex items-end">
          <button type="submit" className="btn btn-outline">
            Apply
          </button>
        </div>
        <div className="flex items-end">
          {q || dateFrom || dateTo ? (
            <Link href={hrefWith({ q: undefined, date_from: undefined, date_to: undefined, page: undefined })} className="btn btn-ghost">
              Clear
            </Link>
          ) : null}
        </div>
      </form>

      <div className={selected ? "grid gap-6 xl:grid-cols-[1.25fr_1fr]" : ""}>
        <div className="min-w-0 space-y-4">
          {!list ? (
            <div className="border border-danger/30 bg-danger/5 p-6 text-sm text-danger">
              The enquiry inbox could not be loaded. Check that the API service is running.
            </div>
          ) : list.items.length === 0 ? (
            <EmptyState
              title={q || dateFrom || dateTo || status !== "ALL" ? "No enquiries match this view" : "No enquiries yet"}
              body={
                q || dateFrom || dateTo || status !== "ALL"
                  ? "Try a different search term, date range or status."
                  : "Submissions from the public contact and product forms appear here immediately with status NEW."
              }
            />
          ) : (
            <div className="overflow-x-auto border border-line bg-paper">
              <table className="w-full min-w-[680px] text-left text-sm">
                <thead>
                  <tr className="border-b border-line text-[0.75rem] uppercase tracking-[0.08em] text-ink-soft">
                    <th scope="col" className="px-4 py-3 font-medium">Customer</th>
                    <th scope="col" className="px-4 py-3 font-medium">Contact</th>
                    <th scope="col" className="px-4 py-3 font-medium">About</th>
                    <th scope="col" className="px-4 py-3 font-medium">Status</th>
                    <th scope="col" className="px-4 py-3 font-medium">Received</th>
                  </tr>
                </thead>
                <tbody>
                  {list.items.map((enquiry) => {
                    const active = enquiry.id === openId;
                    return (
                      <tr
                        key={enquiry.id}
                        className={`border-b border-line last:border-0 ${active ? "bg-accent-tint/30" : ""}`}
                      >
                        <td className="px-4 py-3">
                          <Link
                            href={hrefWith({ open: enquiry.id, page: undefined })}
                            className="font-medium hover:text-accent"
                          >
                            {enquiry.customer_name}
                          </Link>
                          <span className="mt-0.5 block text-xs tabular-nums text-ink-soft">
                            {enquiry.reference_number}
                          </span>
                        </td>
                        <td className="px-4 py-3 text-xs">
                          <a href={`tel:${enquiry.phone}`} className="block tabular-nums hover:text-accent">
                            {enquiry.phone}
                          </a>
                          <a href={`mailto:${enquiry.email}`} className="block break-all text-ink-soft hover:text-accent">
                            {enquiry.email}
                          </a>
                        </td>
                        <td className="max-w-[220px] px-4 py-3 text-xs text-ink-soft">
                          {enquiry.product_name ? (
                            <span className="block truncate" title={enquiry.product_name}>
                              Product: {enquiry.product_name}
                            </span>
                          ) : null}
                          <span className="block truncate" title={enquiry.subject || enquiry.message}>
                            {enquiry.subject || enquiry.message}
                          </span>
                        </td>
                        <td className="px-4 py-3">
                          <StatusChip status={enquiry.status} />
                        </td>
                        <td className="px-4 py-3 text-xs tabular-nums text-ink-soft">
                          {formatDate(enquiry.created_at, true)}
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          )}

          {list && list.pages > 1 ? (
            <nav aria-label="Pagination" className="flex items-center justify-between text-sm">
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

        {selected ? (
          <div className="min-w-0 xl:sticky xl:top-6 xl:self-start">
            <EnquiryDetail key={selected.id} enquiry={selected} />
            <Link href={hrefWith({ open: undefined })} className="mt-3 inline-block text-sm text-ink-soft hover:text-ink">
              Close details
            </Link>
          </div>
        ) : (
          <p className="hidden text-sm text-ink-soft xl:block">
            Select a customer name to read the full enquiry, change its status and add private notes.
          </p>
        )}
      </div>
    </div>
  );
}
