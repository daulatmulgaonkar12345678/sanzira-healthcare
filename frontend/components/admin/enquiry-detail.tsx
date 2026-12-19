"use client";

import { useRouter } from "next/navigation";
import { useState } from "react";
import { Check, Loader2, Mail, Phone, Trash2 } from "lucide-react";
import type { Enquiry } from "@/lib/types";
import { formatDate } from "@/lib/format";
import { cn } from "@/lib/utils";
import { StatusChip } from "@/components/admin/ui";

const STATUSES = ["NEW", "CONTACTED", "RESOLVED", "ARCHIVED"] as const;

export function EnquiryDetail({ enquiry }: { enquiry: Enquiry }) {
  const router = useRouter();
  const [status, setStatus] = useState<Enquiry["status"]>(enquiry.status);
  const [notes, setNotes] = useState(enquiry.admin_notes ?? "");
  const [saving, setSaving] = useState(false);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");

  async function save(nextStatus?: Enquiry["status"]) {
    const target = nextStatus ?? status;
    setSaving(true);
    setError("");
    setMessage("");
    try {
      const res = await fetch(`/api/admin/enquiries/${enquiry.id}`, {
        method: "PATCH",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ status: target, admin_notes: notes }),
      });
      if (!res.ok) {
        const body = await res.json().catch(() => ({}));
        setError(body.detail || "The enquiry could not be updated.");
      } else {
        setStatus(target);
        setMessage("Saved.");
        router.refresh();
      }
    } catch {
      setError("Network error. Please try again.");
    }
    setSaving(false);
  }

  async function remove() {
    if (!window.confirm("Delete this enquiry permanently? This cannot be undone.")) return;
    setSaving(true);
    setError("");
    try {
      const res = await fetch(`/api/admin/enquiries/${enquiry.id}`, { method: "DELETE" });
      if (!res.ok) {
        const body = await res.json().catch(() => ({}));
        setError(body.detail || "The enquiry could not be deleted.");
        setSaving(false);
        return;
      }
      router.replace("/admin/enquiries");
      router.refresh();
    } catch {
      setError("Network error. Please try again.");
    }
    setSaving(false);
  }

  return (
    <section aria-labelledby="enquiry-title" className="border border-line bg-paper">
      <header className="flex flex-wrap items-start justify-between gap-3 border-b border-line px-5 py-4">
        <div className="min-w-0">
          <p className="eyebrow">{enquiry.reference_number}</p>
          <h2 id="enquiry-title" className="mt-1 text-[1.125rem]">
            {enquiry.customer_name}
          </h2>
          <p className="mt-0.5 text-xs text-ink-soft">{formatDate(enquiry.created_at, true)}</p>
        </div>
        <StatusChip status={status} />
      </header>

      <div className="space-y-5 px-5 py-4 text-sm">
        <dl className="grid gap-2">
          <div className="flex flex-wrap items-baseline gap-x-2">
            <dt className="w-20 text-xs uppercase tracking-[0.08em] text-ink-soft">Phone</dt>
            <dd>
              <a href={`tel:${enquiry.phone}`} className="inline-flex items-center gap-1.5 text-accent hover:text-accent-deep">
                <Phone className="h-3.5 w-3.5" aria-hidden /> {enquiry.phone}
              </a>
            </dd>
          </div>
          <div className="flex flex-wrap items-baseline gap-x-2">
            <dt className="w-20 text-xs uppercase tracking-[0.08em] text-ink-soft">Email</dt>
            <dd className="min-w-0 break-all">
              <a href={`mailto:${enquiry.email}`} className="inline-flex items-center gap-1.5 text-accent hover:text-accent-deep">
                <Mail className="h-3.5 w-3.5" aria-hidden /> {enquiry.email}
              </a>
            </dd>
          </div>
          {enquiry.company_name ? (
            <div className="flex flex-wrap items-baseline gap-x-2">
              <dt className="w-20 text-xs uppercase tracking-[0.08em] text-ink-soft">Company</dt>
              <dd>{enquiry.company_name}</dd>
            </div>
          ) : null}
          {enquiry.subject ? (
            <div className="flex flex-wrap items-baseline gap-x-2">
              <dt className="w-20 text-xs uppercase tracking-[0.08em] text-ink-soft">Subject</dt>
              <dd>{enquiry.subject}</dd>
            </div>
          ) : null}
          <div className="flex flex-wrap items-baseline gap-x-2">
            <dt className="w-20 text-xs uppercase tracking-[0.08em] text-ink-soft">Source</dt>
            <dd>{enquiry.source === "product" ? "Product enquiry" : "Contact form"}</dd>
          </div>
          {enquiry.product_name ? (
            <div className="flex flex-wrap items-baseline gap-x-2">
              <dt className="w-20 text-xs uppercase tracking-[0.08em] text-ink-soft">Product</dt>
              <dd className="min-w-0">
                <span className="block">{enquiry.product_name}</span>
                {enquiry.product_url ? (
                  <a
                    href={enquiry.product_url}
                    target="_blank"
                    rel="noreferrer"
                    className="mt-0.5 block break-all text-xs text-accent hover:text-accent-deep"
                  >
                    {enquiry.product_url}
                  </a>
                ) : null}
              </dd>
            </div>
          ) : null}
        </dl>

        <div>
          <p className="text-xs uppercase tracking-[0.08em] text-ink-soft">Message</p>
          <p className="mt-1 whitespace-pre-wrap border-l-2 border-accent/30 pl-3 leading-relaxed">
            {enquiry.message}
          </p>
        </div>

        <div>
          <p className="label">Status</p>
          <div className="flex flex-wrap gap-1.5">
            {STATUSES.map((option) => (
              <button
                key={option}
                type="button"
                onClick={() => save(option)}
                disabled={saving}
                className={cn(
                  "chip px-2.5 py-1",
                  status === option
                    ? "border-accent bg-accent text-white"
                    : "border-line text-ink-soft hover:border-ink hover:text-ink",
                )}
                aria-pressed={status === option}
              >
                {option.toLowerCase()}
              </button>
            ))}
          </div>
          <p className="mt-1 text-xs text-ink-soft">
            Choose <strong>archived</strong> to file a spam or duplicate enquiry out of the inbox.
          </p>
        </div>

        <div>
          <label className="label" htmlFor={`notes-${enquiry.id}`}>
            Private notes
          </label>
          <textarea
            id={`notes-${enquiry.id}`}
            className="field min-h-[96px]"
            value={notes}
            onChange={(event) => setNotes(event.target.value)}
            placeholder="Internal notes — never shown to the customer."
          />
          <div className="mt-2 flex items-center gap-3">
            <button type="button" onClick={() => save()} disabled={saving} className="btn btn-primary">
              {saving ? <Loader2 className="h-4 w-4 animate-spin" aria-hidden /> : <Check className="h-4 w-4" aria-hidden />}
              Save notes
            </button>
            <button
              type="button"
              onClick={remove}
              disabled={saving}
              className="btn btn-ghost text-ink-soft hover:text-danger"
            >
              <Trash2 className="h-4 w-4" aria-hidden /> Delete
            </button>
            {message ? <span className="text-xs text-accent-deep">{message}</span> : null}
            {error ? (
              <span role="alert" className="text-xs text-danger">
                {error}
              </span>
            ) : null}
          </div>
        </div>
      </div>
    </section>
  );
}
