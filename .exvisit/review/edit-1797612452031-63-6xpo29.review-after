"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState } from "react";
import { Archive, Copy, Loader2, Pencil, RotateCcw, Send, Trash2, Undo2 } from "lucide-react";
import { cn } from "@/lib/utils";

type Action = {
  key: string;
  label: string;
  icon: React.ComponentType<{ className?: string }>;
  danger?: boolean;
  run: () => Promise<Response>;
  confirm?: string;
  after?: string;
};

/**
 * Product lifecycle controls. Everything here calls the protected admin API,
 * so an unauthenticated click is rejected server-side too.
 */
export function ProductActions({
  id,
  status,
  compact = false,
}: {
  id: string;
  status: string;
  compact?: boolean;
}) {
  const router = useRouter();
  const [busy, setBusy] = useState<string | null>(null);
  const [error, setError] = useState("");
  const archived = status === "ARCHIVED";

  const actions: Action[] = [
    !archived && {
      key: "publish",
      label: status === "PUBLISHED" ? "Unpublish" : "Publish",
      icon: status === "PUBLISHED" ? Undo2 : Send,
      run: () =>
        fetch(`/api/admin/products/${id}/status/${status === "PUBLISHED" ? "DRAFT" : "PUBLISHED"}`, {
          method: "POST",
        }),
    },
    !archived && {
      key: "archive",
      label: "Archive",
      icon: Archive,
      run: () => fetch(`/api/admin/products/${id}/status/ARCHIVED`, { method: "POST" }),
      confirm: "Archive this product? Its public page stops being listed and leaves the sitemap.",
    },
    archived && {
      key: "restore",
      label: "Restore",
      icon: RotateCcw,
      run: () => fetch(`/api/admin/products/${id}/restore`, { method: "POST" }),
    },
    {
      key: "duplicate",
      label: "Duplicate",
      icon: Copy,
      run: () => fetch(`/api/admin/products/${id}/duplicate`, { method: "POST" }),
      after: "duplicate",
    },
    {
      key: "delete",
      label: "Delete",
      icon: Trash2,
      danger: true,
      run: () => fetch(`/api/admin/products/${id}?permanent=true`, { method: "DELETE" }),
      confirm: "Permanently delete this product? This cannot be undone.",
    },
  ].filter(Boolean) as Action[];

  // Archiving is offered for every non-archived product, including drafts.
  async function run(action: Action) {
    if (action.confirm && !window.confirm(action.confirm)) return;
    setBusy(action.key);
    setError("");
    try {
      const res = await action.run();
      if (!res.ok) {
        const body = await res.json().catch(() => ({}));
        setError(body.detail || "The action failed.");
        setBusy(null);
        return;
      }
      if (action.after === "duplicate") {
        const body = await res.json().catch(() => ({}));
        if (body.id) {
          router.push(`/admin/products/${body.id}`);
          return;
        }
      }
      router.refresh();
    } catch {
      setError("Network error. Please try again.");
    }
    setBusy(null);
  }

  return (
    <div className="flex flex-wrap items-center gap-1">
      <Link
        href={`/admin/products/${id}`}
        className={cn("btn btn-ghost", compact && "px-2")}
        aria-label="Edit product"
        title="Edit"
      >
        <Pencil className="h-4 w-4" aria-hidden />
        {compact ? null : "Edit"}
      </Link>
      {actions.map((action) => (
        <button
          key={action.key}
          type="button"
          onClick={() => run(action)}
          disabled={busy !== null}
          className={cn(
            "btn btn-ghost",
            compact && "px-2",
            action.danger && "text-danger hover:bg-danger/5",
            "text-ink-soft hover:text-ink",
            action.danger && "hover:text-danger",
          )}
          title={action.label}
          aria-label={action.label}
        >
          {busy === action.key ? (
            <Loader2 className="h-4 w-4 animate-spin" aria-hidden />
          ) : (
            <action.icon className="h-4 w-4" aria-hidden />
          )}
          {compact ? null : action.label}
        </button>
      ))}
      {error ? (
        <span role="alert" className="w-full text-xs text-danger">
          {error}
        </span>
      ) : null}
    </div>
  );
}
