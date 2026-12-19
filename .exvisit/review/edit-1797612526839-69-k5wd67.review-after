import { apiFetch } from "@/lib/api";
import { CategoryManager } from "@/components/admin/category-manager";
import type { Category } from "@/lib/types";

export const dynamic = "force-dynamic";

export const metadata = {
  title: "Categories · Administration",
  robots: { index: false, follow: false },
};

export default async function AdminCategoriesPage() {
  const categories = (await apiFetch<Category[]>("/api/admin/categories", { auth: true, cache: "no-store" })) ?? [];

  return (
    <div className="space-y-6">
      <header>
        <p className="eyebrow">Catalogue</p>
        <h1 className="mt-1.5 text-[1.75rem]">Categories</h1>
        <p className="mt-1 text-sm text-ink-soft">
          Categories group products on the public catalogue and link related product pages together.
        </p>
      </header>
      <CategoryManager categories={categories} />
    </div>
  );
}
