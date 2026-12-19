"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useState } from "react";
import {
  BarChart3,
  FolderTree,
  LayoutDashboard,
  LogOut,
  Menu,
  MessageSquare,
  Package,
  Plus,
  Search,
  Settings,
  FileText,
  X,
} from "lucide-react";
import { cn } from "@/lib/utils";

const LINKS = [
  { href: "/admin", label: "Dashboard", icon: LayoutDashboard, exact: true },
  { href: "/admin/products", label: "Products", icon: Package, exact: true },
  { href: "/admin/products/new", label: "Add product", icon: Plus },
  { href: "/admin/categories", label: "Categories", icon: FolderTree },
  { href: "/admin/enquiries", label: "Enquiries", icon: MessageSquare, badge: true },
  { href: "/admin/content", label: "Website content", icon: FileText },
  { href: "/admin/seo", label: "SEO overview", icon: Search },
  { href: "/admin/settings", label: "Settings", icon: Settings },
];

export function AdminShell({
  children,
  email,
  newEnquiries,
}: {
  children: React.ReactNode;
  email: string;
  newEnquiries: number;
}) {
  const pathname = usePathname();
  const router = useRouter();
  const [open, setOpen] = useState(false);
  const [signingOut, setSigningOut] = useState(false);

  const isActive = (href: string, exact?: boolean) =>
    exact ? pathname === href : pathname === href || (href !== "/admin" && pathname.startsWith(href));

  async function signOut() {
    setSigningOut(true);
    await fetch("/api/auth/logout", { method: "POST" }).catch(() => null);
    router.replace("/admin/login");
    router.refresh();
  }

  const nav = (
    <nav aria-label="Admin" className="flex h-full flex-col">
      <div className="border-b border-line px-5 py-5">
        <p className="text-[0.625rem] font-medium uppercase tracking-[0.18em] text-ink-soft">Sanzira</p>
        <p className="font-display text-lg leading-tight">Administration</p>
      </div>

      <ul className="flex-1 space-y-0.5 p-2">
        {LINKS.map((link) => {
          const active = isActive(link.href, link.exact);
          return (
            <li key={link.href}>
              <Link
                href={link.href}
                onClick={() => setOpen(false)}
                aria-current={active ? "page" : undefined}
                className={cn(
                  "flex items-center gap-3 border-l-2 px-3 py-2.5 text-sm transition-colors",
                  active
                    ? "border-accent bg-accent-tint/50 font-medium text-ink"
                    : "border-transparent text-ink-soft hover:bg-paper-2 hover:text-ink",
                )}
              >
                <link.icon className={cn("h-4 w-4", active && "text-accent")} aria-hidden />
                <span className="flex-1">{link.label}</span>
                {link.badge && newEnquiries > 0 ? (
                  <span className="min-w-[20px] rounded-sm bg-accent px-1.5 text-center text-[0.6875rem] font-medium tabular-nums leading-5 text-white">
                    {newEnquiries}
                  </span>
                ) : null}
              </Link>
            </li>
          );
        })}
      </ul>

      <div className="border-t border-line p-3">
        <p className="truncate px-2 text-xs text-ink-soft" title={email}>
          {email}
        </p>
        <button
          type="button"
          onClick={signOut}
          disabled={signingOut}
          className="mt-1 flex w-full items-center gap-3 px-2 py-2 text-sm text-ink-soft hover:text-danger"
        >
          <LogOut className="h-4 w-4" aria-hidden />
          {signingOut ? "Signing out…" : "Log out"}
        </button>
        <Link href="/" className="mt-1 flex items-center gap-3 px-2 py-2 text-sm text-ink-soft hover:text-ink">
          <BarChart3 className="h-4 w-4" aria-hidden />
          View website
        </Link>
      </div>
    </nav>
  );

  return (
    <div className="min-h-screen bg-paper-2/40">
      <header className="sticky top-0 z-30 flex h-14 items-center justify-between border-b border-line bg-paper px-4 lg:hidden">
        <span className="font-display text-lg">Sanzira admin</span>
        <button
          type="button"
          onClick={() => setOpen((value) => !value)}
          aria-expanded={open}
          aria-label={open ? "Close menu" : "Open menu"}
          className="inline-flex h-11 w-11 items-center justify-center border border-line"
        >
          {open ? <X className="h-4 w-4" aria-hidden /> : <Menu className="h-4 w-4" aria-hidden />}
        </button>
      </header>

      <div className="lg:grid lg:min-h-screen lg:grid-cols-[248px_1fr]">
        <aside className="hidden border-r border-line bg-paper lg:block">
          <div className="sticky top-0 h-screen">{nav}</div>
        </aside>

        {open && (
          <div className="fixed inset-0 z-40 lg:hidden">
            <div className="absolute inset-0 bg-ink/30" onClick={() => setOpen(false)} aria-hidden />
            <div className="absolute inset-y-0 left-0 w-[260px] bg-paper shadow-sticky">{nav}</div>
          </div>
        )}

        {/* A real landmark: the dashboard content is the page's main region, as on the public site. */}
        <main id="main" className="min-w-0 px-4 py-6 md:px-8 md:py-8">
          {children}
        </main>
      </div>
    </div>
  );
}
