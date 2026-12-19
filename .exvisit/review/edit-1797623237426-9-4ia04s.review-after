import Link from "next/link";
import { notFound, permanentRedirect } from "next/navigation";
import type { Metadata } from "next";
import { ArrowRight, FileText, Package, ShieldAlert } from "lucide-react";
import { EnquiryForm } from "@/components/enquiry-form";
import { ProductGallery } from "@/components/product-gallery";
import { ProductCard } from "@/components/product-card";
import { API_URL, formatDate, SITE_URL } from "@/lib/api";
import { formatPrice } from "@/lib/utils";
import type { ProductPage } from "@/lib/types";

type Params = { slug: string };

/** Raw fetch so a 308 slug redirect from the API can be turned into a real redirect. */
async function loadProduct(slug: string): Promise<ProductPage | null> {
  let res: Response;
  try {
    res = await fetch(`${API_URL}/api/products/slug/${encodeURIComponent(slug)}`, {
      cache: "no-store",
      redirect: "manual",
      headers: { Accept: "application/json" },
    });
  } catch {
    return null;
  }
  // Called outside the try: permanentRedirect works by throwing, so catching it
  // here would turn every renamed product into a 404.
  if (res.status === 308) {
    const body = (await res.json().catch(() => ({}))) as { redirect_to?: string };
    if (body.redirect_to) permanentRedirect(body.redirect_to);
    return null;
  }
  if (!res.ok) return null;
  try {
    return (await res.json()) as ProductPage;
  } catch {
    return null;
  }
}

export async function generateMetadata({ params }: { params: Promise<Params> }): Promise<Metadata> {
  const { slug } = await params;
  const product = await loadProduct(slug);
  if (!product) {
    return {
      title: "Product not found",
      description: "This product is not part of the published Sanzira Healthcare catalogue.",
      robots: { index: false, follow: true },
    };
  }
  const seo = product.seo ?? {};
  const title = seo.title || product.name;
  const description = seo.description || product.short_description;
  const canonical = `${SITE_URL}/products/${product.slug}`;
  const image = seo.og_image || (product.images[0] ? `${SITE_URL}${product.images[0]}` : `${SITE_URL}/og-default.png`);

  return {
    title: title.replace(/\s\|\sSanzira Healthcare$/, ""),
    description,
    alternates: { canonical },
    robots: { index: true, follow: true },
    openGraph: {
      type: "website",
      url: canonical,
      title: seo.og_title || title,
      description: seo.og_description || description,
      images: [{ url: image, alt: `${product.name} | Sanzira Healthcare` }],
      siteName: "Sanzira Healthcare",
      locale: "en_IN",
    },
    twitter: {
      card: "summary_large_image",
      title: seo.og_title || title,
      description: seo.og_description || description,
      images: [image],
    },
  };
}

export default async function ProductDetailPage({ params }: { params: Promise<Params> }) {
  const { slug } = await params;
  const product = await loadProduct(slug);
  if (!product) notFound();

  const price = product.show_price ? formatPrice(product.price, product.currency) : null;

  const specifications: { label: string; value: string }[] = [
    { label: "Product code", value: product.sku },
    { label: "Brand", value: product.brand },
    { label: "Manufacturer", value: product.manufacturer },
    { label: "Category", value: product.category_name ?? "" },
    { label: "Product type", value: product.product_type },
    { label: "Composition", value: product.composition },
    { label: "Strength", value: product.strength },
    { label: "Formulation", value: product.formulation },
    { label: "Packing", value: product.pack_size },
    { label: "Prescription", value: product.prescription_required ? "Prescription required" : "" },
    { label: "Schedule", value: product.schedule_class && product.schedule_class !== "NONE" ? `Schedule ${product.schedule_class}` : "" },
    { label: "Price", value: price ?? "" },
  ].filter((row) => row.value);

  // Custom fields are rendered from data — never hardcoded.
  const customFields = product.custom_fields.filter((field) => field.label && field.value);

  const breadcrumbs = [
    { name: "Home", url: `${SITE_URL}/` },
    { name: "Products", url: `${SITE_URL}/products` },
    ...(product.category_name
      ? [{ name: product.category_name, url: `${SITE_URL}/products?category=${product.category_id}` }]
      : []),
    { name: product.name, url: `${SITE_URL}/products/${product.slug}` },
  ];

  const breadcrumbJsonLd = {
    "@context": "https://schema.org",
    "@type": "BreadcrumbList",
    itemListElement: breadcrumbs.map((crumb, index) => ({
      "@type": "ListItem",
      position: index + 1,
      name: crumb.name,
      item: crumb.url,
    })),
  };

  return (
    <div className="container-x py-8 md:py-12">
      <nav aria-label="Breadcrumb" className="text-xs text-ink-soft">
        <ol className="flex flex-wrap items-center gap-2">
          {breadcrumbs.map((crumb, index) => (
            <li key={crumb.url} className="flex items-center gap-2">
              {index > 0 && <span aria-hidden>/</span>}
              {index === breadcrumbs.length - 1 ? (
                <span className="text-ink">{crumb.name}</span>
              ) : (
                <Link href={crumb.url.replace(SITE_URL, "")} className="hover:text-ink">
                  {crumb.name}
                </Link>
              )}
            </li>
          ))}
        </ol>
      </nav>

      <div className="mt-6 grid gap-10 lg:grid-cols-[0.95fr_1.05fr] lg:gap-14">
        <div>
          <ProductGallery
            images={product.images}
            name={product.name}
            formulation={product.formulation}
            packSize={product.pack_size}
          />
          <p className="mt-3 text-xs text-ink-soft">
            Image is indicative. Product packaging, colours and pack sizes may change between batches.
          </p>
        </div>

        <div>
          <p className="eyebrow">{product.category_name || "Sanzira range"}</p>
          <h1 className="mt-2 text-[clamp(1.9rem,4vw,2.5rem)]">{product.name}</h1>

          <dl className="mt-4 flex flex-wrap gap-x-8 gap-y-2 text-sm">
            <div className="flex items-baseline gap-2">
              <dt className="text-ink-soft">Product code</dt>
              <dd className="font-medium tabular-nums">{product.sku}</dd>
            </div>
            {product.brand ? (
              <div className="flex items-baseline gap-2">
                <dt className="text-ink-soft">Brand</dt>
                <dd className="font-medium">{product.brand}</dd>
              </div>
            ) : null}
            {product.pack_size ? (
              <div className="flex items-baseline gap-2">
                <dt className="text-ink-soft">Packing</dt>
                <dd className="font-medium tabular-nums">{product.pack_size}</dd>
              </div>
            ) : null}
          </dl>

          {product.short_description ? (
            <p className="mt-5 text-[1.0625rem] leading-relaxed text-ink-soft">{product.short_description}</p>
          ) : null}

          <div className="mt-6 flex flex-wrap items-center gap-3">
            <a href="#enquiry" className="btn btn-primary">
              Request product information
            </a>
            <Link href="/contact" className="btn btn-outline">
              Contact the team
            </Link>
          </div>

          {product.prescription_required && (
            <div className="mt-5 flex items-start gap-2.5 border border-warn/30 bg-[#fdf7e9] p-3.5 text-sm text-warn">
              <ShieldAlert className="mt-0.5 h-4 w-4 shrink-0" aria-hidden />
              <p>
                This product is classified as prescription-only. Information shown here is for trade and
                clinical reference and is not medical advice. A registered medical practitioner&apos;s
                prescription is required for supply.
              </p>
            </div>
          )}

          <div className="mt-8 flex items-start gap-2.5 border border-line bg-paper-2 p-3.5 text-sm text-ink-soft">
            <Package className="mt-0.5 h-4 w-4 shrink-0 text-accent" aria-hidden />
            <p>
              This website is an information and enquiry service. Medicines are not sold online and no payment
              is taken here.
            </p>
          </div>
        </div>
      </div>

      {/* Specification and description */}
      <div className="mt-14 grid gap-10 border-t border-line pt-10 lg:grid-cols-[1.05fr_0.95fr] lg:gap-14">
        <section aria-labelledby="specs-heading">
          <h2 id="specs-heading" className="text-[1.375rem]">
            Product information
          </h2>
          <table className="spec-table mt-4">
            <caption className="sr-only">
              Verified specifications for {product.name}, including administrator-added fields
            </caption>
            <tbody>
              {specifications.map((row) => (
                <tr key={row.label}>
                  <th scope="row">{row.label}</th>
                  <td>{row.value}</td>
                </tr>
              ))}
              {customFields.map((field) => (
                <tr key={`cf-${field.label}`}>
                  <th scope="row">{field.label}</th>
                  <td>{field.value}</td>
                </tr>
              ))}
            </tbody>
          </table>
          {customFields.length === 0 ? (
            <p className="mt-3 text-xs text-ink-soft">
              No additional product-specific fields have been added to this record.
            </p>
          ) : null}
          <p className="mt-4 text-xs text-ink-soft">
            Last updated {formatDate(product.updated_at)}. Specification information is published by the
            administrator from verified records; always check the printed pack before use.
          </p>
        </section>

        <section aria-labelledby="description-heading">
          <h2 id="description-heading" className="text-[1.375rem]">
            Description
          </h2>
          {product.description ? (
            <div className="mt-4 space-y-4 text-[0.9875rem] leading-relaxed text-ink-soft">
              {product.description.split(/\n{2,}/).map((paragraph, index) => (
                <p key={index}>{paragraph}</p>
              ))}
            </div>
          ) : (
            <p className="mt-4 text-sm text-ink-soft">
              A full description has not been published for this product. Request information and our team will
              share the available details.
            </p>
          )}

          <div className="mt-6 flex items-start gap-2.5 border border-line p-4 text-sm text-ink-soft">
            <FileText className="mt-0.5 h-4 w-4 shrink-0 text-accent" aria-hidden />
            <p>
              Product information is provided for trade, pharmacy and clinical reference. It is not a
              substitute for professional medical advice, diagnosis or treatment.
            </p>
          </div>
        </section>
      </div>

      {/* Enquiry */}
      <section id="enquiry" aria-labelledby="enquiry-heading" className="mt-14 border-t border-line pt-10">
        <div className="grid gap-8 lg:grid-cols-[0.9fr_1.1fr] lg:gap-14">
          <div>
            <h2 id="enquiry-heading" className="text-[1.5rem]">
              Request information about {product.name}
            </h2>
            <p className="lede mt-3">
              Tell us the packing you need, the quantity you are planning for, and your city. The enquiry is
              recorded against this product with a reference number so it reaches the right person.
            </p>
            <ul className="mt-5 space-y-2 text-sm text-ink-soft">
              <li>No account or registration required.</li>
              <li>Enquiries are answered by the Sanzira team, usually within one working day.</li>
              <li>Do not send prescriptions, patient details or medical records.</li>
            </ul>
          </div>
          <div className="border border-line bg-paper-2/60 p-5 md:p-7">
            <EnquiryForm productId={product.id} productName={product.name} />
          </div>
        </div>
      </section>

      {/* Related */}
      {product.related.length > 0 && (
        <section aria-labelledby="related-heading" className="mt-14 border-t border-line pt-10">
          <div className="flex flex-wrap items-end justify-between gap-4">
            <div>
              <h2 id="related-heading" className="text-[1.5rem]">
                Related products
              </h2>
              <p className="mt-2 text-sm text-ink-soft">
                Other published products from the same category or the wider Sanzira catalogue.
              </p>
            </div>
            <Link href="/products" className="btn btn-ghost">
              View catalogue <ArrowRight className="h-4 w-4" aria-hidden />
            </Link>
          </div>
          <div className="mt-6 grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
            {product.related.map((item) => (
              <ProductCard key={item.id} product={item} />
            ))}
          </div>
        </section>
      )}

      <script type="application/ld+json" dangerouslySetInnerHTML={{ __html: JSON.stringify(product.jsonld) }} />
      <script type="application/ld+json" dangerouslySetInnerHTML={{ __html: JSON.stringify(breadcrumbJsonLd) }} />
    </div>
  );
}
