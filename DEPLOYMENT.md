# Deploying SANZIRA Healthcare on Vercel

## Architecture

This repository is deployed as one Vercel multi-service project:

- **frontend** — Next.js, public website and admin dashboard, serves `/`.
- **backend** — FastAPI, public API at `/api/*` and uploaded media at `/media/*`.
- **MongoDB Atlas** — persistent application database.
- **Cloudinary** — persistent product image storage.

The Vercel project uses the root-level `vercel.json`. No Render service is part of this deployment. No service bindings are required: browser requests already use same-origin `/api/*` paths and the backend is publicly routed there.

## 1. Before deployment

Have these accounts ready:

- Vercel
- MongoDB Atlas
- Cloudinary
- Your domain registrar/DNS access (when ready to connect a custom domain)

Keep the GitHub repository private. Never commit `.env`, production credentials, database dumps, or uploaded customer data.

## 2. Vercel project setup

Import `daulatmulgaonkar12345678/sanzira-healthcare` from GitHub.

- Project name: `sanzira-healthcare`
- Root directory: repository root (`./`)
- Use the multi-service import flow.
- Confirm the detected service names and roots exactly:
  - `backend` → root `backend`, framework `fastapi`, entrypoint `app.main:app`
  - `frontend` → root `frontend`, framework `nextjs`
- The root `vercel.json` routes `/api/*` and `/media/*` to backend; all other paths go to frontend.

The services feature may be marked beta in Vercel. Confirm it is enabled for the account and inspect each service's build logs. Do not assume a successful import means the application is production-ready.

## 3. MongoDB Atlas

1. Create a production database/user with least privilege: `readWrite` on database `sanzira`.
2. Copy the Atlas SRV connection string into the Vercel backend environment variable `MONGO_URI`.
3. Set `MONGO_DB=sanzira`.
4. Configure Atlas Network Access. Vercel Functions do not provide a fixed outbound IP on standard plans. If using `0.0.0.0/0`, understand that it permits network access from any IP; strong unique credentials and least-privilege database access remain essential. Prefer a supported static-egress/network option if available.
5. Configure backups appropriate to the Atlas tier and test restoration before storing important production records.

Do not put the Atlas URI in source code, frontend variables, or a committed file.

## 4. Cloudinary image storage

Create a Cloudinary account and copy its server-side connection URL. Add it only to the backend environment as `CLOUDINARY_URL`.

Cloudinary is required for production uploads because Vercel function filesystems are ephemeral and cannot be treated as persistent shared storage. Local disk storage is for development only. Without `CLOUDINARY_URL` in production, an upload attempt returns HTTP 503 with a configuration message instead of writing a file that would be lost.

Set:
- `MEDIA_URL=/media`
- `MEDIA_ROOT=/tmp/media` (writable temporary folder; uploads still go to Cloudinary, never here)
- `MAX_IMAGE_MB=4` to stay below the Vercel function request-body limit identified in the deployment audit.

`MEDIA_ROOT` no longer has to be set on Vercel: the backend detects the serverless environment (`VERCEL` or `AWS_LAMBDA_FUNCTION_NAME`) and uses `/tmp/media`, relocating any value inside the read-only bundle — such as `/var/task/media`, which previously raised `OSError: [Errno 30] Read-only file system` at import and returned 500 for every `/api/*` route. Setting it explicitly is still supported and recommended for clarity.

Never expose `CLOUDINARY_URL` as a `NEXT_PUBLIC_*` variable.

## 5. Environment variables

Add the following in Vercel → Project → Settings → Environment Variables. Use the Production environment first. Add Preview values only if preview deployments are intentionally connected to a separate test database and test Cloudinary account.

### Backend service

| Variable | Value |
| --- | --- |
| `APP_ENV` | `production` |
| `MONGO_URI` | Atlas SRV connection string (secret) |
| `MONGO_DB` | `sanzira` |
| `JWT_SECRET` | New cryptographically random secret, at least 64 characters |
| `SITE_URL` | Exact production origin, e.g. `https://<assigned-vercel-domain>` |
| `CORS_ORIGINS` | Same exact production origin; comma-separated if more than one canonical origin is deliberately supported |
| `COOKIE_SECURE` | `true` |
| `SESSION_COOKIE` | `sanzira_admin` |
| `SESSION_HOURS` | `12` |
| `CLOUDINARY_URL` | Cloudinary server-side URL (secret) — required in production |
| `MEDIA_ROOT` | `/tmp/media` (recommended; auto-detected if unset) |
| `MEDIA_URL` | `/media` |
| `ALLOW_LOCAL_MEDIA_IN_PRODUCTION` | `false` (leave unset unless a persistent disk is mounted) |
| `MAX_IMAGE_MB` | `4` |
| `REQUIRE_COMPLIANCE_APPROVAL` | `true` |

Optional notification variables: `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASSWORD`, `SMTP_FROM`, and `ENQUIRY_NOTIFICATION_EMAIL`.

### Frontend service

| Variable | Value |
| --- | --- |
| `API_URL` | Exact production origin, same as `SITE_URL` (no trailing slash) |
| `NEXT_PUBLIC_SITE_URL` | Exact production origin, same as `SITE_URL` |
| `SESSION_COOKIE` | `sanzira_admin` |

The frontend's server-rendered pages use `API_URL`; leaving it unset makes server-rendered catalogue/admin data fall back or appear empty. The browser uses relative `/api/*` requests, which the root rewrite routes to FastAPI. The session cookie name must match on both services.

Generate `JWT_SECRET` locally with a cryptographically secure generator, for example:
```bash
python -c "import secrets; print(secrets.token_hex(32))"
```
Enter the output directly into Vercel; do not commit it or paste it into chat.

Do not set `ADMIN_EMAIL` or `ADMIN_PASSWORD` as permanent runtime variables. They are used only by the one-time administrator seed script. Seed the administrator against the production Atlas database from a trusted local environment, then remove bootstrap credentials from the environment. Change the initial admin password immediately after first login.

## 6. Deployment and build verification

After the root configuration and environment variables are saved, deploy the project from the approved branch. Check logs for both services separately.

Verify:
1. `/` loads the public website.
2. `/api/health` returns a healthy API/database status.
3. `/api/products` responds successfully.
4. `/robots.txt` and `/sitemap.xml` are served by the frontend and contain the correct canonical production origin.
5. `/admin/login` loads and admin authentication works.
6. Admin can create, edit, publish and unpublish a product.
7. Product images upload to Cloudinary and continue loading after a new deployment.
8. Contact and product enquiries are saved with initial status `NEW`.
9. Admin status updates and private notes work.
10. Anonymous requests to admin APIs are rejected.
11. Old product slugs redirect correctly; unpublished products are not publicly accessible or in the sitemap.
12. Test responsive layouts on desktop and mobile.

Do not announce the site as live until these checks pass.

## 7. Domain and SEO

Once the Vercel-assigned domain works, choose one canonical hostname. Set that exact origin consistently in backend `SITE_URL`, backend `CORS_ORIGINS`, frontend `API_URL`, and frontend `NEXT_PUBLIC_SITE_URL`. Add the custom domain in Vercel and configure DNS as Vercel instructs. Redirect the alternate www/apex hostname to the chosen canonical hostname.

Only after production URLs are stable:
- Verify the domain in Google Search Console.
- Submit `https://<canonical-domain>/sitemap.xml`.
- Inspect representative product URLs.
- Check canonical tags, robots directives, structured data and image previews.

Sitemap submission does not guarantee indexing or ranking.

## 8. Security and operational notes

- Keep the GitHub repository private.
- Ensure `.env` and `backend/media/` remain ignored by Git.
- Never expose database, JWT, SMTP or Cloudinary secrets to frontend/public variables.
- Use a separate test database and test Cloudinary account for Preview deployments; never let preview builds write to production data.
- Atlas credentials should have only the permissions required by the application.
- Vercel functions have ephemeral filesystems; Cloudinary is the persistent image store.
- The current in-process rate limiter is per serverless instance, not a globally shared rate limit. Consider a shared rate-limit store before relying on it for high-volume abuse prevention.
- Rotate any secret that may have been exposed. Removing a secret from the latest commit does not remove it from Git history.

## 9. Deployment status

This document describes the intended Vercel architecture and procedure. A successful Git commit or Vercel import is not proof of a successful production deployment. Record the actual deployment URL, commit, service build results, database health and post-deploy test results only after they have been observed.
