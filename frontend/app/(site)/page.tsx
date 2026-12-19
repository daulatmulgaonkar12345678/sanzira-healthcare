import Link from "next/link";
import { ArrowRight, Check, FileText, Phone } from "lucide-react";
import { BlisterIllustration } from "@/components/illustrations";
import { ProductCard } from "@/components/product-card";
import { getSite, addressLines, mailto } from "@/lib/site";
import { apiFetch } from "@/lib/api";
import type { Category, Paged, Product } from "@/lib/types";

export const dynamic = "force-dynamic";

const STEPS = [
  {
    title: "Find the product",
    body: "Search by product name, brand or product code. Every published product has its own page with composition, strength, formulation and packing.",
  },
  {
    title: "Send the enquiry",
    body: "Use “Request product information”. Tell us the packing you need, the quantity you are planning for, and your city. No account is needed.",
  },
  {
    title: "Our team replies",
    body: "Enquiries are logged with a reference number and answered by the Sanzira team on the phone or email you provide.",
  },
];

export default async function HomePage() {
  const [site, products, featured, categories] = await Promise.all([
    getSite(),
    apiFetch<Paged<Product>>("/api/products?page_size=4&sort=recent", { revalidate: 30 }),
    apiFetch<Product[]>("/api/products/featured?limit=3", { revalidate: 30 }),
    apiFetch<Category[]>("/api/categories", { revalidate: 60 }),
  ]);

  const recent = products?.items ?? [];
  const shown = featured && featured.length > 0 ? featured : recent.slice(0, 3);
  const address = addressLines(site);
  const totalProducts = products?.total ?? 0;

  return (
    <>
      {/* Statement block: no photographic hero, content first */}
      <section className="border-b border-line">
        <div className="container-x grid gap-10 py-14 md:py-20 lg:grid-cols-[1.15fr_0.85fr] lg:items-center lg:gap-16">
          <div>
            <p className="eyebrow">
              Pune, Maharashtra <span aria-hidden className="mx-2 text-line">/</span> GSTIN {site.gstin}
            </p>
            <h1 className="mt-4 max-w-[22ch] text-[clamp(2.1rem,5.2vw,3.25rem)]">
              Pharmaceutical formulations, documented rather than advertised.
            </h1>
            <p className="lede mt-5">
              {site.intro ||
                "Sanzira Healthcare publishes the composition, strength, formulation and packing of every product in the range — and answers product enquiries directly."}
            </p>

            <div className="mt-8 flex flex-wrap items-center gap-3">
              <Link href="/products" className="btn btn-primary">
                Browse the catalogue
                <ArrowRight className="h-4 w-4" aria-hidden />
              </Link>
              <Link href="/contact" className="btn btn-outline">
                Request information
              </Link>
            </div>

            <dl className="mt-10 flex flex-wrap gap-x-10 gap-y-4 border-t border-line pt-5 text-sm">
              <div>
                <dt className="eyebrow">Products published</dt>
                <dd className="mt-1 font-display text-2xl tabular-nums">{totalProducts}</dd>
              </div>
              <div>
                <dt className="eyebrow">Therapeutic categories</dt>
                <dd className="mt-1 font-display text-2xl tabular-nums">{categories?.length ?? 0}</dd>
              </div>
              <div>
                <dt className="eyebrow">Enquiries</dt>
                <dd className="mt-1 text-sm text-ink-soft">No account required</dd>
              </div>
            </dl>
          </div>

          <div className="hidden lg:block">
            <BlisterIllustration className="h-auto w-full max-w-[420px]" />
          </div>
        </div>
      </section>

      {/* Catalogue index */}
      <section aria-labelledby="range-heading" className="border-b border-line">
        <div className="container-x row-editorial">
          <div>
            <h2 id="range-heading" className="eyebrow">
              The range
            </h2>
          </div>
          <div>
            <h2 className="text-[clamp(1.6rem,3.2vw,2.1rem)]">Catalogue by therapeutic category</h2>
            <p className="lede mt-3">
              Categories are maintained by the administrator and update automatically as products are published.
            </p>

            {categories && categories.length > 0 ? (
              <ol className="mt-8 border-t border-line">
                {categories.map((category, index) => (
                  <li key={category.id} className="border-b border-line">
                    <Link
                      href={`/products?category=${category.id}`}
                      className="group flex items-baseline justify-between gap-6 py-4 transition-colors hover:text-accent"
                    >
                      <span className="flex items-baseline gap-5">
                        <span className="w-6 text-xs tabular-nums text-ink-soft">
                          {String(index + 1).padStart(2, "0")}
                        </span>
                        <span className="font-display text-[1.25rem] leading-tight">{category.name}</span>
                      </span>
                      <span className="flex items-center gap-4 text-sm text-ink-soft">
                        <span className="tabular-nums">
                          {category.product_count} {category.product_count === 1 ? "product" : "products"}
                        </span>
                        <ArrowRight
                          className="h-4 w-4 text-accent transition-transform group-hover:translate-x-1"
                          aria-hidden
                        />
                      </span>
                    </Link>
                  </li>
                ))}
              </ol>
            ) : (
              <p className="mt-6 border border-dashed border-line p-6 text-sm text-ink-soft">
                Categories will appear here once the administrator publishes products.
              </p>
            )}
          </div>
        </div>
      </section>

      {/* Featured formulations */}
      <section aria-labelledby="featured-heading" className="border-b border-line bg-paper-2/50">
        <div className="container-x row-editorial">
          <div>
            <h2 id="featured-heading" className="eyebrow">
              {featured && featured.length > 0 ? "Featured" : "Recently published"}
            </h2>
          </div>
          <div>
            <div className="flex flex-wrap items-end justify-between gap-4">
              <div>
                <h2 className="text-[clamp(1.6rem,3.2vw,2.1rem)]">Formulations in the catalogue</h2>
                <p className="lede mt-3">
                  Each entry lists the composition, strength, formulation and packing recorded by the administrator.
                </p>
              </div>
              <Link href="/products" className="btn btn-ghost -ml-3">
                All products <ArrowRight className="h-4 w-4" aria-hidden />
              </Link>
            </div>

            {shown.length > 0 ? (
              <div className="mt-8 grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
                {shown.map((product) => (
                  <ProductCard key={product.id} product={product} />
                ))}
              </div>
            ) : (
              <div className="mt-8 border border-dashed border-line p-8">
                <p className="font-display text-xl">The catalogue is being prepared.</p>
                <p className="mt-2 max-w-prose text-sm text-ink-soft">
                  Products appear here as soon as they are published from the administrator dashboard. In the
                  meantime, send us a general enquiry and we will respond with what is available.
                </p>
                <Link href="/contact" className="btn btn-primary mt-5">
                  Send an enquiry
                </Link>
              </div>
            )}
          </div>
        </div>
      </section>

      {/* How an enquiry works */}
      <section aria-labelledby="process-heading" className="border-b border-line">
        <div className="container-x row-editorial">
          <div>
            <h2 id="process-heading" className="eyebrow">
              How it works
            </h2>
          </div>
          <div>
            <h2 className="text-[clamp(1.6rem,3.2vw,2.1rem)]">Three steps, one working day</h2>
            <ol className="mt-8 grid gap-px border border-line bg-line md:grid-cols-3">
              {STEPS.map((step, index) => (
                <li key={step.title} className="bg-paper p-6">
                  <span className="flex h-8 w-8 items-center justify-center border border-accent/30 bg-accent-tint text-sm font-medium tabular-nums text-accent-deep">
                    {index + 1}
                  </span>
                  <h3 className="mt-4 text-[1.0625rem]">{step.title}</h3>
                  <p className="mt-2 text-sm leading-relaxed text-ink-soft">{step.body}</p>
                </li>
              ))}
            </ol>

            <div className="mt-6 flex flex-wrap items-center gap-x-6 gap-y-2 text-sm text-ink-soft">
              <span className="inline-flex items-center gap-2">
                <Check className="h-4 w-4 text-accent" aria-hidden /> No registration
              </span>
              <span className="inline-flex items-center gap-2">
                <Check className="h-4 w-4 text-accent" aria-hidden /> No online payment
              </span>
              <span className="inline-flex items-center gap-2">
                <FileText className="h-4 w-4 text-accent" aria-hidden /> Reference number for every enquiry
              </span>
            </div>
          </div>
        </div>
      </section>

      {/* Company record */}
      <section aria-labelledby="company-heading" className="border-b border-line">
        <div className="container-x row-editorial">
          <div>
            <h2 id="company-heading" className="eyebrow">
              Company record
            </h2>
          </div>
          <div>
            <h2 className="text-[clamp(1.6rem,3.2vw,2.1rem)]">Registered details</h2>
            <p className="lede mt-3">
              These details come from the company GST registration and are the same on the footer of every page.
            </p>
            <dl className="mt-8 max-w-2xl">
              <div className="flex flex-col gap-1 border-t border-line py-3.5 sm:flex-row sm:gap-6">
                <dt className="w-56 shrink-0 text-sm text-ink-soft">Legal name</dt>
                <dd className="text-[0.9375rem]">{site.legal_name}</dd>
              </div>
              <div className="flex flex-col gap-1 border-t border-line py-3.5 sm:flex-row sm:gap-6">
                <dt className="w-56 shrink-0 text-sm text-ink-soft">GSTIN</dt>
                <dd className="tabular-nums text-[0.9375rem]">{site.gstin}</dd>
              </div>
              <div className="flex flex-col gap-1 border-t border-line py-3.5 sm:flex-row sm:gap-6">
                <dt className="w-56 shrink-0 text-sm text-ink-soft">Registered office</dt>
                <dd className="text-[0.9375rem]">
                  {address.map((line) => (
                    <span key={line} className="block">
                      {line}
                    </span>
                  ))}
                </dd>
              </div>
              <div className="flex flex-col gap-1 border-y border-line py-3.5 sm:flex-row sm:gap-6">
                <dt className="w-56 shrink-0 text-sm text-ink-soft">Contact</dt>
                <dd className="text-[0.9375rem]">
                  {site.phone || site.email ? (
                    <span className="flex flex-wrap gap-x-4 gap-y-1">
                      {site.phone ? <a href={`tel:${site.phone.replace(/\s/g, "")}`}>{site.phone}</a> : null}
                      {site.email ? <a href={mailto(site.email)}>{site.email}</a> : null}
                    </span>
                  ) : (
                    <span className="text-ink-soft">
                      Telephone and email are published from the administrator settings — use the enquiry form
                      until they are added.
                    </span>
                  )}
                </dd>
              </div>
            </dl>
          </div>
        </div>
      </section>

      {/* Enquiry band */}
      <section className="bg-ink text-white">
        <div className="container-x grid gap-6 py-14 md:grid-cols-[1.2fr_0.8fr] md:items-center">
          <div>
            <h2 className="font-display text-[clamp(1.6rem,3.4vw,2.2rem)] text-white">
              Looking for a specific formulation?
            </h2>
            <p className="mt-3 max-w-xl text-[0.9375rem] leading-relaxed text-white/70">
              Send the product name, the packing you need and your city. Enquiries are stored in the Sanzira
              dashboard with a reference number, so nothing is lost.
            </p>
          </div>
          <div className="flex flex-wrap gap-3 md:justify-end">
            <Link href="/contact" className="btn bg-white text-ink hover:bg-white/90">
              Send an enquiry
            </Link>
            {site.phone ? (
              <a href={`tel:${site.phone.replace(/\s/g, "")}`} className="btn border-white/30 text-white hover:border-white">
                <Phone className="h-4 w-4" aria-hidden /> Call us
              </a>
            ) : (
              <Link href="/contact" className="btn border border-white/30 text-white hover:border-white">
                Contact details
              </Link>
            )}
          </div>
        </div>
      </section>
    </>
  );
}
