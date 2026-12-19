import type { Metadata } from "next";
import Link from "next/link";
import { AlertTriangle } from "lucide-react";
import { SITE_URL } from "@/lib/api";

export const metadata: Metadata = {
  title: "Pharmaceutical Disclaimer",
  description:
    "Sanzira Healthcare publishes product information for trade and clinical reference. This website is not a pharmacy, does not sell medicines and does not provide medical advice.",
  alternates: { canonical: `${SITE_URL}/pharmaceutical-disclaimer` },
};

const POINTS = [
  {
    heading: "This is not an online pharmacy",
    body: [
      "No medicine is sold, supplied, reserved or paid for through this website. Product pages exist to publish information and to let you request details; they are not a shopping interface.",
    ],
  },
  {
    heading: "Not medical advice",
    body: [
      "Nothing here is a diagnosis, a treatment recommendation or a substitute for consulting a registered medical practitioner. Do not start, stop or change any medicine based on this website.",
      "If you think you are having a medical emergency, contact your doctor or local emergency services immediately.",
    ],
  },
  {
    heading: "Prescription-only products",
    body: [
      "Products marked as prescription-only, or classified under Schedule H, H1 or X of the Drugs and Cosmetics Rules, are supplied only against a valid prescription from a registered medical practitioner, and only through licensed channels.",
      "Information about such products on this website is intended for healthcare professionals and licensed trade, not for self-medication.",
    ],
  },
  {
    heading: "No efficacy or approval claims",
    body: [
      "Sanzira Healthcare does not publish therapeutic claims, cure claims, certification marks, manufacturing approvals or accreditation badges on this website unless they have been verified and recorded by the company.",
      "Where a field is not recorded for a product, it is left blank rather than filled with an assumption.",
    ],
  },
  {
    heading: "Accuracy and change",
    body: [
      "Product details are maintained by the company administrator and may be updated as records change. Packaging, artwork, excipients and pack sizes may differ between batches.",
      "Always read the label and the prescribing information supplied with the product before use.",
    ],
  },
  {
    heading: "Adverse events and complaints",
    body: [
      "If you suspect an adverse reaction or a quality defect, report it to your doctor or pharmacist, and contact us through the enquiry form with the product name, batch number and your contact details.",
    ],
  },
];

export default function DisclaimerPage() {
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
          <li className="text-ink">Pharmaceutical Disclaimer</li>
        </ol>
      </nav>

      <header className="mt-5 max-w-3xl">
        <p className="eyebrow">Regulatory position</p>
        <h1 className="mt-3">Pharmaceutical disclaimer</h1>
        <p className="lede mt-3">
          Please read this before relying on any product information published on this website.
        </p>
      </header>

      <div className="mt-8 flex max-w-3xl items-start gap-3 border border-warn/30 bg-[#fdf7e9] p-4 text-sm text-warn">
        <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0" aria-hidden />
        <p>
          Medicines must be used under the guidance of a registered medical practitioner. Self-medication can
          be harmful.
        </p>
      </div>

      <div className="mt-10 max-w-prose space-y-8">
        {POINTS.map((point, index) => (
          <section key={point.heading}>
            <h2 className="text-[1.1875rem]">
              {index + 1}. {point.heading}
            </h2>
            {point.body.map((paragraph) => (
              <p key={paragraph} className="mt-2.5 text-[0.9875rem] leading-relaxed text-ink-soft">
                {paragraph}
              </p>
            ))}
          </section>
        ))}

        <p className="border-t border-line pt-6 text-sm text-ink-soft">
          To report something on this website, or to ask for the verified record behind a product page,{" "}
          <Link href="/contact" className="text-accent underline underline-offset-2">
            contact the company
          </Link>
          .
        </p>
      </div>
    </div>
  );
}
