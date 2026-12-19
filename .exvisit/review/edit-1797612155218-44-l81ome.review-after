"use client";

import Link from "next/link";
import { useState } from "react";
import { CheckCircle2, Loader2, AlertCircle } from "lucide-react";

type Props = {
  productId?: string;
  productName?: string;
  compact?: boolean;
  subjectDefault?: string;
};

type FieldErrors = Record<string, string>;

export function EnquiryForm({ productId, productName, compact = false, subjectDefault }: Props) {
  const [state, setState] = useState<"idle" | "sending" | "sent" | "error">("idle");
  const [errors, setErrors] = useState<FieldErrors>({});
  const [message, setMessage] = useState("");
  const [reference, setReference] = useState("");

  async function onSubmit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = event.currentTarget;
    const data = new FormData(form);
    setState("sending");
    setErrors({});
    setMessage("");

    const payload = {
      customer_name: String(data.get("customer_name") || ""),
      company_name: String(data.get("company_name") || ""),
      phone: String(data.get("phone") || ""),
      email: String(data.get("email") || ""),
      subject: String(data.get("subject") || ""),
      message: String(data.get("message") || ""),
      privacy_consent: data.get("privacy_consent") === "on",
      website: String(data.get("website") || ""),
      ...(productId ? { product_id: productId } : {}),
    };

    try {
      const res = await fetch("/api/enquiries", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      const body = await res.json().catch(() => ({}));
      if (res.ok) {
        setReference(body.reference_number || "");
        setState("sent");
        form.reset();
        return;
      }
      if (res.status === 422 && body.fields) {
        setErrors(body.fields as FieldErrors);
        setMessage("Please check the highlighted fields.");
      } else {
        setMessage(body.detail || "Your enquiry could not be sent. Please try again.");
      }
      setState("error");
    } catch {
      setMessage("Network error. Please check your connection and try again.");
      setState("error");
    }
  }

  if (state === "sent") {
    return (
      <div className="border border-accent/30 bg-accent-tint p-6">
        <CheckCircle2 className="h-6 w-6 text-accent-deep" aria-hidden />
        <h3 className="mt-3 text-lg text-accent-deep">Enquiry received</h3>
        <p className="mt-2 text-sm text-ink-soft">
          {reference ? (
            <>
              Your reference number is <span className="font-medium tabular-nums text-ink">{reference}</span>.
            </>
          ) : (
            "Thank you."
          )}{" "}
          The Sanzira team will contact you on the phone or email you provided, usually within one working day.
        </p>
        <button type="button" className="btn btn-outline mt-5" onClick={() => setState("idle")}>
          Send another enquiry
        </button>
      </div>
    );
  }

  return (
    <form onSubmit={onSubmit} className="space-y-4" noValidate>
      {productName ? (
        <p className="border-l-2 border-accent bg-accent-tint/60 px-3 py-2 text-sm text-ink">
          Enquiry about <span className="font-medium">{productName}</span>
        </p>
      ) : null}

      <div className={compact ? "space-y-4" : "grid gap-4 sm:grid-cols-2"}>
        <div>
          <label className="label" htmlFor="customer_name">
            Full name <span className="text-danger">*</span>
          </label>
          <input
            id="customer_name"
            name="customer_name"
            className="field"
            required
            autoComplete="name"
            aria-invalid={Boolean(errors.customer_name)}
            aria-describedby={errors.customer_name ? "err-customer_name" : undefined}
          />
          {errors.customer_name && (
            <p id="err-customer_name" className="mt-1 text-xs text-danger">
              {errors.customer_name}
            </p>
          )}
        </div>

        <div>
          <label className="label" htmlFor="company_name">
            Company name <span className="text-ink-soft">(optional)</span>
          </label>
          <input id="company_name" name="company_name" className="field" autoComplete="organization" />
        </div>

        <div>
          <label className="label" htmlFor="phone">
            Mobile number <span className="text-danger">*</span>
          </label>
          <input
            id="phone"
            name="phone"
            type="tel"
            inputMode="tel"
            className="field"
            required
            autoComplete="tel"
            placeholder="+91"
            aria-invalid={Boolean(errors.phone)}
            aria-describedby={errors.phone ? "err-phone" : undefined}
          />
          {errors.phone && (
            <p id="err-phone" className="mt-1 text-xs text-danger">
              {errors.phone}
            </p>
          )}
        </div>

        <div>
          <label className="label" htmlFor="email">
            Email address <span className="text-danger">*</span>
          </label>
          <input
            id="email"
            name="email"
            type="email"
            className="field"
            required
            autoComplete="email"
            aria-invalid={Boolean(errors.email)}
            aria-describedby={errors.email ? "err-email" : undefined}
          />
          {errors.email && (
            <p id="err-email" className="mt-1 text-xs text-danger">
              {errors.email}
            </p>
          )}
        </div>
      </div>

      {!productId && (
        <div>
          <label className="label" htmlFor="subject">
            Subject <span className="text-danger">*</span>
          </label>
          <input
            id="subject"
            name="subject"
            className="field"
            required
            defaultValue={subjectDefault}
            placeholder="Product availability, distribution, general question"
          />
        </div>
      )}

      <div>
        <label className="label" htmlFor="message">
          Message <span className="text-danger">*</span>
        </label>
        <textarea
          id="message"
          name="message"
          className="field min-h-[130px]"
          required
          minLength={10}
          aria-invalid={Boolean(errors.message)}
          aria-describedby={errors.message ? "err-message" : "hint-message"}
          placeholder={
            productName
              ? "Packing required, quantity you are planning for, and your city."
              : "Tell us what you need and the quantity you are planning for."
          }
        />
        <p id="hint-message" className="mt-1 text-xs text-ink-soft">
          Do not include prescriptions, patient details or medical records.
        </p>
        {errors.message && (
          <p id="err-message" className="mt-1 text-xs text-danger">
            {errors.message}
          </p>
        )}
      </div>

      {/* Honeypot: hidden from people, filled by bots */}
      <div aria-hidden className="hidden">
        <label htmlFor="website">Website</label>
        <input id="website" name="website" tabIndex={-1} autoComplete="off" />
      </div>

      <label className="flex items-start gap-2.5 text-sm text-ink-soft">
        <input type="checkbox" name="privacy_consent" required className="mt-1 h-4 w-4 accent-[#0E7A5F]" />
        <span>
          I agree to Sanzira Healthcare storing these details to respond to my enquiry, as described in the{" "}
          <Link href="/privacy-policy" className="text-accent underline underline-offset-2">
            privacy policy
          </Link>
          . <span className="text-danger">*</span>
        </span>
      </label>
      {errors.privacy_consent && <p className="text-xs text-danger">{errors.privacy_consent}</p>}

      {message && state === "error" && (
        <p role="alert" className="flex items-start gap-2 border border-danger/30 bg-danger/5 p-3 text-sm text-danger">
          <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" aria-hidden />
          {message}
        </p>
      )}

      <button type="submit" className="btn btn-primary w-full sm:w-auto" disabled={state === "sending"}>
        {state === "sending" ? (
          <>
            <Loader2 className="h-4 w-4 animate-spin" aria-hidden /> Sending
          </>
        ) : (
          "Send enquiry"
        )}
      </button>
    </form>
  );
}
