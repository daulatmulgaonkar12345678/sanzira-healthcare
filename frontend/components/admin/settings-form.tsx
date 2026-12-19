"use client";

import { useRouter } from "next/navigation";
import { useState } from "react";
import { KeyRound, Loader2, Save } from "lucide-react";
import type { SiteSettings } from "@/lib/types";

type Mode = "content" | "settings";

const DEFAULTS: SiteSettings = {
  company_name: "SANZIRA HEALTHCARE PRIVATE LIMITED",
  legal_name: "SANZIRA HEALTHCARE PRIVATE LIMITED",
  gstin: "27ABSCS5154K1ZM",
  phone: "",
  alt_phone: "",
  email: "",
  address_line1: "",
  address_line2: "",
  city: "Pune",
  state: "Maharashtra",
  pincode: "411046",
  country: "India",
  tagline: "",
  intro: "",
  business_hours: "",
  map_url: "",
  social_linkedin: "",
  enquiry_notification_email: "",
};

/**
 * Both the Website content screen and the Settings screen write the same single
 * settings document, so a save always sends the complete record and never
 * wipes a field the operator did not touch.
 */
export function SettingsForm({ initial, mode }: { initial: SiteSettings | null; mode: Mode }) {
  const router = useRouter();
  const [form, setForm] = useState<SiteSettings>({ ...DEFAULTS, ...(initial ?? {}) });
  const [saving, setSaving] = useState(false);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");

  const set = <K extends keyof SiteSettings>(key: K, value: SiteSettings[K]) =>
    setForm((current) => ({ ...current, [key]: value }));

  async function save() {
    setSaving(true);
    setError("");
    setMessage("");
    try {
      const res = await fetch("/api/admin/settings", {
        method: "PUT",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(form),
      });
      const body = await res.json().catch(() => ({}));
      if (!res.ok) {
        setError(typeof body.detail === "string" ? body.detail : "The settings could not be saved.");
      } else {
        setMessage("Saved. The public site shows these changes on the next page load.");
        router.refresh();
      }
    } catch {
      setError("Network error. Please try again.");
    }
    setSaving(false);
  }

  return (
    <form
      className="space-y-6"
      onSubmit={(event) => {
        event.preventDefault();
        save();
      }}
    >
      {error ? (
        <p role="alert" className="border border-danger/30 bg-danger/5 p-3 text-sm text-danger">
          {error}
        </p>
      ) : null}
      {message ? (
        <p className="border border-accent/30 bg-accent-tint/40 p-3 text-sm text-accent-deep">{message}</p>
      ) : null}

      {mode === "content" ? (
        <>
          <section className="border border-line bg-paper p-5">
            <h2 className="text-[1.0625rem]">Homepage and About copy</h2>
            <p className="mt-1 text-sm text-ink-soft">
              These two fields appear on the homepage introduction and the About page. Keep claims factual — no
              approvals, certifications or efficacy claims unless they are verified.
            </p>
            <div className="mt-4 space-y-4">
              <div>
                <label className="label" htmlFor="tagline">
                  Tagline
                </label>
                <input
                  id="tagline"
                  className="field"
                  maxLength={200}
                  value={form.tagline}
                  onChange={(event) => set("tagline", event.target.value)}
                  placeholder="e.g. Pharmaceutical products, documented clearly."
                />
              </div>
              <div>
                <label className="label" htmlFor="intro">
                  Company introduction
                </label>
                <textarea
                  id="intro"
                  className="field min-h-[140px]"
                  maxLength={1200}
                  value={form.intro}
                  onChange={(event) => set("intro", event.target.value)}
                />
                <p className="mt-1 text-xs text-ink-soft">{form.intro.length}/1200 characters</p>
              </div>
            </div>
          </section>

          <section className="border border-line bg-paper p-5">
            <h2 className="text-[1.0625rem]">Contact panel</h2>
            <div className="mt-4 grid gap-4 sm:grid-cols-2">
              <div>
                <label className="label" htmlFor="business_hours">
                  Business hours
                </label>
                <input
                  id="business_hours"
                  className="field"
                  maxLength={160}
                  value={form.business_hours}
                  onChange={(event) => set("business_hours", event.target.value)}
                  placeholder="Monday to Saturday, 10:00–18:00 IST"
                />
              </div>
              <div>
                <label className="label" htmlFor="map_url">
                  Map link
                </label>
                <input
                  id="map_url"
                  className="field"
                  maxLength={400}
                  value={form.map_url}
                  onChange={(event) => set("map_url", event.target.value)}
                  placeholder="https://maps.google.com/…"
                />
              </div>
              <div className="sm:col-span-2">
                <label className="label" htmlFor="social_linkedin">
                  LinkedIn URL
                </label>
                <input
                  id="social_linkedin"
                  className="field"
                  maxLength={200}
                  value={form.social_linkedin}
                  onChange={(event) => set("social_linkedin", event.target.value)}
                  placeholder="Leave empty to hide the link"
                />
              </div>
            </div>
          </section>
        </>
      ) : (
        <>
          <section className="border border-line bg-paper p-5">
            <h2 className="text-[1.0625rem]">Registered company details</h2>
            <p className="mt-1 text-sm text-ink-soft">
              Shown in the footer, on the Contact page and in the company information section.
            </p>
            <div className="mt-4 grid gap-4 sm:grid-cols-2">
              <div>
                <label className="label" htmlFor="legal_name">
                  Legal name
                </label>
                <input
                  id="legal_name"
                  className="field"
                  maxLength={160}
                  value={form.legal_name}
                  onChange={(event) => set("legal_name", event.target.value)}
                />
              </div>
              <div>
                <label className="label" htmlFor="gstin">
                  GSTIN
                </label>
                <input
                  id="gstin"
                  className="field uppercase"
                  maxLength={20}
                  value={form.gstin}
                  onChange={(event) => set("gstin", event.target.value.toUpperCase())}
                />
              </div>
              <div className="sm:col-span-2">
                <label className="label" htmlFor="address_line1">
                  Address — building and premises
                </label>
                <input
                  id="address_line1"
                  className="field"
                  maxLength={240}
                  value={form.address_line1}
                  onChange={(event) => set("address_line1", event.target.value)}
                />
              </div>
              <div className="sm:col-span-2">
                <label className="label" htmlFor="address_line2">
                  Address — road and locality
                </label>
                <input
                  id="address_line2"
                  className="field"
                  maxLength={240}
                  value={form.address_line2}
                  onChange={(event) => set("address_line2", event.target.value)}
                />
              </div>
              <div>
                <label className="label" htmlFor="city">
                  City
                </label>
                <input
                  id="city"
                  className="field"
                  maxLength={80}
                  value={form.city}
                  onChange={(event) => set("city", event.target.value)}
                />
              </div>
              <div>
                <label className="label" htmlFor="state">
                  State
                </label>
                <input
                  id="state"
                  className="field"
                  maxLength={80}
                  value={form.state}
                  onChange={(event) => set("state", event.target.value)}
                />
              </div>
              <div>
                <label className="label" htmlFor="pincode">
                  PIN code
                </label>
                <input
                  id="pincode"
                  className="field"
                  maxLength={6}
                  inputMode="numeric"
                  value={form.pincode}
                  onChange={(event) => set("pincode", event.target.value)}
                />
              </div>
              <div>
                <label className="label" htmlFor="country">
                  Country
                </label>
                <input
                  id="country"
                  className="field"
                  maxLength={60}
                  value={form.country}
                  onChange={(event) => set("country", event.target.value)}
                />
              </div>
            </div>
          </section>

          <section className="border border-line bg-paper p-5">
            <h2 className="text-[1.0625rem]">Contact channels</h2>
            <div className="mt-4 grid gap-4 sm:grid-cols-2">
              <div>
                <label className="label" htmlFor="phone">
                  Telephone
                </label>
                <input
                  id="phone"
                  className="field"
                  maxLength={20}
                  value={form.phone}
                  onChange={(event) => set("phone", event.target.value)}
                  placeholder="Add the official number"
                />
              </div>
              <div>
                <label className="label" htmlFor="alt_phone">
                  Alternate telephone
                </label>
                <input
                  id="alt_phone"
                  className="field"
                  maxLength={20}
                  value={form.alt_phone}
                  onChange={(event) => set("alt_phone", event.target.value)}
                />
              </div>
              <div>
                <label className="label" htmlFor="email">
                  Public email
                </label>
                <input
                  id="email"
                  type="email"
                  className="field"
                  maxLength={160}
                  value={form.email}
                  onChange={(event) => set("email", event.target.value)}
                />
              </div>
              <div>
                <label className="label" htmlFor="enquiry_notification_email">
                  Enquiry notification email
                </label>
                <input
                  id="enquiry_notification_email"
                  type="email"
                  className="field"
                  maxLength={160}
                  value={form.enquiry_notification_email}
                  onChange={(event) => set("enquiry_notification_email", event.target.value)}
                  placeholder="Where new enquiry alerts are sent"
                />
                <p className="mt-1 text-xs text-ink-soft">
                  Requires SMTP settings on the server. Enquiries are saved whether or not email works.
                </p>
              </div>
            </div>
          </section>
        </>
      )}

      <div className="flex flex-wrap items-center gap-3">
        <button type="submit" className="btn btn-primary" disabled={saving}>
          {saving ? <Loader2 className="h-4 w-4 animate-spin" aria-hidden /> : <Save className="h-4 w-4" aria-hidden />}
          Save changes
        </button>
        <span className="text-xs text-ink-soft">
          Changes appear on the public website immediately — no redeploy needed.
        </span>
      </div>
    </form>
  );
}

export function PasswordForm() {
  const router = useRouter();
  const [current, setCurrent] = useState("");
  const [next, setNext] = useState("");
  const [confirm, setConfirm] = useState("");
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");

  async function submit() {
    if (next !== confirm) {
      setError("The new passwords do not match.");
      return;
    }
    setSaving(true);
    setError("");
    try {
      const res = await fetch("/api/auth/password", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ current_password: current, new_password: next }),
      });
      const body = await res.json().catch(() => ({}));
      if (!res.ok) {
        setError(typeof body.detail === "string" ? body.detail : "The password could not be changed.");
        setSaving(false);
        return;
      }
      router.replace("/admin/login?changed=1");
      router.refresh();
    } catch {
      setError("Network error. Please try again.");
      setSaving(false);
    }
  }

  return (
    <form
      className="border border-line bg-paper p-5"
      onSubmit={(event) => {
        event.preventDefault();
        submit();
      }}
    >
      <h2 className="text-[1.0625rem]">Administrator password</h2>
      <p className="mt-1 text-sm text-ink-soft">
        Changing the password signs every existing session out. Use at least 10 characters with letters and numbers.
      </p>
      <div className="mt-4 grid gap-4 sm:grid-cols-3">
        <div>
          <label className="label" htmlFor="current_password">
            Current password
          </label>
          <input
            id="current_password"
            type="password"
            autoComplete="current-password"
            className="field"
            value={current}
            onChange={(event) => setCurrent(event.target.value)}
            required
          />
        </div>
        <div>
          <label className="label" htmlFor="new_password">
            New password
          </label>
          <input
            id="new_password"
            type="password"
            autoComplete="new-password"
            className="field"
            minLength={10}
            value={next}
            onChange={(event) => setNext(event.target.value)}
            required
          />
        </div>
        <div>
          <label className="label" htmlFor="confirm_password">
            Confirm new password
          </label>
          <input
            id="confirm_password"
            type="password"
            autoComplete="new-password"
            className="field"
            minLength={10}
            value={confirm}
            onChange={(event) => setConfirm(event.target.value)}
            required
          />
        </div>
      </div>
      {error ? (
        <p role="alert" className="mt-3 text-sm text-danger">
          {error}
        </p>
      ) : null}
      <button type="submit" className="btn btn-outline mt-4" disabled={saving}>
        {saving ? <Loader2 className="h-4 w-4 animate-spin" aria-hidden /> : <KeyRound className="h-4 w-4" aria-hidden />}
        Change password
      </button>
    </form>
  );
}
