# Deploying SANZIRA Healthcare

Two services and one database:

```
Vercel          Next.js frontend (public site + /admin)   ──┐
                                                          ├─► MongoDB Atlas
Render          FastAPI backend (API + /media)           ──┘
```

`/api/*` and `/media/*` are rewritten by Next.js to the backend, so the browser only ever talks to
the site's own origin and the `httpOnly` session cookie stays same-origin.

Read section **12. What has and has not been verified** before you tell anyone this is live.

---

## 1. Before you start

| You need | Why |
| --- | --- |
| A MongoDB Atlas account | Production database |
| A Render account (or any host that runs a Docker-less Python service) | Backend |
| A Vercel account | Frontend |
| The domain, pointed where you want it | Canonical URLs, sitemap, Search Console |
| A long random `JWT_SECRET` | Signs every admin session |

Local prerequisites, for reference: Python 3.11+, Node 18+, MongoDB 6+.

Generate a secret:

```bash
python -c "import secrets; print(secrets.token_urlsafe(48))"
```

---

## 2. MongoDB Atlas

1. Create a project, then a **free M0 cluster** (upgrade to a paid tier once you have real traffic and
   want point-in-time recovery).
2. **Database Access → Add New Database User.** Use password authentication with a generated
   password. Give it `readWrite` on the `sanzira` database only — not `atlasAdmin`.
3. **Network Access → Add IP Address.** Add the backend host's outbound IP.
   - Render's outbound IPs are not static on every plan. If you cannot pin them, add
     `0.0.0.0/0` and keep the database user's password strong and rotated; Atlas still requires
     credentials, and port 27017 is only reachable with the user's name and password.
   - If you can pin the IP (Render dedicated IPs / a static-egress proxy), do that instead.
4. **Connect → Drivers**, copy the SRV string:

   ```
   mongodb+srv://<user>:<password>@<cluster>.mongodb.net/?retryWrites=true&w=majority
   ```

   Percent-encode characters in the password (`@` → `%40`, `#` → `%23`). The database name goes in
   `MONGO_DB`, not in the URI, so the app can create and index collections itself.

5. **Backups.** On M10+ enable *Cloud Backup* with daily snapshots and a retention window. On the free
   tier there is no automated backup: schedule `mongodump` yourself (section 8).
6. Keep the cluster in the region closest to your backend (e.g. `ap-south-1` Mumbai for an Indian
   audience, matching Pune).

The application creates its own indexes on start-up (`ensure_indexes()`), including the unique
`products.slug`, `products.sku`, `enquiries.reference_number`, `categories.slug`/`name`,
`admin_users.email` and `slug_redirects.old_slug`, plus a text index for catalogue search. Nothing
needs to be created by hand.

---

## 3. Backend on Render

**New → Web Service**, connect the repository, set:

| Setting | Value |
| --- | --- |
| Root directory | `backend` |
| Runtime | Python 3.12 |
| Build command | `pip install -r requirements.txt` |
| Start command | `uvicorn app.main:app --host 0.0.0.0 --port $PORT` |
| Health check path | `/api/health` |

Environment variables (Render → Environment):

```
APP_ENV=production
MONGO_URI=mongodb+srv://...
MONGO_DB=sanzira
JWT_SECRET=<48+ random characters>
SESSION_HOURS=12
SESSION_COOKIE=sanzira_admin
COOKIE_SECURE=true
SITE_URL=https://sanzirahealthcare.com
CORS_ORIGINS=https://sanzirahealthcare.com,https://www.sanzirahealthcare.com
MEDIA_URL=/media
MAX_IMAGE_MB=6
REQUIRE_COMPLIANCE_APPROVAL=true
ENQUIRY_RATE_LIMIT=5
ENQUIRY_RATE_WINDOW=600
LOGIN_RATE_LIMIT=8
LOGIN_RATE_WINDOW=300
```

`ADMIN_EMAIL` and `ADMIN_PASSWORD` are only read by the seed script. Set them for the one-off seed
run, then **delete them from the service** — the running API never uses them, and leaving the
bootstrap password in the dashboard keeps a known password next to the app.

Notes that matter:

- **`SITE_URL` must be the public HTTPS origin, with no trailing slash.** It is the base of every
  canonical URL and every sitemap entry. Set it wrong and Google indexes the wrong host.
- **`COOKIE_SECURE=true` in production.** Without it the session cookie is also sent over plain
  HTTP; with it, sign-in only works over HTTPS (which is what you want).
- **Images need somewhere to live.** Render's filesystem is ephemeral. Choose one:
  - *Cloudinary* (recommended): set `CLOUDINARY_URL=cloudinary://<api_key>:<api_secret>@<cloud_name>`.
    Uploads go to Cloudinary and `og:image` points at the returned `secure_url`. Nothing to persist.
  - *Render persistent disk*: add a disk mounted at `/var/data`, then set
    `MEDIA_ROOT=/var/data/media`. The API refuses to start if `MEDIA_ROOT` is the project folder or
    contains `.env`, `app/`, `requirements.txt`, `scripts/` or `tests/` — that guard exists because
    pointing it at the code directory would publish your secrets over `/media/`.
- **Do not set `MEDIA_ROOT` to a relative path.** An empty or relative value falls back to
  `backend/media` on purpose.
- **Free instances sleep.** A sleeping instance means the first request after a pause is slow, and
  the next.js build-time fetches may time out. Use a paid instance for production, or keep it awake.

First deploy, once:

```bash
# Render → Shell (or run locally against the production MONGO_URI)
cd backend
python -m scripts.seed          # creates the single administrator
```

Then sign in at `https://<your-domain>/admin/login` and change the password from **Settings**.
Changing the password invalidates every existing session.

---

## 4. Frontend on Vercel

**Add New → Project**, import the repository, set **Root Directory** to `frontend`. Framework preset
Next.js. Build command `npm run build`, output is detected automatically.

Environment variables (Production **and** Preview):

```
API_URL=https://sanzira-api.onrender.com
NEXT_PUBLIC_SITE_URL=https://sanzirahealthcare.com
SESSION_COOKIE=sanzira_admin
```

- `API_URL` is the backend's public HTTPS origin, no trailing slash. `next.config.js` rewrites
  `/api/:path*` and `/media/:path*` to it.
- `NEXT_PUBLIC_SITE_URL` must be identical to the backend's `SITE_URL`. Next uses it for canonical
  links and the sitemap; a mismatch produces canonicals pointing at the wrong host.
- `SESSION_COOKIE` must match the backend's `SESSION_COOKIE`.

Add the domain under **Settings → Domains**. Pick one canonical host and redirect the other
(`www` ↔ apex) so the site is not indexed twice.

---

## 5. Environment variable reference

`backend/.env` in production:

| Variable | Example | Notes |
| --- | --- | --- |
| `APP_ENV` | `production` | Turns on production cookie behaviour |
| `MONGO_URI` | `mongodb+srv://…` | Atlas SRV string |
| `MONGO_DB` | `sanzira` | Database name |
| `JWT_SECRET` | 48+ random chars | Rotating it signs everyone out |
| `SESSION_HOURS` | `12` | Session lifetime |
| `SESSION_COOKIE` | `sanzira_admin` | Must match the frontend |
| `COOKIE_SECURE` | `true` | HTTPS-only cookie |
| `SITE_URL` | `https://sanzirahealthcare.com` | Canonical + sitemap base |
| `CORS_ORIGINS` | `https://sanzirahealthcare.com` | Comma separated, no spaces needed |
| `MEDIA_ROOT` | `/var/data/media` | Dedicated upload folder, or leave unset with Cloudinary |
| `MEDIA_URL` | `/media` | URL path prefix |
| `CLOUDINARY_URL` | `cloudinary://key:secret@cloud` | Optional; enables hosted images |
| `MAX_IMAGE_MB` | `6` | Upload limit |
| `REQUIRE_COMPLIANCE_APPROVAL` | `true` | Regulated products need approval before publishing |
| `ENQUIRY_RATE_LIMIT` / `_WINDOW` | `5` / `600` | Enquiries per IP per 10 minutes |
| `LOGIN_RATE_LIMIT` / `_WINDOW` | `8` / `300` | Sign-in attempts per IP per 5 minutes |
| `SMTP_HOST` … `ENQUIRY_NOTIFICATION_EMAIL` | empty | Optional email notification; enquiries are always saved first |
| `ADMIN_EMAIL` / `ADMIN_PASSWORD` | — | Seed script only; remove after seeding |

`frontend` environment:

| Variable | Example |
| --- | --- |
| `API_URL` | `https://sanzira-api.onrender.com` |
| `NEXT_PUBLIC_SITE_URL` | `https://sanzirahealthcare.com` |
| `SESSION_COOKIE` | `sanzira_admin` |

Never commit either `.env`. Both are covered by `.gitignore`.

---

## 6. Post-deploy checklist

Run these against the live domain, in this order. Each one is a real check, not a formality.

1. `https://<domain>/` returns 200 and shows the company name and GSTIN.
2. `https://<domain>/robots.txt` lists `Disallow: /admin`, `Disallow: /api` and the sitemap line.
3. `https://<domain>/sitemap.xml` returns 200 and contains `/products/<slug>` for every published
   product.
4. `https://<domain>/admin` redirects to `/admin/login` when signed out.
5. Sign in, add a product, publish it, open its public page: title, description, canonical and
   `og:image` are all present and point at the live domain.
6. Submit the Contact form; the enquiry appears in `/admin/enquiries` as NEW.
7. Rename a product's slug; the old URL returns a permanent redirect.
8. Unpublish it; the page 404s and leaves the sitemap.
9. `https://<backend>/media/.env` and `https://<backend>/media/app/config.py` return 404.
10. `curl -I https://<backend>/api/admin/products` returns 401 without a session.
11. Open the site on a phone: no sideways scrolling, menu opens, forms are usable one-handed.
12. Upload a product image, confirm it is served and appears as `og:image`.

---

## 7. Google Search Console

1. **Add property.** Domain property (DNS TXT record) is best: it covers `www`, apex and every
   protocol. URL-prefix property works too if you cannot edit DNS.
2. **Verify.** Publish the TXT record, wait for propagation, click *Verify*.
3. **Submit the sitemap.** Sitemaps → Add a new sitemap → `sitemap.xml` (the full URL is
   `https://<domain>/sitemap.xml`). Status should become *Success* within a day.
4. **Inspect a product URL** with *URL Inspection* → *Request indexing*. Do this for the pages that
   matter most, not every product at once.
5. **Check Page indexing weekly** for the first month. Common first-deploy surprises:
   - *Alternate page with proper canonical tag* — the `www`/apex duplicate. Add the redirect.
   - *Excluded by noindex* — a product still in DRAFT is served with `noindex`; publish it.
   - *Crawled – currently not indexed* — normal for a new site with no inbound links. It is a
     ranking/link problem, not a technical one.
6. **Rich Results Test** on one product URL after any change to the product template. The JSON-LD
   deliberately contains no offers, ratings or review counts, because none exist.
7. Submitting a sitemap does not cause indexing, and nothing here can guarantee ranking. Google
   crawls on its own schedule; a new site can take days to weeks.

Set `SITE_URL` and `NEXT_PUBLIC_SITE_URL` to the same canonical host **before** submitting the
sitemap, or Search Console will report the sitemap URLs as belonging to a different property.

---

## 8. Backups and recovery

**Atlas automated backups** (M10+): enable Cloud Backup, daily snapshots, 7–30 day retention. Test a
restore into a scratch cluster once, so you know the procedure before you need it.

**Manual `mongodump`** (works on any tier):

```bash
mongodump --uri="$MONGO_URI" --db=sanzira --out=./backup-$(date +%F)
```

Restore:

```bash
mongorestore --uri="$MONGO_URI" --db=sanzira --drop ./backup-2026-12-18
```

Schedule it (cron, GitHub Action, or Render cron job) and copy the archive off the host. A backup on
the same disk as the data is not a backup.

**Uploaded images.** With Cloudinary, Cloudinary keeps them; enable its backup if your plan offers
it. With a Render disk, `tar czf media-$(date +%F).tar.gz /var/data/media` on the same schedule.

**What to back up together.** The database and the images must be restored to a matching point,
because documents store `/media/products/<name>` paths. Losing the images leaves live pages with
broken pictures; losing the database leaves orphaned files.

**Recovery order.** Restore Mongo → restore media → deploy backend → deploy frontend → run the
post-deploy checklist (section 6). Slug redirects live in `slug_redirects` and come back with the
database, so old URLs keep working.

---

## 9. Routine operations

| Task | How |
| --- | --- |
| Add a product | `/admin/products/new` → fill → **Save & publish** |
| Change SEO title/description | Product editor → *SEO (automatic)* → type an override; clear it to resume generation |
| Rename a product URL | Change *URL slug*; the old URL gets a permanent redirect automatically |
| Unpublish | Product editor → **Unpublish**, or the archive action. Page 404s and leaves the sitemap |
| Answer an enquiry | `/admin/enquiries` → open → set status, add private notes |
| Export enquiries | *Export CSV* on the enquiries screen |
| Change company details | `/admin/settings` (contact, address, GSTIN) and `/admin/content` (introduction, tagline) |
| Rotate the admin password | `/admin/settings` → change password; every session is signed out |
| Rotate `JWT_SECRET` | Change it and redeploy; everyone is signed out |
| Audit trail | Every product, category, settings and enquiry change is written to `audit_logs` |

---

## 10. Upgrading

```bash
cd backend  && pip install -r requirements.txt && python -m pytest -q
cd frontend && npm ci && npm run build
```

Deploy backend first, then frontend: the frontend reads fields the backend serves, so a new frontend
against an old backend is the fragile order, not the reverse. Indexes are created at start-up and are
idempotent, so a redeploy needs no migration step.

---

## 11. Troubleshooting

| Symptom | Cause | Fix |
| --- | --- | --- |
| Sign-in succeeds but the dashboard bounces back to login | Cookie not accepted cross-origin | `COOKIE_SECURE=true` + HTTPS on both; `SESSION_COOKIE` identical on both services |
| 401 on every admin call from the site | `API_URL` wrong, or the backend is asleep | Check the backend origin; open `<backend>/api/health` directly |
| Canonicals point at `localhost:3000` | `SITE_URL` / `NEXT_PUBLIC_SITE_URL` unset at build time | Set both and redeploy the frontend (it is baked in at build) |
| Images 404 after a redeploy | Ephemeral filesystem | Set `CLOUDINARY_URL` or mount a persistent disk at `MEDIA_ROOT` |
| Backend will not start: "Refusing to serve MEDIA_ROOT" | `MEDIA_ROOT` points at the code folder | Point it at a dedicated folder such as `/var/data/media` |
| 429 on the contact form | Enquiry rate limit per IP | Expected under a burst; raise `ENQUIRY_RATE_LIMIT` only if abuse is not a concern |
| `pytest` fails with "MongoDB is required" | No database reachable | Start MongoDB, or point `MONGO_URI` at a scratch cluster |

---

## 12. What has and has not been verified

Verified locally, by running it (see `README.md` for the numbers): the full workflow in a real
Chrome against the production build, the backend test suite against a real MongoDB, the production
build, image upload and serving, authorization on admin routes, and that `.env` and source files are
not reachable through `/media`.

**Not verified, because it has not been done:** nothing in this project is deployed. No Render
service, Vercel project, Atlas cluster or domain exists yet, and the site is **not** submitted to or
indexed by Google. Everything in sections 2–8 is a procedure to follow, not a report of a completed
deployment. Treat the first real deploy as an untested path and run section 6 against it.
