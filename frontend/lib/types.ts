export type CustomField = { label: string; value: string };

export type Seo = {
  title?: string;
  description?: string;
  canonical_url?: string;
  robots?: string;
  og_title?: string;
  og_description?: string;
  og_image?: string;
  og_type?: string;
  auto_generated?: boolean;
};

export type Product = {
  id: string;
  name: string;
  slug: string;
  sku: string;
  brand: string;
  manufacturer: string;
  category_id: string | null;
  category_name: string | null;
  product_type: string;
  composition: string;
  strength: string;
  formulation: string;
  short_description: string;
  description: string;
  images: string[];
  pack_size: string;
  price: number | null;
  show_price: boolean;
  currency: string;
  custom_fields: CustomField[];
  seo: Seo;
  publication_status: "DRAFT" | "PUBLISHED" | "ARCHIVED";
  is_featured: boolean;
  prescription_required: boolean;
  schedule_class: string;
  compliance_status: string;
  created_at?: string | null;
  updated_at?: string | null;
  published_at?: string | null;
  deleted_at?: string | null;
};

export type Category = {
  id: string;
  name: string;
  slug: string;
  description?: string;
  sort_order?: number;
  is_active?: boolean;
  product_count: number;
};

export type SiteSettings = {
  company_name: string;
  legal_name: string;
  gstin: string;
  phone: string;
  alt_phone: string;
  email: string;
  address_line1: string;
  address_line2: string;
  city: string;
  state: string;
  pincode: string;
  country: string;
  tagline: string;
  intro: string;
  business_hours: string;
  map_url: string;
  social_linkedin: string;
  enquiry_notification_email?: string;
};

export type ProductPage = Product & {
  jsonld: Record<string, unknown>;
  related: Product[];
};

export type Enquiry = {
  id: string;
  reference_number: string;
  customer_name: string;
  company_name: string;
  phone: string;
  email: string;
  subject: string;
  message: string;
  product_id: string | null;
  product_name: string | null;
  product_url: string | null;
  status: "NEW" | "CONTACTED" | "RESOLVED" | "ARCHIVED";
  admin_notes: string;
  source: string;
  created_at: string | null;
  updated_at: string | null;
};

export type Paged<T> = {
  items: T[];
  total: number;
  page: number;
  page_size: number;
  pages: number;
};

export type Stats = {
  total_products: number;
  published_products: number;
  draft_products: number;
  archived_products: number;
  featured_products: number;
  new_enquiries: number;
  total_enquiries: number;
  contacted_enquiries: number;
  resolved_enquiries: number;
  archived_enquiries: number;
  categories: number;
  recent_products: { id: string; name: string; sku: string; status: string; updated_at: string }[];
  recent_enquiries: {
    id: string;
    reference_number: string;
    customer_name: string;
    status: string;
    created_at: string;
  }[];
  seo_issues: { id: string; name: string; level: string; issue: string }[];
};

export type SeoIssue = { id: string; name: string; slug?: string; level: "error" | "warn"; issue: string };

export type SeoOverview = {
  site_url: string;
  sitemap_url: string;
  robots_url: string;
  published_products: number;
  with_canonical: number;
  with_meta_description: number;
  with_og_image: number;
  issues: SeoIssue[];
  slug_redirects: { old_slug: string; new_slug: string; created_at: string | null }[];
  last_audit: string;
};

export type AuditLog = {
  id: string;
  action: string;
  entity: string;
  entity_id: string;
  summary: string;
  admin: string;
  created_at: string | null;
};
