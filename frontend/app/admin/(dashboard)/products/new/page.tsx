import { apiFetch } from "@/lib/api";
import { ProductForm } from "@/components/admin/product-form";
import type { Category } from "@/lib/types";

export const dynamic = "force-dynamic";

export const metadata = {
  title: "Add product · Administration",
  robots: { index: false, follow: false },
};

export default async function NewProductPage() {
  const categories = (await apiFetch<Category[]>("/api/admin/categories", { auth: true, cache: "no-store" })) ?? [];

  return <ProductForm categories={categories} />;
}
