import { apiFetch } from "@/lib/api";
import { SettingsForm } from "@/components/admin/settings-form";
import type { SiteSettings } from "@/lib/types";

export const dynamic = "force-dynamic";

export const metadata = {
  title: "Website content · Administration",
  robots: { index: false, follow: false },
};

export default async function AdminContentPage() {
  const settings = await apiFetch<SiteSettings>("/api/admin/settings", { auth: true, cache: "no-store" });

  return (
    <div className="space-y-6">
      <header>
        <p className="eyebrow">Public site</p>
        <h1 className="mt-1.5 text-[1.75rem]">Website content</h1>
        <p className="mt-1 text-sm text-ink-soft">
          The introduction and tagline used across the public website. Product copy lives with each product.
        </p>
      </header>
      <SettingsForm initial={settings} mode="content" />
    </div>
  );
}
