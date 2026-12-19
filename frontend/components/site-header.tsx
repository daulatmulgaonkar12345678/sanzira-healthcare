"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useEffect, useState } from "react";
import { Menu, X, Phone, Mail } from "lucide-react";
import { Wordmark } from "@/components/logo";
import { cn } from "@/lib/utils";
import { mailto } from "@/lib/contact";
import type { SiteSettings } from "@/lib/types";

export function SiteHeader({ site, links }: { site: SiteSettings; links: { href: string; label: string }[] }) {
  const pathname = usePathname();
  const [open, setOpen] = useState(false);

  useEffect(() => {
    setOpen(false);
  }, [pathname]);

  useEffect(() => {
    document.body.style.overflow = open ? "hidden" : "";
    return () => {
      document.body.style.overflow = "";
    };
  }, [open]);

  const isActive = (href: string) => (href === "/" ? pathname === "/" : pathname.startsWith(href));

  return (
    <header className="sticky top-0 z-40 border-b border-line bg-paper/95 backdrop-blur supports-[backdrop-filter]:bg-paper/85">
      <div className="container-x flex h-[68px] items-center justify-between gap-6">
        <Link href="/" aria-label="Sanzira Healthcare home" className="flex items-center">
          <Wordmark compact priority />
        </Link>

        <nav aria-label="Primary" className="hidden items-center gap-8 md:flex">
          {links.map((link) => (
            <Link
              key={link.href}
              href={link.href}
              aria-current={isActive(link.href) ? "page" : undefined}
              className={cn(
                "relative py-2 text-[0.9375rem] text-ink-soft transition-colors hover:text-ink",
                isActive(link.href) && "text-ink",
              )}
            >
              {link.label}
              {isActive(link.href) && (
                <span aria-hidden className="absolute inset-x-0 -bottom-[1px] h-[2px] bg-accent" />
              )}
            </Link>
          ))}
        </nav>

        <div className="hidden items-center gap-4 md:flex">
          {site.phone ? (
            <a
              href={`tel:${site.phone.replace(/\s/g, "")}`}
              className="flex items-center gap-1.5 text-sm text-ink-soft hover:text-ink"
            >
              <Phone className="h-3.5 w-3.5" aria-hidden />
              {site.phone}
            </a>
          ) : null}
          <Link href="/contact" className="btn btn-primary">
            Request information
          </Link>
        </div>

        <button
          type="button"
          onClick={() => setOpen((value) => !value)}
          aria-expanded={open}
          aria-controls="mobile-nav"
          aria-label={open ? "Close menu" : "Open menu"}
          className="inline-flex h-11 w-11 items-center justify-center rounded-sm border border-line text-ink md:hidden"
        >
          {open ? <X className="h-5 w-5" aria-hidden /> : <Menu className="h-5 w-5" aria-hidden />}
        </button>
      </div>

      {open && (
        <div id="mobile-nav" className="border-t border-line bg-paper md:hidden">
          <nav aria-label="Mobile" className="container-x flex flex-col py-3">
            {links.map((link) => (
              <Link
                key={link.href}
                href={link.href}
                className={cn(
                  "border-b border-line py-3.5 text-[1.0625rem] text-ink",
                  isActive(link.href) && "text-accent",
                )}
              >
                {link.label}
              </Link>
            ))}
            <Link href="/contact" className="btn btn-primary mt-4 justify-center">
              Request information
            </Link>
            <div className="mt-4 space-y-2 pb-4 text-sm text-ink-soft">
              {site.phone ? (
                <a href={`tel:${site.phone.replace(/\s/g, "")}`} className="flex items-center gap-2">
                  <Phone className="h-4 w-4" aria-hidden /> {site.phone}
                </a>
              ) : null}
              {site.email ? (
                <a href={mailto(site.email)} className="flex items-center gap-2">
                  <Mail className="h-4 w-4" aria-hidden /> {site.email}
                </a>
              ) : null}
            </div>
          </nav>
        </div>
      )}
    </header>
  );
}
