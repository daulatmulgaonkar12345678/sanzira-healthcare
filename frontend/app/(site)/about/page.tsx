import Link from "next/link";
import type { Metadata } from "next";
import { Building2, ClipboardCheck, MapPin, ShieldCheck } from "lucide-react";
import { addressLines, getSite } from "@/lib/site";
import { SITE_URL } from "@/lib/api";

export const metadata: Metadata = {
  title: "About the Company",
  description:
    "SANZIRA HEALTHCARE PRIVATE LIMITED, Pune — a pharmaceutical company publishing verified product information and answering product enquiries. Registered GSTIN 27ABSCS5154K1ZM.",
  alternates: { canonical: `${SITE_URL}/about` },
};

export default async function AboutPage() {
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
          <li className="text-ink">About</li>
        </ol>
      </nav>

      <header className="mt-5 max-w-3xl">
        <p className="eyebrow">About the company</p>
        <h1 className="mt-3">Sanzira Healthcare, Pune</h1>
        <p className="lede mt-4">{site.intro}</p>
      </header>

      <div className="mt-12 grid gap-px border border-line bg-line md:grid-cols-3">
        {[
          {
            icon: Building2,
            title: "What we publish",
            body: "Product names, codes, composition, strength, formulation, packing and any product-specific fields the administrator adds. Nothing beyond what has been recorded and reviewed.",
          },
          {
            icon: ClipboardCheck,
            title: "How records are kept",
            body: "Every product is entered in the Sanzira dashboard. Publishing requires a description, and regulated products stay unpublished until compliance review is marked approved.",
          },
          {
            icon: ShieldCheck,
            title: "What we do not claim",
            body: "No certifications, manufacturing approvals or therapeutic claims are published unless verified and entered by the company. This site does not sell medicines.",
          },
        ].map((item) => (
          <div key={item.title} className="bg-paper p-6">
            <item.icon className="h-5 w-5 text-accent" aria-hidden />
            <h2 className="mt-4 text-[1.125rem]">{item.title}</h2>
            <p className="mt-2 text-sm leading-relaxed text-ink-soft">{item.body}</p>
          </div>
        ))}
      </div>

      <div className="mt-14 grid gap-10 lg:grid-cols-[200px_1fr] lg:gap-14">
        <h2 className="eyebrow">Registered details</h2>
        <div>
          <dl className="max-w-2xl">
            <div className="flex flex-col gap-1 border-t border-line py-4 sm:flex-row sm:gap-6">
              <dt className="w-56 shrink-0 text-sm text-ink-soft">Legal name</dt>
              <dd>{site.legal_name}</dd>
            </div>
            <div className="flex flex-col gap-1 border-t border-line py-4 sm:flex-row sm:gap-6">
              <dt className="w-56 shrink-0 text-sm text-ink-soft">GSTIN</dt>
              <dd className="tabular-nums">{site.gstin}</dd>
            </div>
            <div className="flex flex-col gap-1 border-t border-line py-4 sm:flex-row sm:gap-6">
              <dt className="w-56 shrink-0 text-sm text-ink-soft">Registered address</dt>
              <dd>
                {address.map((line) => (
                  <span key={line} className="block">
                    {line}
                  </span>
                ))}
              </dd>
            </div>
            <div className="flex flex-col gap-1 border-y border-line py-4 sm:flex-row sm:gap-6">
              <dt className="w-56 shrink-0 text-sm text-ink-soft">Country</dt>
              <dd>India</dd>
            </div>
          </dl>

          <div className="mt-8 flex items-start gap-3 border border-line bg-paper-2 p-5">
            <MapPin className="mt-0.5 h-5 w-5 shrink-0 text-accent" aria-hidden />
            <div className="text-sm text-ink-soft">
              <p className="font-medium text-ink">Visiting or sending documents?</p>
              <p className="mt-1">
                Use the registered address above and confirm the appointment with the team first. Telephone and
                email are published from the administrator settings when available.
              </p>
              <Link href="/contact" className="mt-3 inline-flex text-accent hover:text-accent-deep">
                Go to contact page
              </Link>
            </div>
          </div>
        </div>
      </div>

      <section className="mt-14 border-t border-line pt-10">
        <h2 className="eyebrow">Compliance position</h2>
        <div className="mt-4 max-w-3xl space-y-4 text-[0.9875rem] leading-relaxed text-ink-soft">
          <p>
            This website provides pharmaceutical product information and an enquiry channel for trade, pharmacy
            and clinical users. It does not offer medicines for online sale, does not take payment, and does not
            provide diagnosis, prescriptions or treatment advice.
          </p>
          <p>
            Product information is entered by the company administrator and reviewed under the company&apos;s
            internal compliance approval before publication. Information displayed here may change as records
            are updated; the printed pack and the prescribing information supplied with the product always take
            precedence.
          </p>
          <p>
            For the full position, read the{" "}
            <Link href="/pharmaceutical-disclaimer" className="text-accent underline underline-offset-2">
              pharmaceutical disclaimer
            </Link>{" "}
            and the{" "}
            <Link href="/terms-and-conditions" className="text-accent underline underline-offset-2">
              terms and conditions
            </Link>
            .
          </p>
        </div>
      </section>
    </div>
  );
}
