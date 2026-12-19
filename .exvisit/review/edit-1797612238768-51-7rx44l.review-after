import type { Metadata } from "next";
import Link from "next/link";
import { getSite } from "@/lib/site";
import { SITE_URL } from "@/lib/api";

const SECTIONS = [
  {
    heading: "Purpose of this website",
    body: [
      "This website provides information about pharmaceutical products distributed by SANZIRA HEALTHCARE PRIVATE LIMITED and allows visitors to submit enquiries. It is intended for trade, pharmacy, distribution and clinical audiences in India.",
      "Nothing on this website constitutes an offer for sale, a quotation, a prescription, or medical advice. No payment is collected and no order is placed through this website.",
    ],
  },
  {
    heading: "Product information",
    body: [
      "Product records are entered and maintained by the company administrator from verified information. Composition, strength, formulation, packing and any additional product-specific fields are published as recorded.",
      "Packaging, artwork, excipients and pack sizes can change between batches. The information printed on the pack supplied with the product, and the prescribing information that accompanies it, take precedence over anything shown on this website.",
    ],
  },
  {
    heading: "Enquiries and response",
    body: [
      "Submitting an enquiry does not create a contract, a reservation of stock or a supply commitment. Availability, pricing, minimum order quantities and delivery terms are confirmed separately by the company in writing.",
    ],
  },
  {
    heading: "Regulatory context",
    body: [
      "Pharmaceutical products in India are subject to the Drugs and Cosmetics Act, 1940 and the rules made under it, including labelling and advertising requirements. Products classified as prescription-only, or falling under Schedule H, H1 or X, require a valid prescription from a registered medical practitioner for supply and are not promoted to the public for self-medication.",
      "Where a product carries such a classification, it is shown on the product page, and publication of regulated product information remains subject to the company's internal compliance review.",
    ],
  },
  {
    heading: "Acceptable use",
    body: [
      "You agree not to submit false or misleading enquiries, to use the enquiry form for unsolicited advertising, or to attempt to access administrative areas of this website. Automated scraping of the catalogue is not permitted without written consent.",
    ],
  },
  {
    heading: "Intellectual property",
    body: [
      "The Sanzira name, logo, page layouts and catalogue records are the property of the company. Third-party trademarks and brand names referenced in product records remain the property of their respective owners.",
    ],
  },
  {
    heading: "Limitation of liability",
    body: [
      "The website is provided on an “as is” basis. While the company takes care to keep records accurate and current, it does not warrant that the website will be uninterrupted or free of error, and it is not liable for decisions taken solely on the basis of information published here.",
    ],
  },
  {
    heading: "Governing law",
    body: [
      "These terms are governed by the laws of India. Disputes are subject to the exclusive jurisdiction of the courts at Pune, Maharashtra.",
    ],
  },
];

export const metadata: Metadata = {
  title: "Terms and Conditions",
  description:
    "Terms governing use of the SANZIRA HEALTHCARE PRIVATE LIMITED website, its product catalogue and its enquiry service.",
  alternates: { canonical: `${SITE_URL}/terms-and-conditions` },
};

export default async function TermsPage() {
  const site = await getSite();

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
          <li className="text-ink">Terms &amp; Conditions</li>
        </ol>
      </nav>

      <header className="mt-5 max-w-3xl">
        <h1>Terms and conditions</h1>
        <p className="lede mt-3">
          These terms apply to every visit to this website and to every enquiry submitted through it.
        </p>
        <p className="mt-3 text-xs text-ink-soft">{site.legal_name} · GSTIN {site.gstin}</p>
      </header>

      <div className="mt-10 max-w-prose space-y-8">
        {SECTIONS.map((section, index) => (
          <section key={section.heading}>
            <h2 className="text-[1.1875rem]">
              {index + 1}. {section.heading}
            </h2>
            {section.body.map((paragraph) => (
              <p key={paragraph} className="mt-2.5 text-[0.9875rem] leading-relaxed text-ink-soft">
                {paragraph}
              </p>
            ))}
          </section>
        ))}
        <p className="border-t border-line pt-6 text-sm text-ink-soft">
          Questions about these terms?{" "}
          <Link href="/contact" className="text-accent underline underline-offset-2">
            Contact the company
          </Link>
          .
        </p>
      </div>
    </div>
  );
}
