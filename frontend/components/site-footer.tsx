import Link from "next/link";
import { MapPin, Mail, Phone, ShieldCheck } from "lucide-react";
import { Wordmark } from "@/components/logo";
import { addressLines, LEGAL_LINKS, NAV_LINKS, mailto } from "@/lib/site";
import type { SiteSettings } from "@/lib/types";

export function SiteFooter({ site }: { site: SiteSettings }) {
  const address = addressLines(site);

  return (
    <footer className="mt-24 border-t border-line bg-paper-2">
      <div className="container-x grid gap-10 py-14 md:grid-cols-[1.4fr_1fr_1fr] md:gap-12">
        <div>
          <Wordmark />
          <p className="mt-5 max-w-sm text-sm leading-relaxed text-ink-soft">
            Pharmaceutical product information and enquiries. This website is not an online pharmacy and
            does not sell medicines.
          </p>
          <dl className="mt-6 space-y-3 text-sm">
            <div className="flex items-start gap-2.5">
              <dt className="sr-only">Registered address</dt>
              <MapPin className="mt-0.5 h-4 w-4 shrink-0 text-accent" aria-hidden />
              <dd className="text-ink-soft">
                <span className="block font-medium text-ink">Registered office</span>
                {address.map((line) => (
                  <span key={line} className="block">
                    {line}
                  </span>
                ))}
              </dd>
            </div>
            {site.phone ? (
              <div className="flex items-center gap-2.5">
                <dt className="sr-only">Phone</dt>
                <Phone className="h-4 w-4 shrink-0 text-accent" aria-hidden />
                <dd>
                  <a className="text-ink-soft hover:text-ink" href={`tel:${site.phone.replace(/\s/g, "")}`}>
                    {site.phone}
                  </a>
                </dd>
              </div>
            ) : null}
            {site.email ? (
              <div className="flex items-center gap-2.5">
                <dt className="sr-only">Email</dt>
                <Mail className="h-4 w-4 shrink-0 text-accent" aria-hidden />
                <dd>
                  <a className="text-ink-soft hover:text-ink" href={mailto(site.email)}>
                    {site.email}
                  </a>
                </dd>
              </div>
            ) : null}
            <div className="flex items-center gap-2.5">
              <dt className="sr-only">GSTIN</dt>
              <ShieldCheck className="h-4 w-4 shrink-0 text-accent" aria-hidden />
              <dd className="text-ink-soft">
                GSTIN <span className="font-medium tabular-nums text-ink">{site.gstin}</span>
              </dd>
            </div>
          </dl>
        </div>

        <nav aria-label="Footer" className="text-sm">
          <h2 className="eyebrow mb-4">Catalogue</h2>
          <ul className="space-y-2.5">
            {NAV_LINKS.map((link) => (
              <li key={link.href}>
                <Link href={link.href} className="text-ink-soft hover:text-ink">
                  {link.label}
                </Link>
              </li>
            ))}
            <li>
              <Link href="/contact" className="text-ink-soft hover:text-ink">
                Request product information
              </Link>
            </li>
          </ul>
        </nav>

        <nav aria-label="Legal" className="text-sm">
          <h2 className="eyebrow mb-4">Legal</h2>
          <ul className="space-y-2.5">
            {LEGAL_LINKS.map((link) => (
              <li key={link.href}>
                <Link href={link.href} className="text-ink-soft hover:text-ink">
                  {link.label}
                </Link>
              </li>
            ))}
            <li>
              <Link href="/admin/login" className="text-ink-soft hover:text-ink">
                Administrator sign in
              </Link>
            </li>
          </ul>
        </nav>
      </div>

      <div className="border-t border-line">
        <div className="container-x flex flex-col gap-2 py-6 text-xs text-ink-soft md:flex-row md:items-center md:justify-between">
          <p>
            © {new Date().getFullYear()} {site.legal_name}. All rights reserved.
          </p>
          <p>
            Registered in Maharashtra, India · GSTIN <span className="tabular-nums">{site.gstin}</span>
          </p>
        </div>
      </div>
    </footer>
  );
}
