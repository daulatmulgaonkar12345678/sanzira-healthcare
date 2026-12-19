import { apiFetch } from "@/lib/api";
import type { SiteSettings } from "@/lib/types";
import { PUBLIC_CONTACT_EMAIL } from "@/lib/contact";

/**
 * The public contact address lives in `lib/contact.ts` so client components can
 * read it too. `getSite()` publishes it on every surface through `site.email`.
 */
export { PUBLIC_CONTACT_EMAIL, mailto } from "@/lib/contact";

/** Company facts taken from the GST record. Never invented. */
export const FALLBACK_SITE: SiteSettings = {
  company_name: "SANZIRA HEALTHCARE PRIVATE LIMITED",
  legal_name: "SANZIRA HEALTHCARE PRIVATE LIMITED",
  gstin: "27ABSCS5154K1ZM",
  phone: "",
  alt_phone: "",
  email: PUBLIC_CONTACT_EMAIL,
  address_line1: "Sr. No. 6/1A, Kedareshor Park, Khopadenagar Gujarniba Road",
  address_line2: "Ambegaon BK, Haveli, Pune",
  city: "Pune",
  state: "Maharashtra",
  pincode: "411046",
  country: "India",
  tagline: "Pharmaceutical products and formulations",
  intro:
    "SANZIRA HEALTHCARE PRIVATE LIMITED is a pharmaceutical company based in Pune, Maharashtra. This catalogue publishes verified product information — composition, strength, formulation and packing — and lets pharmacies, distributors and clinicians request information directly from our team.",
  business_hours: "",
  map_url: "",
  social_linkedin: "",
};

export async function getSite(): Promise<SiteSettings> {
  const data = await apiFetch<SiteSettings>("/api/site", { revalidate: 60 });
  if (!data) return FALLBACK_SITE;
  const site = { ...FALLBACK_SITE, ...data };
  // A blank stored address must not hide the published one.
  return { ...site, email: site.email?.trim() || PUBLIC_CONTACT_EMAIL };
}

export function addressLines(site: SiteSettings): string[] {
  return [
    site.address_line1,
    site.address_line2,
    [site.city, site.state, site.pincode].filter(Boolean).join(", "),
    site.country,
  ].filter(Boolean);
}

export const NAV_LINKS = [
  { href: "/", label: "Home" },
  { href: "/products", label: "Products" },
  { href: "/about", label: "About" },
  { href: "/contact", label: "Contact" },
];

export const LEGAL_LINKS = [
  { href: "/privacy-policy", label: "Privacy Policy" },
  { href: "/terms-and-conditions", label: "Terms & Conditions" },
  { href: "/pharmaceutical-disclaimer", label: "Pharmaceutical Disclaimer" },
];
