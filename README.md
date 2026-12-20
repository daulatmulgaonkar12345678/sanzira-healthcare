# SANZIRA HEALTHCARE PRIVATE LIMITED — website and administration

A pharmaceutical product-information and enquiry website. The public can browse and search the
catalogue and submit enquiries without registering. One administrator manages products, categories,
enquiries and site content, and every product's SEO is generated automatically from its own data.

There is no customer account, no seller account, no cart and no checkout anywhere in this codebase.

```
frontend/   Next.js 15 (App Router, TypeScript, Tailwind, shadcn-style components)
backend/    FastAPI + Pydantic + MongoDB (pymongo)
```

## 1. What exists

**Public website** — Home, Products, Product detail, About, Contact, Privacy Policy, Terms and
Conditions, Pharmaceutical Disclaimer, plus `sitemap.xml`, `robots.txt` and a branded 404.

**Administration** at `/admin` (sign in at `/admin/login`) — Dashboard, Products, Add product,
Categories, Enquiries, Website content, SEO overview, Settings, Log out.

**Automatic SEO** — on every product save the backend generates the slug, title, meta description,
canonical URL, Open Graph fields, robots directive and structured data from the product's own
fields. Published products appear in `/sitemap.xml`; drafts, archived and deleted products do not.
A slug change creates a permanent redirect from the old URL.

**Custom product fields** — the product editor has *Add custom field*: any label, any value, as many
as needed, different per product. They are stored as an array of `{label, value}` in MongoDB and
rendered on the public product page without any code change.

## 2. Run it locally

Requirements: Python 3.11+, Node 18+, and a MongoDB database (local `mongod` or an Atlas URI).

### Backend

```bash
cd backend
python -m venv .venv && . .venv/Scripts/activate     # Windows; use .venv/bin/activate on macOS/Linux
pip install -r requirements.txt
cp .env.example .env        # then edit .env — see section 3
python -m scripts.seed      # creates the single administrator account from .env
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

The API is at `http://127.0.0.1:8000`. Interactive docs: `/docs`.

### Frontend

```bash
cd frontend
npm install
# .env.local
#   API_URL=http://127.0.0.1:8000
#   NEXT_PUBLIC_SITE_URL=http://localhost:3000
#   SESSION_COOKIE=sanzira_admin
npm run dev
```

Open `http://localhost:3000` for the site and `http://localhost:3000/admin/login` for the dashboard.

The browser only ever talks to the Next.js origin; `/api/*` and `/media/*` are rewritten to the
backend, so the session cookie stays same-origin and `httpOnly`.

### Optional demo catalogue

```bash
cd backend && python -m scripts.seed_demo    # add three labelled demonstration products
cd backend && python -m scripts.seed_demo --remove   # delete them again
```

Creates three products whose SKUs start `SZ-DEMO-` and whose descriptions say they are demonstration
records, so the catalogue is not empty while you review the design. It refuses to run when products
already exist. **Remove them before going live** — they are sample data, not company product data.
The seed script is the only thing that ever writes demo data; the application itself creates none.

## 3. Environment variables

`backend/.env` (never commit it):

| Variable | Purpose |
| --- | --- |
| `APP_ENV` | `development` or `production` |
| `MONGO_URI` | MongoDB connection string (Atlas in production) |
| `MONGO_DB` | Database name, e.g. `sanzira` |
| `JWT_SECRET` | Long random string; rotating it signs every admin out |
| `ADMIN_EMAIL` / `ADMIN_PASSWORD` | Used only by `scripts/seed.py` to create/reset the admin |
| `SESSION_COOKIE` | Cookie name, default `sanzira_admin` |
| `SESSION_HOURS` | Session lifetime in hours |
| `COOKIE_SECURE` | `true` in production (HTTPS only) |
| `SITE_URL` | Public origin used for canonical URLs and the sitemap |
| `CORS_ORIGINS` | Comma-separated allowed frontend origins |
| `MEDIA_ROOT` | Dedicated upload folder (default `backend/media`; on Vercel it resolves to `/tmp/media`, and a path inside the read-only bundle is relocated there); pointing it at the project folder is refused |
| `MEDIA_URL` | URL path the uploads are served under, default `/media` |
| `CLOUDINARY_URL` | Switches image storage to Cloudinary — **required in production and on Vercel**, where uploads otherwise return HTTP 503 |
| `ALLOW_LOCAL_MEDIA_IN_PRODUCTION` | `true` only when a persistent disk is mounted and trusted; otherwise production uploads must use Cloudinary |
| `MAX_IMAGE_MB` | Upload size limit, default 6 |
| `REQUIRE_COMPLIANCE_APPROVAL` | `true` keeps regulated products unpublished until approved |
| `SMTP_HOST` / `SMTP_PORT` / `SMTP_USER` / `SMTP_PASSWORD` / `SMTP_FROM` / `ENQUIRY_NOTIFICATION_EMAIL` | Optional enquiry notification email |
| `ENQUIRY_RATE_LIMIT` / `ENQUIRY_RATE_WINDOW` | Enquiries allowed per IP per window (seconds) |
| `LOGIN_RATE_LIMIT` / `LOGIN_RATE_WINDOW` | Sign-in attempts allowed per IP per window |

`frontend/.env.local`: `API_URL`, `NEXT_PUBLIC_SITE_URL`, `SESSION_COOKIE`.

Data-maintenance scripts, all run from `backend/`:

| Command | Effect |
| --- | --- |
| `python -m scripts.seed` | Create the single administrator (or `--reset` the password) |
| `python -m scripts.seed_demo` | Add three clearly-labelled demonstration products |
| `python -m scripts.seed_demo --remove` | Delete the demonstration products and their categories |
| `python -m scripts.purge_test_data --dry-run` | List leftover demo/test records and unused uploads |
| `python -m scripts.purge_test_data` | Delete them, leaving real content untouched |
| `python -m scripts.verify_workflow` | Run the HTTP workflow verification |

Generate a production secret with `python -c "import secrets; print(secrets.token_urlsafe(48))"`.

## 4. Company details and content

The registered details from the GST record are seeded as defaults and shown in the footer, on the
Contact page and in the company information section:

```
SANZIRA HEALTHCARE PRIVATE LIMITED
GSTIN 27ABSCS5154K1ZM
Sr. No. 6/1A, Kedareshor Park, Khopadenagar Gujarniba,
Ambegaon BK, Haveli, Pune, Maharashtra 411046, India
```

Telephone, email, tagline and introduction are **empty until an administrator enters them** in
*Settings* and *Website content*. No contact number or email address has been invented.

The logo is a recreated SVG mark (lotus petals, heartbeat, navy and emerald) in
`frontend/components/logo.tsx` and `frontend/app/icon.svg`, drawn from the described brand. Replace
those two files with the official artwork when available — nothing else needs to change.

## 5. Automatic SEO — how it behaves

Save any product and the backend recomputes:

| Field | Source |
| --- | --- |
| slug | product name, uniquified, preserved on later edits |
| SEO title | product name + " \| Sanzira Healthcare" |
| Meta description | product name + short description/specs + enquiry call to action |
| Canonical | `SITE_URL/products/<slug>` |
| Open Graph | title, description, image (first product image, else `/og-default.png`) |
| robots | `index, follow` when published, `noindex, nofollow` otherwise |
| JSON-LD | Organization, WebSite, BreadcrumbList, and Product without invented offers or ratings |

The admin can override the title or description — remove the override and generation resumes.

*Published* → page returns 200, is indexable, appears in `sitemap.xml`, is linked from the catalogue.
*Unpublished, archived or deleted* → page returns 404, leaves the sitemap and public search.
*Slug changed* → old URL returns a permanent redirect to the new one.

No page invents certifications, approvals, efficacy claims, prices, ratings or stock availability.
Price is shown only when an administrator enters one and ticks "show price", and it is labelled as
information rather than a purchasable offer.

## 6. Google Search Console

1. Verify the production domain (DNS TXT record is simplest).
2. Submit `https://<your-domain>/sitemap.xml`.
3. After publishing a product, use *URL Inspection* on its new URL and request indexing.
4. Check *Index coverage* weekly; a new product page can take days or weeks to be crawled.
5. Validate structured data with the Rich Results Test after changing product templates.
6. Keep the self-referencing canonical intact — do not add query-string variants to internal links.

Submitting a sitemap does not guarantee indexing or ranking. Google crawls and decides
independently. Whether your production `robots.txt` is reachable is worth confirming once after the
first deploy, since it is generated by the frontend.

## 7. Tests

Three independent layers, each run against real servers and a real database — nothing is mocked.

```bash
# 1. Backend integration tests (101 tests) — needs a reachable MongoDB
cd backend && python -m pytest -q

# 2. HTTP workflow verification — needs the backend on :8000 and the frontend on :3000
cd backend && python -m scripts.verify_workflow

# 3. Browser end-to-end checks (123 checks) — needs both servers and Chrome/Edge
cd e2e && npm install          # once
cd e2e && node e2e/browser-check.mjs

# Build and type checks
cd frontend && npx tsc --noEmit
cd frontend && npx next build
```

The backend suite runs against a real database (not mocks) and covers: admin login and rejection of
bad credentials, authorization on every admin route, product CRUD, image upload validation, custom
fields appearing and disappearing on the public payload, unique slugs, generated SEO metadata and
canonicals, sitemap inclusion and removal, enquiry creation with product association, enquiry status
updates, CSV export, and rate limiting.

`scripts/verify_workflow.py` signs in, creates a category and a product with three custom fields,
uploads an image, publishes, reads the public page and its metadata, submits an enquiry, checks it
arrives as NEW, changes its status, unpublishes and confirms the sitemap and 404, then deletes
everything it made. It also proves anonymous callers are refused and that `/media/.env` is not served.

`e2e/browser-check.mjs` does the same workflow through a real Chrome — clicking *Add custom field*,
uploading through the hidden file input, changing the enquiry status in the dashboard — then checks
responsive layout at 1440/820/390 px on eight pages, the slug redirect, robots.txt, the sitemap,
CSV export and console errors. It creates its own records and removes them, so it needs no demo
data. Optional environment: `BASE_URL`, `API_URL`, `ADMIN_EMAIL`, `ADMIN_PASSWORD`, `CHROME_PATH`,
`SHOTS`, `KEEP_DATA=1`.

Notes when running the browser checks repeatedly: the public enquiry endpoint is rate limited per IP
(5 per 10 minutes by default), so restart the backend to reset the window, or raise
`ENQUIRY_RATE_LIMIT` locally. Screenshots land in `e2e/screenshots/`.

## 8. Deployment

**MongoDB Atlas** — create a cluster, a database user, and allow the backend host's IP. Use the SRV
connection string as `MONGO_URI`. Enable daily backups on the cluster.

**Backend (Render or AWS)** — build `pip install -r requirements.txt`, start
`uvicorn app.main:app --host 0.0.0.0 --port $PORT`. Set every variable from section 3 with
`APP_ENV=production`, `COOKIE_SECURE=true` and `SITE_URL` as the public HTTPS
origin. Run `python -m scripts.seed` once to create the administrator, then sign in and change the
password from *Settings*. For image uploads either attach a persistent disk and set `MEDIA_ROOT`, or
set `CLOUDINARY_URL` so uploads survive redeploys. Step-by-step instructions, backups, Search
Console and a post-deploy checklist are in [DEPLOYMENT.md](DEPLOYMENT.md).

**Frontend (Vercel)** — set `API_URL` to the backend's public HTTPS origin, `NEXT_PUBLIC_SITE_URL`
to the public site origin, and `SESSION_COOKIE` to the same cookie name. Deploy the `frontend`
directory. `/api/*` and `/media/*` are rewritten to `API_URL` from `next.config.js`, so the backend
must be publicly reachable over HTTPS.

**After the first deploy** — submit the sitemap, check a product page returns 200 and is indexable,
confirm `/admin` is not indexable, and delete the demo catalogue if you seeded it.

## 9. Security notes

- One administrator; no registration endpoint exists.
- Passwords are bcrypt-hashed; sessions are `httpOnly` SameSite=Lax JWT cookies with a token version
  that invalidates every session when the password changes.
- Every `/api/admin/*` route requires the session; unauthorised calls get 401.
- Enquiry and login endpoints are rate limited; enquiries carry a honeypot field.
- Uploads are limited by MIME type, extension and size, and stored under a generated name.
- Every product, category, settings and enquiry change is written to `audit_logs`.
- Cross-origin state-changing requests are rejected by a same-origin guard. The allow-list is
  built from `SITE_URL`, `CORS_ORIGINS`, the hostname the hosting platform assigned
  (`VERCEL_URL` / `VERCEL_PROJECT_PRODUCTION_URL`) and, outside production, the address the ASGI
  server is bound to. The `Host` and `X-Forwarded-Proto` headers are never trusted, because a
  caller controls both. Origins compare on scheme, host and port, with the port that each scheme
  implies by default (80 for http, 443 for https) treated as equivalent to its absence.

## 10. What is not done

- Contact telephone and email are blank until an administrator enters them.
- The logo is a recreated SVG, not the official artwork file.
- Enquiry notification email needs SMTP credentials; enquiries are saved regardless.
- No Search Console API integration — the SEO overview reads MongoDB, not Google's index.
- **Nothing is deployed.** There is no production URL and Google has not indexed any page, because
  no production site exists yet. Every SEO claim in this document describes how the code behaves,
  verified locally — not an observed Google result.

## 11. Verification status

Run in this workspace on the final code, against a real MongoDB and a real Chrome:

| Layer | Command | Result |
| --- | --- | --- |
| Backend integration | `cd backend && python -m pytest -q` | 101 passed |
| HTTP workflow | `cd backend && python -m scripts.verify_workflow` | 46/46 checks passed |
| Browser end-to-end | `cd e2e && node browser-check.mjs` | 123/123 checks passed |
| Production build | `cd frontend && npm run build` | 22 routes, compiled successfully |

Together they cover the whole workflow: administrator sign-in; a product created with several
custom fields and an uploaded image; publishing; the public page rendering the fields and image;
the generated title, description, canonical, Open Graph tags, JSON-LD and sitemap entry; a contact
and a product enquiry arriving as NEW and moving to CONTACTED; the slug redirect; unpublishing
removing the product from the sitemap and returning 404; anonymous callers refused on the admin
APIs; `.env`, source files and `/media/.env` unreachable over HTTP; no sideways scroll at 1440, 820
and 390 px. The database is left empty of demo and test records after the run.
