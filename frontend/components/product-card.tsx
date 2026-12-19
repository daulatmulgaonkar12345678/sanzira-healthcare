import Link from "next/link";
import { ArrowRight } from "lucide-react";
import { formatPrice, initials } from "@/lib/utils";
import type { Product } from "@/lib/types";

function ImageCell({ product }: { product: Product }) {
  const image = product.images[0];
  return (
    <div className="relative flex aspect-[4/3] items-center justify-center overflow-hidden border-b border-line bg-paper-2">
      {image ? (
        // eslint-disable-next-line @next/next/no-img-element
        <img
          src={image}
          alt={`${product.name}${product.formulation ? ` ${product.formulation}` : ""} | Sanzira Healthcare`}
          className="h-full w-full object-cover"
          loading="lazy"
          decoding="async"
        />
      ) : (
        <div className="flex flex-col items-center gap-2 text-ink-soft/70">
          <span
            aria-hidden
            className="font-display text-3xl tracking-[0.08em] text-ink/25"
            style={{ fontFamily: "var(--font-display), 'Archivo Narrow', sans-serif" }}
          >
            {initials(product.name) || "SZ"}
          </span>
          <span className="text-[0.6875rem] uppercase tracking-[0.16em]">Image pending</span>
        </div>
      )}
      {product.prescription_required && (
        <span className="absolute left-2 top-2 chip bg-paper/95">Rx</span>
      )}
    </div>
  );
}

export function ProductCard({ product, priority = false }: { product: Product; priority?: boolean }) {
  const price = product.show_price ? formatPrice(product.price, product.currency) : null;

  return (
    <article className="group flex h-full flex-col border border-line bg-paper transition-colors hover:border-ink/30">
      <Link href={`/products/${product.slug}`} className="block" tabIndex={-1} aria-hidden="true">
        <ImageCell product={product} />
      </Link>

      <div className="flex flex-1 flex-col p-5">
        <div className="flex items-center justify-between gap-3">
          <span className="text-[0.6875rem] font-medium uppercase tracking-[0.12em] text-ink-soft">
            {product.category_name || "Sanzira range"}
          </span>
          <span className="text-[0.6875rem] tabular-nums uppercase tracking-[0.08em] text-ink-soft">
            {product.sku}
          </span>
        </div>

        <h3 className="mt-2.5 text-[1.1875rem] leading-snug">
          <Link href={`/products/${product.slug}`} className="hover:text-accent">
            {product.name}
          </Link>
        </h3>

        <p className="mt-1.5 line-clamp-2 text-sm text-ink-soft">
          {product.composition || product.short_description || "Product information available on request."}
        </p>

        <dl className="mt-4 grid grid-cols-2 gap-x-4 gap-y-1.5 border-t border-line pt-3 text-[0.8125rem]">
          <div>
            <dt className="text-ink-soft">Strength</dt>
            <dd className="tabular-nums">{product.strength || "—"}</dd>
          </div>
          <div>
            <dt className="text-ink-soft">Packing</dt>
            <dd className="tabular-nums">{product.pack_size || "—"}</dd>
          </div>
        </dl>

        <div className="mt-auto flex items-end justify-between gap-3 pt-5">
          {price ? (
            <span className="text-sm font-medium tabular-nums">{price}</span>
          ) : (
            <span className="text-[0.8125rem] text-ink-soft">Price on request</span>
          )}
          <Link
            href={`/products/${product.slug}`}
            className="inline-flex items-center gap-1.5 text-sm font-medium text-accent hover:text-accent-deep"
          >
            View product
            <ArrowRight className="h-3.5 w-3.5" aria-hidden />
          </Link>
        </div>
      </div>
    </article>
  );
}
