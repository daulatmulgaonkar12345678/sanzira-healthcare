"use client";

import { useMemo, useRef, useState } from "react";
import { useRouter } from "next/navigation";
import Link from "next/link";
import { ImagePlus, Loader2, Plus, Star, Trash2, UploadCloud, X } from "lucide-react";
import type { Category, Product } from "@/lib/types";
import { cn } from "@/lib/utils";

type FieldErrors = Record<string, string>;

type FormState = {
  name: string;
  sku: string;
  brand: string;
  manufacturer: string;
  category_id: string;
  product_type: string;
  composition: string;
  strength: string;
  formulation: string;
  short_description: string;
  description: string;
  pack_size: string;
  price: string;
  show_price: boolean;
  images: string[];
  custom_fields: { label: string; value: string }[];
  publication_status: "DRAFT" | "PUBLISHED" | "ARCHIVED";
  is_featured: boolean;
  prescription_required: boolean;
  schedule_class: string;
  compliance_status: string;
  slug: string;
  seo_title: string;
  seo_description: string;
};

function toForm(product?: Product | null): FormState {
  return {
    name: product?.name ?? "",
    sku: product?.sku ?? "",
    brand: product?.brand ?? "",
    manufacturer: product?.manufacturer ?? "",
    category_id: product?.category_id ?? "",
    product_type: product?.product_type ?? "",
    composition: product?.composition ?? "",
    strength: product?.strength ?? "",
    formulation: product?.formulation ?? "",
    short_description: product?.short_description ?? "",
    description: product?.description ?? "",
    pack_size: product?.pack_size ?? "",
    price: product?.price != null ? String(product.price) : "",
    show_price: product?.show_price ?? false,
    images: product?.images ?? [],
    custom_fields: product?.custom_fields ?? [],
    publication_status: product?.publication_status ?? "DRAFT",
    is_featured: product?.is_featured ?? false,
    prescription_required: product?.prescription_required ?? false,
    schedule_class: product?.schedule_class ?? "NONE",
    compliance_status: product?.compliance_status ?? "PENDING",
    slug: product?.slug ?? "",
    seo_title: "",
    seo_description: "",
  };
}

const Field = ({
  label,
  htmlFor,
  hint,
  error,
  required,
  children,
}: {
  label: string;
  htmlFor: string;
  hint?: string;
  error?: string;
  required?: boolean;
  children: React.ReactNode;
}) => (
  <div>
    <label className="label" htmlFor={htmlFor}>
      {label} {required ? <span className="text-danger">*</span> : null}
    </label>
    {children}
    {hint && !error ? <p className="mt-1 text-xs text-ink-soft">{hint}</p> : null}
    {error ? <p className="mt-1 text-xs text-danger">{error}</p> : null}
  </div>
);

export function ProductForm({
  product,
  categories,
}: {
  product?: Product | null;
  categories: Category[];
}) {
  const router = useRouter();
  const [form, setForm] = useState<FormState>(toForm(product));
  const [errors, setErrors] = useState<FieldErrors>({});
  const [message, setMessage] = useState("");
  const [saving, setSaving] = useState<"save" | "publish" | null>(null);
  const [uploading, setUploading] = useState(false);
  const fileInput = useRef<HTMLInputElement>(null);

  const isEdit = Boolean(product?.id);
  const set = <K extends keyof FormState>(key: K, value: FormState[K]) =>
    setForm((current) => ({ ...current, [key]: value }));

  const previewTitle = useMemo(
    () => form.seo_title || `${form.name || "Product name"} | Sanzira Healthcare`,
    [form.name, form.seo_title],
  );
  const previewSlug = useMemo(
    () =>
      (form.slug || form.name || "product-name")
        .toLowerCase()
        .normalize("NFKD")
        .replace(/[^a-z0-9\s-]/g, "")
        .trim()
        .replace(/\s+/g, "-"),
    [form.name, form.slug],
  );

  async function uploadFiles(files: FileList | null) {
    if (!files || files.length === 0) return;
    setUploading(true);
    setMessage("");
    const uploaded: string[] = [];
    for (const file of Array.from(files)) {
      const body = new FormData();
      body.append("file", file);
      try {
        const res = await fetch("/api/admin/uploads", { method: "POST", body });
        const data = await res.json().catch(() => ({}));
        if (res.ok && data.url) uploaded.push(data.url);
        else setMessage(data.detail || `Upload failed for ${file.name}.`);
      } catch {
        setMessage("Upload failed. Check the network connection.");
      }
    }
    if (uploaded.length) setForm((current) => ({ ...current, images: [...current.images, ...uploaded] }));
    setUploading(false);
    if (fileInput.current) fileInput.current.value = "";
  }

  function buildPayload(status: FormState["publication_status"]) {
    return {
      name: form.name,
      sku: form.sku,
      brand: form.brand,
      manufacturer: form.manufacturer,
      category_id: form.category_id || null,
      product_type: form.product_type,
      composition: form.composition,
      strength: form.strength,
      formulation: form.formulation,
      short_description: form.short_description,
      description: form.description,
      pack_size: form.pack_size,
      price: form.price === "" ? null : Number(form.price),
      show_price: form.show_price,
      images: form.images,
      custom_fields: form.custom_fields.filter((field) => field.label.trim() && field.value.trim()),
      publication_status: status,
      is_featured: form.is_featured,
      prescription_required: form.prescription_required,
      schedule_class: form.schedule_class,
      compliance_status: form.compliance_status,
      ...(form.slug ? { slug: form.slug } : {}),
      ...(form.seo_title ? { seo_title: form.seo_title } : {}),
      ...(form.seo_description ? { seo_description: form.seo_description } : {}),
    };
  }

  async function submit(status: FormState["publication_status"]) {
    setSaving(status === "PUBLISHED" ? "publish" : "save");
    setErrors({});
    setMessage("");
    const payload = buildPayload(status);

    try {
      const res = await fetch(isEdit ? `/api/admin/products/${product!.id}` : "/api/admin/products", {
        method: isEdit ? "PATCH" : "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      const body = await res.json().catch(() => ({}));
      if (res.ok) {
        router.push(`/admin/products/${body.id}?saved=1`);
        router.refresh();
        return;
      }
      if (body.fields) setErrors(body.fields as FieldErrors);
      setMessage(body.detail || "The product could not be saved.");
    } catch {
      setMessage("Network error. Please try again.");
    }
    setSaving(null);
  }

  return (
    <form
      className="space-y-6"
      onSubmit={(event) => {
        event.preventDefault();
        submit(form.publication_status);
      }}
    >
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <p className="eyebrow">{isEdit ? "Edit product" : "New product"}</p>
          <h1 className="mt-1 text-[1.75rem]">{isEdit ? product!.name : "Add a product"}</h1>
          <p className="mt-1 text-sm text-ink-soft">
            SEO title, description, slug and sitemap entry are generated automatically from these fields.
          </p>
        </div>
        <div className="flex flex-wrap gap-2">
          <Link href="/admin/products" className="btn btn-outline">
            Cancel
          </Link>
          <button type="submit" className="btn btn-outline" disabled={saving !== null}>
            {saving === "save" ? <Loader2 className="h-4 w-4 animate-spin" aria-hidden /> : null}
            Save draft
          </button>
          <button
            type="button"
            className="btn btn-primary"
            disabled={saving !== null}
            onClick={() => submit("PUBLISHED")}
          >
            {saving === "publish" ? <Loader2 className="h-4 w-4 animate-spin" aria-hidden /> : null}
            Save &amp; publish
          </button>
        </div>
      </div>

      {message && (
        <p role="alert" className="border border-danger/30 bg-danger/5 p-3 text-sm text-danger">
          {message}
          {errors.form ? ` ${errors.form}` : ""}
        </p>
      )}

      <div className="grid gap-6 xl:grid-cols-[1.55fr_0.85fr]">
        <div className="space-y-6">
          <section className="border border-line bg-paper p-5">
            <h2 className="text-[1.0625rem]">Product identity</h2>
            <div className="mt-4 grid gap-4 sm:grid-cols-2">
              <Field label="Product name" htmlFor="name" required error={errors.name}>
                <input
                  id="name"
                  className="field"
                  value={form.name}
                  onChange={(event) => set("name", event.target.value)}
                  aria-invalid={Boolean(errors.name)}
                  placeholder="e.g. Sanzira Paracetamol 500"
                />
              </Field>
              <Field
                label="Product code / SKU"
                htmlFor="sku"
                required
                error={errors.sku}
                hint="Letters, numbers, hyphen, underscore or slash."
              >
                <input
                  id="sku"
                  className="field"
                  value={form.sku}
                  onChange={(event) => set("sku", event.target.value.toUpperCase())}
                  aria-invalid={Boolean(errors.sku)}
                  placeholder="SZ-0001"
                />
              </Field>
              <Field label="Brand" htmlFor="brand" error={errors.brand}>
                <input
                  id="brand"
                  className="field"
                  value={form.brand}
                  onChange={(event) => set("brand", event.target.value)}
                />
              </Field>
              <Field
                label="Manufacturer"
                htmlFor="manufacturer"
                error={errors.manufacturer}
                hint="Only where verified."
              >
                <input
                  id="manufacturer"
                  className="field"
                  value={form.manufacturer}
                  onChange={(event) => set("manufacturer", event.target.value)}
                />
              </Field>
              <Field label="Category" htmlFor="category_id" error={errors.category_id}>
                <select
                  id="category_id"
                  className="field"
                  value={form.category_id}
                  onChange={(event) => set("category_id", event.target.value)}
                >
                  <option value="">No category</option>
                  {categories.map((category) => (
                    <option key={category.id} value={category.id}>
                      {category.name}
                    </option>
                  ))}
                </select>
              </Field>
              <Field label="Product type" htmlFor="product_type" error={errors.product_type}>
                <input
                  id="product_type"
                  className="field"
                  value={form.product_type}
                  onChange={(event) => set("product_type", event.target.value)}
                  placeholder="Tablet, Syrup, Injection, Ointment…"
                />
              </Field>
            </div>
          </section>

          <section className="border border-line bg-paper p-5">
            <h2 className="text-[1.0625rem]">Formulation</h2>
            <div className="mt-4 grid gap-4 sm:grid-cols-2">
              <Field label="Composition" htmlFor="composition" error={errors.composition}>
                <input
                  id="composition"
                  className="field"
                  value={form.composition}
                  onChange={(event) => set("composition", event.target.value)}
                  placeholder="Paracetamol 500 mg"
                />
              </Field>
              <Field label="Strength" htmlFor="strength" error={errors.strength}>
                <input
                  id="strength"
                  className="field"
                  value={form.strength}
                  onChange={(event) => set("strength", event.target.value)}
                  placeholder="500 mg"
                />
              </Field>
              <Field label="Formulation" htmlFor="formulation" error={errors.formulation}>
                <input
                  id="formulation"
                  className="field"
                  value={form.formulation}
                  onChange={(event) => set("formulation", event.target.value)}
                  placeholder="Tablet"
                />
              </Field>
              <Field label="Pack size" htmlFor="pack_size" error={errors.pack_size}>
                <input
                  id="pack_size"
                  className="field"
                  value={form.pack_size}
                  onChange={(event) => set("pack_size", event.target.value)}
                  placeholder="10 x 10 Tablets"
                />
              </Field>
            </div>
          </section>

          <section className="border border-line bg-paper p-5">
            <h2 className="text-[1.0625rem]">Descriptions</h2>
            <p className="mt-1 text-xs text-ink-soft">
              Factual, verified text only. Do not enter therapeutic claims, approvals or certifications that the
              company cannot support.
            </p>
            <div className="mt-4 space-y-4">
              <Field
                label="Short description"
                htmlFor="short_description"
                error={errors.short_description}
                hint="Up to 300 characters. Used in listings and to build the meta description."
              >
                <textarea
                  id="short_description"
                  className="field min-h-[70px]"
                  maxLength={300}
                  value={form.short_description}
                  onChange={(event) => set("short_description", event.target.value)}
                />
              </Field>
              <Field label="Full description" htmlFor="description" error={errors.description}>
                <textarea
                  id="description"
                  className="field min-h-[160px]"
                  maxLength={6000}
                  value={form.description}
                  onChange={(event) => set("description", event.target.value)}
                  placeholder="Verified product description. Separate paragraphs with a blank line."
                />
              </Field>
            </div>
          </section>

          {/* Dynamic custom fields */}
          <section className="border border-line bg-paper p-5">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div>
                <h2 className="text-[1.0625rem]">Additional product fields</h2>
                <p className="mt-1 text-xs text-ink-soft">
                  Any label and value you add appears automatically on the public product page and in structured
                  data. Different products can have different fields.
                </p>
              </div>
              <button
                type="button"
                className="btn btn-outline"
                onClick={() =>
                  setForm((current) => ({
                    ...current,
                    custom_fields: [...current.custom_fields, { label: "", value: "" }],
                  }))
                }
              >
                <Plus className="h-4 w-4" aria-hidden /> Add custom field
              </button>
            </div>

            {form.custom_fields.length === 0 ? (
              <p className="mt-4 border border-dashed border-line p-4 text-sm text-ink-soft">
                No custom fields. Examples: Shelf life — 24 months; Storage — store below 25°C; Flavour — orange.
              </p>
            ) : (
              <ul className="mt-4 space-y-3">
                {form.custom_fields.map((field, index) => (
                  <li key={index} className="grid gap-3 sm:grid-cols-[1fr_1.4fr_auto] sm:items-start">
                    <div>
                      <label className="label" htmlFor={`cf-label-${index}`}>
                        Field name
                      </label>
                      <input
                        id={`cf-label-${index}`}
                        className="field"
                        value={field.label}
                        placeholder="Shelf life"
                        onChange={(event) =>
                          setForm((current) => {
                            const next = [...current.custom_fields];
                            next[index] = { ...next[index], label: event.target.value };
                            return { ...current, custom_fields: next };
                          })
                        }
                        aria-invalid={Boolean(errors[`custom_fields.${index}.label`])}
                      />
                      {errors[`custom_fields.${index}.label`] ? (
                        <p className="mt-1 text-xs text-danger">{errors[`custom_fields.${index}.label`]}</p>
                      ) : null}
                    </div>
                    <div>
                      <label className="label" htmlFor={`cf-value-${index}`}>
                        Value
                      </label>
                      <input
                        id={`cf-value-${index}`}
                        className="field"
                        value={field.value}
                        placeholder="24 months"
                        onChange={(event) =>
                          setForm((current) => {
                            const next = [...current.custom_fields];
                            next[index] = { ...next[index], value: event.target.value };
                            return { ...current, custom_fields: next };
                          })
                        }
                        aria-invalid={Boolean(errors[`custom_fields.${index}.value`])}
                      />
                      {errors[`custom_fields.${index}.value`] ? (
                        <p className="mt-1 text-xs text-danger">{errors[`custom_fields.${index}.value`]}</p>
                      ) : null}
                    </div>
                    <button
                      type="button"
                      className="mt-6 inline-flex h-10 w-10 items-center justify-center border border-line text-ink-soft hover:border-danger hover:text-danger"
                      aria-label={`Remove field ${field.label || index + 1}`}
                      onClick={() =>
                        setForm((current) => ({
                          ...current,
                          custom_fields: current.custom_fields.filter((_, i) => i !== index),
                        }))
                      }
                    >
                      <Trash2 className="h-4 w-4" aria-hidden />
                    </button>
                  </li>
                ))}
              </ul>
            )}
            {errors.custom_fields ? <p className="mt-2 text-xs text-danger">{errors.custom_fields}</p> : null}
          </section>

          <section className="border border-line bg-paper p-5">
            <h2 className="text-[1.0625rem]">Images</h2>
            <p className="mt-1 text-xs text-ink-soft">
              JPEG, PNG, WebP or AVIF up to 6&nbsp;MB. The first image is the primary image and the Open Graph
              image.
            </p>

            <div className="mt-4 flex flex-wrap gap-3">
              <button
                type="button"
                className="btn btn-outline"
                onClick={() => fileInput.current?.click()}
                disabled={uploading}
              >
                {uploading ? (
                  <Loader2 className="h-4 w-4 animate-spin" aria-hidden />
                ) : (
                  <UploadCloud className="h-4 w-4" aria-hidden />
                )}
                {uploading ? "Uploading…" : "Upload images"}
              </button>
              <input
                ref={fileInput}
                type="file"
                accept="image/jpeg,image/png,image/webp,image/avif"
                multiple
                className="hidden"
                onChange={(event) => uploadFiles(event.target.files)}
              />
            </div>

            {form.images.length > 0 ? (
              <ul className="mt-4 grid grid-cols-2 gap-3 sm:grid-cols-4">
                {form.images.map((image, index) => (
                  <li key={image} className="group relative border border-line">
                    {/* eslint-disable-next-line @next/next/no-img-element */}
                    <img src={image} alt="" className="aspect-square w-full object-cover" />
                    <div className="absolute inset-x-0 bottom-0 flex items-center justify-between gap-1 bg-ink/70 px-1.5 py-1">
                      <button
                        type="button"
                        className={cn(
                          "inline-flex items-center gap-1 text-[0.625rem] uppercase tracking-wide",
                          index === 0 ? "text-white" : "text-white/70 hover:text-white",
                        )}
                        onClick={() =>
                          setForm((current) => {
                            const next = [...current.images];
                            const [picked] = next.splice(index, 1);
                            return { ...current, images: [picked, ...next] };
                          })
                        }
                      >
                        <Star className={cn("h-3 w-3", index === 0 && "fill-current")} aria-hidden />
                        {index === 0 ? "Primary" : "Make primary"}
                      </button>
                      <button
                        type="button"
                        aria-label="Remove image"
                        className="text-white/70 hover:text-white"
                        onClick={() =>
                          setForm((current) => ({
                            ...current,
                            images: current.images.filter((_, i) => i !== index),
                          }))
                        }
                      >
                        <X className="h-3.5 w-3.5" aria-hidden />
                      </button>
                    </div>
                  </li>
                ))}
              </ul>
            ) : (
              <p className="mt-4 flex items-center gap-2 border border-dashed border-line p-4 text-sm text-ink-soft">
                <ImagePlus className="h-4 w-4" aria-hidden /> No images yet. A placeholder is shown on the public
                page until an image is uploaded.
              </p>
            )}
            {errors.images ? <p className="mt-2 text-xs text-danger">{errors.images}</p> : null}
          </section>
        </div>

        {/* Right column: publishing and SEO */}
        <div className="space-y-6">
          <section className="border border-line bg-paper p-5">
            <h2 className="text-[1.0625rem]">Publishing</h2>
            <div className="mt-4 space-y-4">
              <Field label="Status" htmlFor="publication_status" error={errors.publication_status}>
                <select
                  id="publication_status"
                  className="field"
                  value={form.publication_status}
                  onChange={(event) => set("publication_status", event.target.value as FormState["publication_status"])}
                >
                  <option value="DRAFT">Draft — not public, not indexed</option>
                  <option value="PUBLISHED">Published — public and in the sitemap</option>
                  <option value="ARCHIVED">Archived — removed from the catalogue</option>
                </select>
              </Field>

              <label className="flex items-start gap-2.5 text-sm">
                <input
                  type="checkbox"
                  checked={form.is_featured}
                  onChange={(event) => set("is_featured", event.target.checked)}
                  className="mt-1 h-4 w-4 accent-[#0E7A5F]"
                />
                <span>
                  Featured product
                  <span className="block text-xs text-ink-soft">Shown in the featured section on the homepage.</span>
                </span>
              </label>

              <div className="grid grid-cols-2 gap-3">
                <Field label="Price" htmlFor="price" error={errors.price}>
                  <input
                    id="price"
                    className="field"
                    inputMode="decimal"
                    value={form.price}
                    onChange={(event) => set("price", event.target.value)}
                    placeholder="Optional"
                  />
                </Field>
                <div className="flex items-end pb-2">
                  <label className="flex items-center gap-2 text-sm">
                    <input
                      type="checkbox"
                      checked={form.show_price}
                      onChange={(event) => set("show_price", event.target.checked)}
                      className="h-4 w-4 accent-[#0E7A5F]"
                    />
                    Show price publicly
                  </label>
                </div>
              </div>
            </div>
          </section>

          <section className="border border-line bg-paper p-5">
            <h2 className="text-[1.0625rem]">Regulatory classification</h2>
            <p className="mt-1 text-xs text-ink-soft">
              Regulated products stay unpublished until compliance review is marked approved.
            </p>
            <div className="mt-4 space-y-4">
              <label className="flex items-start gap-2.5 text-sm">
                <input
                  type="checkbox"
                  checked={form.prescription_required}
                  onChange={(event) => set("prescription_required", event.target.checked)}
                  className="mt-1 h-4 w-4 accent-[#0E7A5F]"
                />
                <span>
                  Prescription required
                  <span className="block text-xs text-ink-soft">Shown as an Rx notice on the product page.</span>
                </span>
              </label>
              <Field label="Schedule classification" htmlFor="schedule_class">
                <select
                  id="schedule_class"
                  className="field"
                  value={form.schedule_class}
                  onChange={(event) => set("schedule_class", event.target.value)}
                >
                  <option value="NONE">Not classified</option>
                  <option value="OTC">OTC (over the counter)</option>
                  <option value="H">Schedule H</option>
                  <option value="H1">Schedule H1</option>
                  <option value="X">Schedule X</option>
                </select>
              </Field>
              <Field label="Compliance review" htmlFor="compliance_status">
                <select
                  id="compliance_status"
                  className="field"
                  value={form.compliance_status}
                  onChange={(event) => set("compliance_status", event.target.value)}
                >
                  <option value="PENDING">Pending review</option>
                  <option value="APPROVED">Approved for publication</option>
                  <option value="HOLD">On hold — do not publish</option>
                </select>
              </Field>
            </div>
          </section>

          <section className="border border-line bg-paper p-5">
            <h2 className="text-[1.0625rem]">SEO (automatic)</h2>
            <div className="mt-3 border border-line bg-paper-2/60 p-3">
              <p className="break-all text-[0.6875rem] text-[#3c4043]">
                sanzirahealthcare.com › products › {previewSlug}
              </p>
              <p className="mt-1 text-[0.9375rem] leading-snug text-[#1a0dab]">{previewTitle}</p>
              <p className="mt-0.5 line-clamp-2 text-xs text-[#4d5156]">
                {form.seo_description || `${form.name || "This product"} by Sanzira Healthcare — verified product information, specifications and an enquiry form.`}
              </p>
            </div>

            <div className="mt-4 space-y-4">
              <Field
                label="URL slug"
                htmlFor="slug"
                hint="Leave empty to generate from the product name. Changing it creates a permanent redirect from the old URL."
                error={errors.slug}
              >
                <input
                  id="slug"
                  className="field"
                  value={form.slug}
                  placeholder={previewSlug}
                  onChange={(event) => set("slug", event.target.value)}
                  onBlur={(event) => set("slug", event.target.value.toLowerCase().replace(/\s+/g, "-"))}
                />
              </Field>
              <Field
                label="SEO title override"
                htmlFor="seo_title"
                hint="Optional. Generated automatically when empty."
              >
                <input
                  id="seo_title"
                  className="field"
                  maxLength={90}
                  value={form.seo_title}
                  onChange={(event) => set("seo_title", event.target.value)}
                />
              </Field>
              <Field
                label="Meta description override"
                htmlFor="seo_description"
                hint="Optional. Generated automatically when empty."
              >
                <textarea
                  id="seo_description"
                  className="field min-h-[80px]"
                  maxLength={200}
                  value={form.seo_description}
                  onChange={(event) => set("seo_description", event.target.value)}
                />
              </Field>
            </div>

            {isEdit && product?.seo ? (
              <dl className="mt-4 space-y-2 border-t border-line pt-3 text-xs">
                <div>
                  <dt className="text-ink-soft">Live title</dt>
                  <dd className="mt-0.5 break-words">{product.seo.title}</dd>
                </div>
                <div>
                  <dt className="text-ink-soft">Canonical</dt>
                  <dd className="mt-0.5 break-all tabular-nums">{product.seo.canonical_url}</dd>
                </div>
                <div>
                  <dt className="text-ink-soft">Robots</dt>
                  <dd className="mt-0.5 tabular-nums">{product.seo.robots}</dd>
                </div>
              </dl>
            ) : null}
          </section>
        </div>
      </div>
    </form>
  );
}
