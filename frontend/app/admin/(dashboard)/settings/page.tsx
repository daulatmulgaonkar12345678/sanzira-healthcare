import { apiFetch } from "@/lib/api";
import { PasswordForm, SettingsForm } from "@/components/admin/settings-form";
import type { SiteSettings } from "@/lib/types";

export const dynamic = "force-dynamic";

export const metadata = {
  title: "Settings · Administration",
  robots: { index: false, follow: false },
};

export default async function AdminSettingsPage() {
  const settings = await apiFetch<SiteSettings>("/api/admin/settings", { auth: true, cache: "no-store" });

  return (
    <div className="space-y-6">
      <header>
        <p className="eyebrow">Configuration</p>
        <h1 className="mt-1.5 text-[1.75rem]">Settings</h1>
        <p className="mt-1 text-sm text-ink-soft">
          Company registration details and contact channels used across the public website.
        </p>
      </header>
      <SettingsForm initial={settings} mode="settings" />
      <PasswordForm />
    </div>
  );
}
