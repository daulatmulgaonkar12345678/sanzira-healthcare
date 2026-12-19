import { redirect } from "next/navigation";
import { apiFetch } from "@/lib/api";
import { AdminShell } from "@/components/admin/shell";
import type { Stats } from "@/lib/types";

export const dynamic = "force-dynamic";

export const metadata = {
  title: "Administration",
  robots: { index: false, follow: false },
};

type AdminUser = { id: string; email: string; name: string };

export default async function AdminLayout({ children }: { children: React.ReactNode }) {
  const me = await apiFetch<AdminUser>("/api/auth/me", { auth: true, cache: "no-store" });
  if (!me) redirect("/admin/login");

  const stats = await apiFetch<Stats>("/api/admin/stats", { auth: true, cache: "no-store" });

  return (
    <AdminShell email={me.email} newEnquiries={stats?.new_enquiries ?? 0}>
      {children}
    </AdminShell>
  );
}
