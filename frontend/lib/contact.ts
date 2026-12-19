/**
 * Public contact details, in one place.
 *
 * This module deliberately imports nothing: it is read by both Server
 * Components (through `lib/site.ts`) and Client Components (the mobile menu in
 * `site-header.tsx`). Importing `lib/site.ts` from a client component would
 * drag in the server-only API client and break the browser bundle.
 *
 * Every public surface — header, footer, homepage company record, Contact Us
 * and About — reads `site.email`, which `getSite()` fills from
 * `PUBLIC_CONTACT_EMAIL`. Changing the address here changes it everywhere.
 *
 * This is a display address only. Enquiries are stored in MongoDB and shown in
 * the dashboard; nothing is emailed from the website.
 */
export const PUBLIC_CONTACT_EMAIL = "sanzirahealthcare@gmail.com";

/** Builds a `mailto:` link for any address. */
export function mailto(email: string): string {
  return `mailto:${email}`;
}
