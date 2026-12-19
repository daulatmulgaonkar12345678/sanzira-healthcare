import { SiteHeader } from "@/components/site-header";
import { SiteFooter } from "@/components/site-footer";
import { getSite, NAV_LINKS } from "@/lib/site";
import { apiFetch } from "@/lib/api";

/** Public website chrome and organisation-level structured data. */
export default async function SiteLayout({ children }: { children: React.ReactNode }) {
  const [site, organization, website] = await Promise.all([
    getSite(),
    apiFetch<Record<string, unknown>>("/api/structured-data/organization", { revalidate: 3600 }),
    apiFetch<Record<string, unknown>>("/api/structured-data/website", { revalidate: 3600 }),
  ]);

  return (
    <>
      <a
        href="#main"
        className="sr-only focus:not-sr-only focus:fixed focus:left-4 focus:top-4 focus:z-50 focus:rounded-sm focus:bg-ink focus:px-4 focus:py-2 focus:text-white"
      >
        Skip to content
      </a>
      <SiteHeader site={site} links={NAV_LINKS} />
      <main id="main" className="flex-1">
        {children}
      </main>
      <SiteFooter site={site} />
      {organization ? (
        <script
          type="application/ld+json"
          dangerouslySetInnerHTML={{ __html: JSON.stringify(organization) }}
        />
      ) : null}
      {website ? (
        <script type="application/ld+json" dangerouslySetInnerHTML={{ __html: JSON.stringify(website) }} />
      ) : null}
    </>
  );
}
