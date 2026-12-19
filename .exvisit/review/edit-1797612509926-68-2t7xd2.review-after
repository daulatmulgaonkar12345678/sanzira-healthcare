"use client";

import Link from "next/link";
import { useState } from "react";
import { useRouter } from "next/navigation";
import { Loader2, Plus, Save, Trash2 } from "lucide-react";
import type { Category } from "@/lib/types";

type Draft = { id?: string; name: string; description: string; sort_order: number; is_active: boolean };

const EMPTY: Draft = { name: "", description: "", sort_order: 0, is_active: true };

export function CategoryManager({ categories }: { categories: Category[] }) {
  const router = useRouter();
  const [draft, setDraft] = useState<Draft>(EMPTY);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");

  async function submit() {
    setSaving(true);
    setError("");
    setMessage("");
    try {
      const res = await fetch(draft.id ? `/api/admin/categories/${draft.id}` : "/api/admin/categories", {
        method: draft.id ? "PATCH" : "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          name: draft.name,
          description: draft.description,
          sort_order: Number(draft.sort_order) || 0,
          is_active: draft.is_active,
        }),
      });
      const body = await res.json().catch(() => ({}));
      if (!res.ok) {
        setError(typeof body.detail === "string" ? body.detail : "The category could not be saved.");
      } else {
        setDraft(EMPTY);
        setMessage("Category saved.");
        router.refresh();
      }
    } catch {
      setError("Network error. Please try again.");
    }
    setSaving(false);
  }

  async function remove(category: Category) {
    const ok = window.confirm(
      `Delete the category “${category.name}”? ${
        category.product_count > 0
          ? `${category.product_count} product(s) will become uncategorised.`
          : "It is not used by any product."
      }`,
    );
    if (!ok) return;
    setError("");
    setMessage("");
    const res = await fetch(`/api/admin/categories/${category.id}`, { method: "DELETE" });
    if (!res.ok) {
      const body = await res.json().catch(() => ({}));
      setError(body.detail || "The category could not be deleted.");
      return;
    }
    if (draft.id === category.id) setDraft(EMPTY);
    router.refresh();
  }

  return (
    <div className="grid gap-6 xl:grid-cols-[1.35fr_1fr]">
      <section className="border border-line bg-paper">
        <h2 className="border-b border-line px-5 py-4 text-[1.0625rem]">Categories</h2>
        {categories.length === 0 ? (
          <p className="px-5 py-8 text-sm text-ink-soft">
            No categories yet. Create one to group products and strengthen internal linking.
          </p>
        ) : (
          <ul>
            {categories.map((category) => (
              <li
                key={category.id}
                className="flex flex-wrap items-center justify-between gap-3 border-b border-line px-5 py-3.5 last:border-0"
              >
                <div className="min-w-0">
                  <p className="truncate text-sm font-medium">{category.name}</p>
                  <p className="text-xs text-ink-soft">
                    /{category.slug} · {category.product_count} product{category.product_count === 1 ? "" : "s"}
                    {category.is_active === false ? " · hidden" : ""}
                  </p>
                </div>
                <div className="flex items-center gap-1">
                  <button
                    type="button"
                    className="btn btn-ghost"
                    onClick={() =>
                      setDraft({
                        id: category.id,
                        name: category.name,
                        description: category.description ?? "",
                        sort_order: category.sort_order ?? 0,
                        is_active: category.is_active !== false,
                      })
                    }
                  >
                    Edit
                  </button>
                  <button
                    type="button"
                    className="btn btn-ghost text-ink-soft hover:text-danger"
                    onClick={() => remove(category)}
                    aria-label={`Delete ${category.name}`}
                  >
                    <Trash2 className="h-4 w-4" aria-hidden />
                  </button>
                </div>
              </li>
            ))}
          </ul>
        )}
      </section>

      <section className="border border-line bg-paper p-5">
        <h2 className="text-[1.0625rem]">{draft.id ? "Edit category" : "New category"}</h2>
        <form
          className="mt-4 space-y-4"
          onSubmit={(event) => {
            event.preventDefault();
            submit();
          }}
        >
          <div>
            <label className="label" htmlFor="cat-name">
              Name <span className="text-danger">*</span>
            </label>
            <input
              id="cat-name"
              className="field"
              value={draft.name}
              onChange={(event) => setDraft({ ...draft, name: event.target.value })}
              placeholder="e.g. Tablets"
              required
              minLength={2}
            />
          </div>
          <div>
            <label className="label" htmlFor="cat-description">
              Description
            </label>
            <textarea
              id="cat-description"
              className="field min-h-[72px]"
              value={draft.description}
              onChange={(event) => setDraft({ ...draft, description: event.target.value })}
              maxLength={400}
            />
          </div>
          <div className="grid gap-4 sm:grid-cols-2">
            <div>
              <label className="label" htmlFor="cat-order">
                Sort order
              </label>
              <input
                id="cat-order"
                type="number"
                className="field"
                value={draft.sort_order}
                onChange={(event) => setDraft({ ...draft, sort_order: Number(event.target.value) })}
              />
            </div>
            <label className="flex items-end gap-2 pb-2 text-sm">
              <input
                type="checkbox"
                checked={draft.is_active}
                onChange={(event) => setDraft({ ...draft, is_active: event.target.checked })}
                className="h-4 w-4 accent-[var(--accent)]"
              />
              Show on the public site
            </label>
          </div>

          {error ? (
            <p role="alert" className="border border-danger/30 bg-danger/5 p-2.5 text-xs text-danger">
              {error}
            </p>
          ) : null}
          {message ? <p className="text-xs text-accent-deep">{message}</p> : null}

          <div className="flex gap-2">
            <button type="submit" className="btn btn-primary" disabled={saving}>
              {saving ? (
                <Loader2 className="h-4 w-4 animate-spin" aria-hidden />
              ) : draft.id ? (
                <Save className="h-4 w-4" aria-hidden />
              ) : (
                <Plus className="h-4 w-4" aria-hidden />
              )}
              {draft.id ? "Save category" : "Add category"}
            </button>
            {draft.id ? (
              <button type="button" className="btn btn-outline" onClick={() => setDraft(EMPTY)}>
                Cancel
              </button>
            ) : null}
          </div>
        </form>
      </section>
    </div>
  );
}
