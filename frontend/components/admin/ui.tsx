import type { Product } from "@/lib/types";
import { cn } from "@/lib/utils";

const STATUS_STYLES: Record<string, string> = {
  PUBLISHED: "chip chip-published",
  DRAFT: "chip chip-draft",
  ARCHIVED: "chip chip-archived",
  NEW: "chip chip-published",
  CONTACTED: "chip chip-draft",
  RESOLVED: "chip",
};

export function StatusChip({ status }: { status: string }) {
  return <span className={cn(STATUS_STYLES[status] ?? "chip", "shrink-0")}>{status.toLowerCase()}</span>;
}

export function AdminCard({
  label,
  value,
  hint,
  accent = false,
}: {
  label: string;
  value: number | string;
  hint?: string;
  accent?: boolean;
}) {
  return (
    <div className={cn("border border-line bg-paper p-5", accent && "border-accent/25 bg-accent-tint/40")}>
      <p className="text-[0.75rem] font-medium uppercase tracking-[0.1em] text-ink-soft">{label}</p>
      <p className="mt-2 font-display text-[2rem] leading-none tabular-nums">{value}</p>
      {hint ? <p className="mt-2 text-xs text-ink-soft">{hint}</p> : null}
    </div>
  );
}

export function EmptyState({ title, body, action }: { title: string; body: string; action?: React.ReactNode }) {
  return (
    <div className="border border-dashed border-line p-8 text-center">
      <p className="font-display text-lg">{title}</p>
      <p className="mx-auto mt-2 max-w-md text-sm text-ink-soft">{body}</p>
      {action ? <div className="mt-4 flex justify-center">{action}</div> : null}
    </div>
  );
}

export function SeoPreview({ product }: { product: Pick<Product, "name" | "slug"> }) {
  return (
    <div className="border border-line bg-paper p-4">
      <p className="text-xs text-[#3c4043]">sanzirahealthcare.com › products › {product.slug || "product-name"}</p>
      <p className="mt-1 text-[1.05rem] leading-snug text-[#1a0dab]">{product.name || "Product name"}</p>
    </div>
  );
}
