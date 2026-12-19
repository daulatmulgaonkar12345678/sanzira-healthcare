import Link from "next/link";
import type { Metadata } from "next";
import { Clock, Mail, MapPin, Phone } from "lucide-react";
import { EnquiryForm } from "@/components/enquiry-form";
import { addressLines, getSite, mailto } from "@/lib/site";
import { SITE_URL } from "@/lib/api";

export const metadata: Metadata = {
  title: "Contact Us",
  description:
    "Contact SANZIRA HEALTHCARE PRIVATE LIMITED, Pune. Send a product or general enquiry — no account needed. Registered office in Ambegaon BK, Pune 411046.",
  alternates: { canonical: `${SITE_URL}/contact` },
};

export default async function ContactPage() {
  const site = await getSite();
  const address = addressLines(site);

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
          <li className="text-ink">Contact</li>
        </ol>
      </nav>

      <header className="mt-5 max-w-3xl">
        <h1>Contact Sanzira Healthcare</h1>
        <p className="lede mt-3">
          Send us a product question, a distribution enquiry, or ask for documentation. Every enquiry is
          recorded in our dashboard with a reference number and answered by the team — usually within one
          working day.
        </p>
      </header>

      <div className="mt-10 grid gap-10 lg:grid-cols-[0.85fr_1.15fr] lg:gap-14">
        <div>
          <h2 className="eyebrow">Company details</h2>
          <dl className="mt-4 space-y-5 text-sm">
            <div className="flex items-start gap-3">
              <MapPin className="mt-0.5 h-4 w-4 shrink-0 text-accent" aria-hidden />
              <div>
                <dt className="font-medium text-ink">Registered office</dt>
                <dd className="mt-1 text-ink-soft">
                  {address.map((line) => (
                    <span key={line} className="block">
                      {line}
                    </span>
                  ))}
                </dd>
              </div>
            </div>

            <div className="flex items-start gap-3">
              <Phone className="mt-0.5 h-4 w-4 shrink-0 text-accent" aria-hidden />
              <div>
                <dt className="font-medium text-ink">Telephone</dt>
                <dd className="mt-1 text-ink-soft">
                  {site.phone || site.alt_phone ? (
                    <>
                      {site.phone ? (
                        <a className="block hover:text-ink" href={`tel:${site.phone.replace(/\s/g, "")}`}>
                          {site.phone}
                        </a>
                      ) : null}
                      {site.alt_phone ? (
                        <a className="block hover:text-ink" href={`tel:${site.alt_phone.replace(/\s/g, "")}`}>
                          {site.alt_phone}
                        </a>
                      ) : null}
                    </>
                  ) : (
                    <span className="text-ink-soft">
                      Not published yet. Add it in the administrator settings — until then, please use the form.
                    </span>
                  )}
                </dd>
              </div>
            </div>

            <div className="flex items-start gap-3">
              <Mail className="mt-0.5 h-4 w-4 shrink-0 text-accent" aria-hidden />
              <div>
                <dt className="font-medium text-ink">Email</dt>
                <dd className="mt-1 text-ink-soft">
                  {site.email ? (
                    <a className="hover:text-ink" href={mailto(site.email)}>
                      {site.email}
                    </a>
                  ) : (
                    <span>Not published yet. Add it in the administrator settings.</span>
                  )}
                </dd>
              </div>
            </div>

            <div className="flex items-start gap-3">
              <Clock className="mt-0.5 h-4 w-4 shrink-0 text-accent" aria-hidden />
              <div>
                <dt className="font-medium text-ink">Business hours</dt>
                <dd className="mt-1 text-ink-soft">
                  {site.business_hours || "Enquiries are reviewed on working days, Monday to Saturday."}
                </dd>
              </div>
            </div>

            <div className="border-t border-line pt-5">
              <dt className="font-medium text-ink">GSTIN</dt>
              <dd className="mt-1 tabular-nums text-ink-soft">{site.gstin}</dd>
            </div>
          </dl>

          <div className="mt-8 border border-line bg-paper-2 p-5 text-sm text-ink-soft">
            <p className="font-medium text-ink">Medical emergencies</p>
            <p className="mt-1.5">
              This is a commercial enquiry channel, not a medical service. For a medical emergency contact your
              doctor or local emergency services immediately.
            </p>
          </div>
        </div>

        <div className="border border-line p-5 md:p-8">
          <h2 className="text-[1.375rem]">Send an enquiry</h2>
          <p className="mt-2 text-sm text-ink-soft">
            Fields marked <span className="text-danger">*</span> are required. No account or registration
            needed.
          </p>
          <div className="mt-6">
            <EnquiryForm />
          </div>
        </div>
      </div>
    </div>
  );
}
