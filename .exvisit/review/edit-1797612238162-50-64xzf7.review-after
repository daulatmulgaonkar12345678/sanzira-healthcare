import type { Metadata } from "next";
import Link from "next/link";
import { getSite } from "@/lib/site";
import { SITE_URL } from "@/lib/api";

type Section = { heading: string; body: string[] };

const SECTIONS: Section[] = [
  {
    heading: "Who we are",
    body: [
      "This website is operated by SANZIRA HEALTHCARE PRIVATE LIMITED, a company registered in India with its registered office in Pune, Maharashtra (PIN 411046) and GSTIN 27ABSCS5154K1ZM.",
      "The website publishes information about pharmaceutical products and provides an enquiry channel. It is not an online pharmacy, does not sell medicines and does not take payment for any product.",
    ],
  },
  {
    heading: "What we collect",
    body: [
      "When you submit an enquiry we collect the information you enter: your name, company name (where provided), phone number, email address, subject and message. If you enquire from a product page, the product you were viewing is recorded with the enquiry.",
      "Our servers also record standard technical information needed to operate the site, including the IP address of a submission for abuse prevention. We do not use advertising cookies or third-party tracking pixels.",
    ],
  },
  {
    heading: "Why we use it",
    body: [
      "We use your details only to respond to your enquiry, to keep a record of the business communication, and to prevent spam and abuse of the enquiry form. We do not sell or rent personal data.",
    ],
  },
  {
    heading: "How long we keep it",
    body: [
      "Enquiries are retained in our administration system for business record keeping. You may ask us to delete an enquiry you submitted; we will do so unless we are required to keep it for a legal or regulatory reason.",
    ],
  },
  {
    heading: "Who can see it",
    body: [
      "Enquiry records are visible only to the company administrator. They are stored in a managed MongoDB Atlas database and may be processed by our hosting provider (Vercel for the website, Render or AWS for the application server) strictly to operate the service.",
    ],
  },
  {
    heading: "Your choices",
    body: [
      "You may ask for a copy of the enquiry details we hold, request correction of inaccurate details, or ask us to delete them. Use the contact details on the Contact page and include your enquiry reference number.",
    ],
  },
  {
    heading: "Security",
    body: [
      "Access to enquiry and product data requires administrator authentication with a hashed password and a signed session cookie. Data is transferred over HTTPS in production. No system is perfectly secure, so please do not send prescriptions, patient records or other sensitive medical information through this website.",
    ],
  },
  {
    heading: "Changes to this policy",
    body: [
      "If this policy changes, the updated version will be published on this page. The date shown below reflects the version in force.",
    ],
  },
];

export const metadata: Metadata = {
  title: "Privacy Policy",
  description:
    "How SANZIRA HEALTHCARE PRIVATE LIMITED collects, uses and retains the details you submit through this website's enquiry forms.",
  alternates: { canonical: `${SITE_URL}/privacy-policy` },
};

export default async function PrivacyPolicyPage() {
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
          <li className="text-ink">Privacy Policy</li>
        </ol>
      </nav>

      <header className="mt-5 max-w-3xl">
        <h1>Privacy policy</h1>
        <p className="lede mt-3">
          This policy explains what happens to the information you send us through this website.
        </p>
        <p className="mt-3 text-xs text-ink-soft">Applies to {site.legal_name}. GSTIN {site.gstin}.</p>
      </header>

      <div className="mt-10 grid gap-10 lg:grid-cols-[200px_1fr] lg:gap-14">
        <nav aria-label="On this page" className="hidden lg:block">
          <p className="eyebrow">On this page</p>
          <ol className="mt-3 space-y-1.5 text-sm">
            {SECTIONS.map((section, index) => (
              <li key={section.heading}>
                <a href={`#s${index + 1}`} className="text-ink-soft hover:text-ink">
                  {index + 1}. {section.heading}
                </a>
              </li>
            ))}
          </ol>
        </nav>

        <div className="max-w-prose space-y-8">
          {SECTIONS.map((section, index) => (
            <section key={section.heading} id={`s${index + 1}`}>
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
        </div>
      </div>
    </div>
  );
}
