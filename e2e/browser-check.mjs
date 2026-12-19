// End-to-end browser verification of the real SANZIRA stack (Next.js + FastAPI + MongoDB).
//
// Not a mock and not dependent on demo data: every check drives the running
// servers through a real Chrome and reads what the browser actually rendered.
// The run creates its own category, product, uploaded image and two enquiries,
// verifies the whole workflow including SEO and authorization, then removes the
// records it created so the database is left as it was found.
//
// Usage — with MongoDB, the backend on :8000 and the frontend on :3000 running:
//   1. cd e2e && npm install          (once; installs puppeteer-core)
//   2. node e2e/browser-check.mjs
//
// Environment:
//   BASE_URL      frontend origin             (default http://localhost:3000)
//   API_URL       backend origin              (default http://127.0.0.1:8000)
//   ADMIN_EMAIL   administrator email         (default: read from backend/.env)
//   ADMIN_PASSWORD administrator password     (default: read from backend/.env)
//   CHROME_PATH   Chrome/Edge executable      (default: common install paths)
//   SHOTS         screenshot output folder    (default ./e2e/screenshots)
//   KEEP_DATA=1   leave the created records in place for manual inspection
//
// Note on rate limits: the public enquiry endpoint allows a handful of
// submissions per IP per window, so restart the backend before repeating a run.
import fs from "node:fs";
import path from "node:path";
import zlib from "node:zlib";
import { createRequire } from "node:module";
import { fileURLToPath } from "node:url";

const require = createRequire(import.meta.url);
let puppeteer;
try {
  puppeteer = require("puppeteer-core");
} catch {
  console.error("puppeteer-core is not installed. Run: cd e2e && npm install");
  process.exit(2);
}

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const BASE = (process.env.BASE_URL || "http://localhost:3000").replace(/\/$/, "");
const API = (process.env.API_URL || "http://127.0.0.1:8000").replace(/\/$/, "");
const SHOTS = process.env.SHOTS || path.join(ROOT, "e2e", "screenshots");
const KEEP_DATA = process.env.KEEP_DATA === "1";

const CHROME_CANDIDATES = [
  process.env.CHROME_PATH,
  "C:/Program Files/Google/Chrome/Application/chrome.exe",
  "C:/Program Files (x86)/Google/Chrome/Application/chrome.exe",
  "C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe",
  "/usr/bin/google-chrome",
  "/usr/bin/chromium",
  "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
].filter(Boolean);
const CHROME = CHROME_CANDIDATES.find((candidate) => fs.existsSync(candidate));
if (!CHROME) {
  console.error("No Chrome or Edge executable found. Set CHROME_PATH.");
  process.exit(2);
}

fs.mkdirSync(SHOTS, { recursive: true });

function readEnv() {
  const out = {};
  for (const name of ["backend/.env", ".env"]) {
    const file = path.join(ROOT, name);
    if (!fs.existsSync(file)) continue;
    for (const line of fs.readFileSync(file, "utf8").split(/\r?\n/)) {
      const m = line.match(/^([A-Za-z0-9_]+)=(.*)$/);
      if (m && out[m[1]] === undefined) out[m[1]] = m[2].trim().replace(/^["']|["']$/g, "");
    }
  }
  return out;
}

const env = { ...readEnv(), ...process.env };
if (!env.ADMIN_EMAIL || !env.ADMIN_PASSWORD) {
  console.error("Set ADMIN_EMAIL and ADMIN_PASSWORD, or provide backend/.env with both.");
  process.exit(2);
}
/** Origin the backend uses for canonical URLs and the sitemap. */
const SITE = (env.SITE_URL || BASE).replace(/\/$/, "");

const results = [];
let failures = 0;

function record(name, ok, detail = "") {
  results.push({ name, ok: Boolean(ok), detail });
  if (!ok) failures += 1;
  console.log(`${ok ? "PASS" : "FAIL"}  ${name}${detail ? ` — ${detail}` : ""}`);
}

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

/** A small solid-colour PNG, so an upload test needs no binary fixture in the repo. */
function makePng(width, height, [r, g, b]) {
  const crcTable = Array.from({ length: 256 }, (_, n) => {
    let c = n;
    for (let k = 0; k < 8; k += 1) c = c & 1 ? 0xedb88320 ^ (c >>> 1) : c >>> 1;
    return c >>> 0;
  });
  const crc32 = (buf) => {
    let c = 0xffffffff;
    for (const byte of buf) c = crcTable[(c ^ byte) & 0xff] ^ (c >>> 8);
    return (c ^ 0xffffffff) >>> 0;
  };
  const chunk = (type, data) => {
    const len = Buffer.alloc(4);
    len.writeUInt32BE(data.length);
    const body = Buffer.concat([Buffer.from(type, "ascii"), data]);
    const crc = Buffer.alloc(4);
    crc.writeUInt32BE(crc32(body));
    return Buffer.concat([len, body, crc]);
  };
  const ihdr = Buffer.alloc(13);
  ihdr.writeUInt32BE(width, 0);
  ihdr.writeUInt32BE(height, 4);
  ihdr[8] = 8; // bit depth
  ihdr[9] = 2; // truecolour RGB
  const raw = Buffer.alloc(height * (1 + width * 3));
  for (let y = 0; y < height; y += 1) {
    const row = y * (1 + width * 3);
    raw[row] = 0; // filter: none
    for (let x = 0; x < width; x += 1) {
      const px = row + 1 + x * 3;
      // A soft diagonal band, so the image is clearly not a flat test pixel.
      const shade = (x + y) % 60 < 30 ? 0 : 24;
      raw[px] = Math.max(0, r - shade);
      raw[px + 1] = Math.max(0, g - shade);
      raw[px + 2] = Math.max(0, b - shade);
    }
  }
  return Buffer.concat([
    Buffer.from([0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a]),
    chunk("IHDR", ihdr),
    chunk("IDAT", zlib.deflateSync(raw, { level: 9 })),
    chunk("IEND", Buffer.alloc(0)),
  ]);
}

const token = Date.now().toString().slice(-6);

/** The administrator's session cookie, so Node-side API reads are authenticated too. */
let sessionHeader = {};
function setSessionFrom(cookieList) {
  const auth = cookieList.filter((c) => /sanzira_admin|session/i.test(c.name));
  sessionHeader = auth.length ? { Cookie: auth.map((c) => `${c.name}=${c.value}`).join("; ") } : {};
}
/** fetch with the admin session; without it every admin API call answers 401. */
function adminFetch(url, init = {}) {
  return fetch(url, { ...init, headers: { Accept: "application/json", ...(init.headers || {}), ...sessionHeader } });
}
async function adminJson(url, init = {}) {
  const res = await adminFetch(url, init).catch(() => null);
  if (!res || !res.ok) return null;
  return res.json().catch(() => null);
}
const NEW_CATEGORY = `Verification ${token}`;
const NEW_NAME = `Sanzira Verification Syrup ${token}`;
const NEW_SKU = `E2E-${token}`;
const CONTACT_NAME = `E2E Tester ${token}`;
const PRODUCT_ENQUIRER = `E2E Product Enquirer ${token}`;

async function bodyText(page) {
  return page.evaluate(() => document.body.innerText.replace(/\s+/g, " "));
}
async function text(page, selector) {
  return page.$eval(selector, (el) => el.textContent.replace(/\s+/g, " ").trim()).catch(() => "");
}
async function shot(page, name, fullPage = true) {
  // A screenshot is evidence, never a reason for the run to abort.
  for (const attempt of [{ fullPage }, { fullPage: false }]) {
    try {
      await page.screenshot({ path: path.join(SHOTS, `${name}.png`), ...attempt });
      return;
    } catch {
      await sleep(250);
    }
  }
  console.log(`(screenshot skipped: ${name})`);
}
/** React-controlled inputs ignore `el.value = x`; go through the native setter. */
async function setValue(page, selector, value) {
  await page.$eval(
    selector,
    (el, v) => {
      const proto =
        el.tagName === "TEXTAREA"
          ? window.HTMLTextAreaElement.prototype
          : el.tagName === "SELECT"
            ? window.HTMLSelectElement.prototype
            : window.HTMLInputElement.prototype;
      Object.getOwnPropertyDescriptor(proto, "value").set.call(el, v);
      el.dispatchEvent(new Event("input", { bubbles: true }));
      el.dispatchEvent(new Event("change", { bubbles: true }));
    },
    value,
  );
}
async function clickByText(page, pattern) {
  return page.evaluate((source) => {
    const re = new RegExp(source, "i");
    const target = Array.from(document.querySelectorAll("button, a")).find(
      (el) => re.test((el.textContent || "").replace(/\s+/g, " ").trim()) && !el.disabled,
    );
    if (!target) return false;
    target.click();
    return true;
  }, pattern.source ?? String(pattern));
}
async function overflowAt(page, url, width, height = 900) {
  await page.setViewport({ width, height });
  await page.goto(`${BASE}${url}`, { waitUntil: "domcontentloaded" });
  const overflow = await page.evaluate(
    () => document.documentElement.scrollWidth - document.documentElement.clientWidth,
  );
  // Elements that stick out of the viewport are the usual cause of the scroll.
  const offenders = await page.evaluate((vw) => {
    const out = [];
    for (const el of document.querySelectorAll("body *")) {
      const box = el.getBoundingClientRect();
      if (box.width === 0 || box.height === 0) continue;
      if (box.right > vw + 1.5 || box.left < -1.5) {
        const style = getComputedStyle(el);
        if (style.position === "fixed") continue;
        out.push(`${el.tagName.toLowerCase()}.${String(el.className).split(" ")[0]}@${Math.round(box.right)}`);
      }
    }
    return out.slice(0, 4);
  }, width);
  return { overflow, offenders };
}

const browser = await puppeteer.launch({
  executablePath: CHROME,
  headless: "new",
  args: ["--no-sandbox", "--disable-gpu", "--window-size=1440,900"],
  protocolTimeout: 120000,
});

const created = { productId: null, slug: null, categoryId: null, imagePath: null, enquiries: [] };

try {
  const page = await browser.newPage();
  const consoleErrors = [];
  page.on("console", (m) => {
    if (m.type() === "error") consoleErrors.push(m.text());
  });
  page.on("pageerror", (e) => consoleErrors.push(String(e)));

  // ------------------------------------------------------- stack reachable --
  const health = await fetch(`${API}/api/health`).then((r) => r.ok && r.json()).catch(() => null);
  record(
    "Backend health endpoint reports a working database",
    health?.status === "ok" && health?.database?.database === "ok",
    JSON.stringify(health?.database ?? null),
  );
  const homeStatus = await fetch(`${BASE}/`).then((r) => r.status).catch(() => 0);
  record("Frontend answers on its origin", homeStatus === 200, `GET / -> ${homeStatus}`);

  // ------------------------------------------------------ public baseline --
  await page.setViewport({ width: 1440, height: 900 });
  await page.goto(`${BASE}/`, { waitUntil: "domcontentloaded" });
  const home = await bodyText(page);
  record("Home renders the company identity", /SANZIRA HEALTHCARE/.test(home));
  record("Home shows the registered GSTIN", /27ABSCS5154K1ZM/.test(home));
  record("Home states what the company does", /pharmaceutical/i.test(home));
  await shot(page, "01-home-1440");

  for (const [url, name] of [
    ["/products", "catalogue"],
    ["/about", "about"],
    ["/contact", "contact"],
    ["/privacy-policy", "privacy policy"],
    ["/terms-and-conditions", "terms"],
    ["/pharmaceutical-disclaimer", "disclaimer"],
    ["/admin/login", "admin login"],
  ]) {
    const status = await page.goto(`${BASE}${url}`, { waitUntil: "domcontentloaded" }).then((r) => r.status());
    record(`Public page ${url} (${name}) returns 200`, status === 200, `status ${status}`);
  }

  const notFound = await page.goto(`${BASE}/this-page-does-not-exist`, { waitUntil: "domcontentloaded" }).then((r) => r.status());
  record("Unknown URL returns a branded 404", notFound === 404, `status ${notFound}`);
  const register = await page.goto(`${BASE}/register`, { waitUntil: "domcontentloaded" }).then((r) => r.status());
  record("No public registration route exists", register === 404, `GET /register -> ${register}`);

  // robots.txt and the base sitemap
  const robots = await (await fetch(`${BASE}/robots.txt`)).text();
  record("robots.txt allows the catalogue", /Allow: \/(\s|$)/m.test(robots));
  record("robots.txt disallows /admin and /api", /Disallow: \/admin/.test(robots) && /Disallow: \/api/.test(robots));
  record("robots.txt advertises the sitemap", /Sitemap: .*\/sitemap\.xml/.test(robots));
  const sitemapBefore = await (await fetch(`${BASE}/sitemap.xml`)).text();
  record("sitemap.xml is a valid urlset", /<urlset/.test(sitemapBefore) && /<loc>/.test(sitemapBefore));

  // ---------------------------------------------- admin access is closed --
  const anonCalls = [
    ["get", "/api/admin/products"],
    ["get", "/api/admin/enquiries"],
    ["get", "/api/admin/stats"],
    ["get", "/api/admin/settings"],
    ["get", "/api/admin/audit-logs"],
    ["post", "/api/admin/products"],
    ["patch", "/api/admin/products/000000000000000000000000"],
    ["delete", "/api/admin/products/000000000000000000000000"],
    ["post", "/api/admin/products/000000000000000000000000/status/PUBLISHED"],
    ["post", "/api/admin/categories"],
    ["patch", "/api/admin/enquiries/000000000000000000000000"],
    ["put", "/api/admin/settings"],
    ["post", "/api/admin/uploads"],
  ];
  let anonLeaks = [];
  for (const [method, url] of anonCalls) {
    const res = await fetch(`${API}${url}`, {
      method: method.toUpperCase(),
      headers: { "Content-Type": "application/json" },
      body: method === "get" ? undefined : JSON.stringify({ name: "Anonymous", sku: "ANON-1", email: "a@b.c", password: "x" }),
    }).catch(() => ({ status: 0 }));
    if (![401, 403, 422].includes(res.status)) anonLeaks.push(`${method.toUpperCase()} ${url} -> ${res.status}`);
  }
  record("Every admin API rejects an anonymous caller", anonLeaks.length === 0, anonLeaks.join(", ") || `${anonCalls.length} endpoints -> 401/403`);

  const forged = await fetch(`${API}/api/admin/products`, {
    headers: { Cookie: `sanzira_admin=${Buffer.from("not.a.jwt").toString("base64")}` },
  });
  record("A forged session cookie is rejected", [401, 403].includes(forged.status), `status ${forged.status}`);

  await page.goto(`${BASE}/admin`, { waitUntil: "domcontentloaded" });
  record("Anonymous /admin redirects to the login page", page.url().includes("/admin/login"), page.url());
  for (const guarded of ["/admin/products", "/admin/enquiries", "/admin/settings", "/admin/seo"]) {
    const res = await fetch(`${BASE}${guarded}`, { redirect: "manual" });
    const location = res.headers.get("location") || "";
    record(
      `Anonymous ${guarded} is redirected away from the dashboard`,
      [307, 302, 303, 308].includes(res.status) && location.includes("/admin/login"),
      `${res.status} -> ${location || "(no location)"}`,
    );
  }

  // ------------------------------------------ secrets are not web-reachable --
  const secretPaths = [
    "/media/.env",
    "/media/app/config.py",
    "/media/requirements.txt",
    "/media/../.env",
    "/.env",
    "/backend/.env",
    "/.git/config",
  ];
  for (const p of secretPaths) {
    const [viaApi, viaSite] = await Promise.all([
      fetch(`${API}${p}`).then((r) => r.status).catch(() => 0),
      fetch(`${BASE}${p}`).then((r) => r.status).catch(() => 0),
    ]);
    record(`Private path ${p} is not served`, ![200, 206].includes(viaApi) && ![200, 206].includes(viaSite), `api ${viaApi} / site ${viaSite}`);
  }

  // ------------------------------------------------------------- signing in --
  await page.goto(`${BASE}/admin/login`, { waitUntil: "domcontentloaded" });
  await page.type("#email", env.ADMIN_EMAIL);
  await page.type("#password", `wrong-${token}-password`);
  await Promise.all([
    page.waitForNavigation({ waitUntil: "domcontentloaded" }).catch(() => null),
    page.click('button[type="submit"]'),
  ]);
  await sleep(900);
  const badLogin = await bodyText(page);
  record("A wrong password is refused", /invalid|incorrect|failed|password/i.test(badLogin) && page.url().includes("/login"), badLogin.slice(0, 100));
  await shot(page, "02-login-error", false);

  await page.$eval("#email", (el) => (el.value = ""));
  await page.$eval("#password", (el) => (el.value = ""));
  await page.type("#email", env.ADMIN_EMAIL);
  await page.type("#password", env.ADMIN_PASSWORD);
  await Promise.all([
    page.waitForNavigation({ waitUntil: "domcontentloaded" }).catch(() => null),
    page.click('button[type="submit"]'),
  ]);
  await page.waitForFunction(() => !location.pathname.includes("login"), { timeout: 15000 }).catch(() => null);
  record("The administrator can sign in", page.url().includes("/admin") && !page.url().includes("login"), page.url());
  const cookies = await page.cookies();
  const session = cookies.find((c) => /sanzira_admin|session/i.test(c.name));
  record("The session cookie is httpOnly", Boolean(session?.httpOnly), session ? `${session.name} httpOnly=${session.httpOnly} sameSite=${session.sameSite}` : "no cookie");
  setSessionFrom(cookies);
  await shot(page, "03-admin-dashboard");

  const dash = await bodyText(page);
  record("Dashboard shows catalogue and enquiry counts", /total products/i.test(dash) && /new enquiries/i.test(dash));

  // ------------------------------------------------------------ a category --
  await page.goto(`${BASE}/admin/categories`, { waitUntil: "domcontentloaded" });
  await page.type("#cat-name", NEW_CATEGORY);
  await page.type("#cat-description", "Category created by the end-to-end verification run.");
  await clickByText(page, /add category/);
  await page.waitForFunction(
    (name) => document.body.innerText.includes(name),
    { timeout: 15000 },
    NEW_CATEGORY,
  ).catch(() => null);
  record("A category can be created in the dashboard", (await bodyText(page)).includes(NEW_CATEGORY));
  await shot(page, "04-admin-categories");
  const catList = (await adminJson(`${BASE}/api/admin/categories`)) ?? [];
  created.categoryId = (Array.isArray(catList) ? catList : []).find((c) => c.name === NEW_CATEGORY)?.id ?? null;
  record("The new category is stored with an id", Boolean(created.categoryId), String(created.categoryId));

  // -------------------------------------- a product with custom fields + image --
  await page.goto(`${BASE}/admin/products/new`, { waitUntil: "domcontentloaded" });
  await shot(page, "05-admin-new-product");
  await setValue(page, "#name", NEW_NAME);
  await setValue(page, "#sku", NEW_SKU);
  await setValue(page, "#brand", "Sanzira");
  await setValue(page, "#product_type", "Syrup");
  await setValue(page, "#composition", "Verification composition 5 mg/5 ml");
  await setValue(page, "#strength", "5 mg/5 ml");
  await setValue(page, "#pack_size", "100 ml bottle");
  await setValue(page, "#short_description", "Product created by the automated end-to-end verification run.");
  await setValue(page, "#description", "Created by the automated end-to-end verification run. Safe to delete.");
  if (created.categoryId) await setValue(page, "#category_id", created.categoryId);
  await setValue(page, "#compliance_status", "APPROVED");

  const customFields = [
    ["Shelf Life", "24 Months"],
    ["Storage", "Store below 25 C"],
    ["Flavour", "Mixed fruit"],
  ];
  let fieldsAdded = 0;
  for (const [label, value] of customFields) {
    const clicked = await clickByText(page, /add custom field/);
    if (!clicked) break;
    await sleep(180);
    const filled = await page.evaluate(
      ([l, v]) => {
        const inputs = Array.from(document.querySelectorAll('input[id^="cf-label-"]'));
        const labelInput = inputs[inputs.length - 1];
        if (!labelInput) return false;
        const idx = labelInput.id.replace("cf-label-", "");
        const valueInput = document.getElementById(`cf-value-${idx}`);
        if (!valueInput) return false;
        const set = (el, val) => {
          Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype, "value").set.call(el, val);
          el.dispatchEvent(new Event("input", { bubbles: true }));
          el.dispatchEvent(new Event("change", { bubbles: true }));
        };
        set(labelInput, l);
        set(valueInput, v);
        return true;
      },
      [label, value],
    );
    if (filled) fieldsAdded += 1;
  }
  record("Three custom fields can be added in the editor", fieldsAdded === 3, `${fieldsAdded} added`);
  await shot(page, "06-admin-custom-fields");

  // Upload a real image through the hidden file input the UI uses.
  const imageFile = path.join(SHOTS, `upload-${token}.png`);
  fs.writeFileSync(imageFile, makePng(600, 600, [14, 122, 95]));
  const fileInput = await page.$('input[type="file"]');
  record("The editor offers an image upload control", Boolean(fileInput));
  if (fileInput) {
    await fileInput.uploadFile(imageFile);
    await page
      .waitForFunction(() => Array.from(document.querySelectorAll("img")).some((i) => /\/media\//.test(i.src)), { timeout: 30000 })
      .catch(() => null);
  }
  const uploadedSrc = await page.evaluate(() => {
    const img = Array.from(document.querySelectorAll("img")).find((i) => /\/media\//.test(i.src));
    return img?.src ?? "";
  });
  record("Uploaded image appears in the editor", Boolean(uploadedSrc), uploadedSrc);
  created.imagePath = uploadedSrc.startsWith(SITE) ? uploadedSrc.slice(SITE.length) : uploadedSrc.replace(BASE, "");
  const imageResponse = uploadedSrc ? await fetch(uploadedSrc).catch(() => null) : null;
  record(
    "Uploaded image is served back as an image",
    Boolean(imageResponse?.ok) && /^image\//.test(imageResponse.headers.get("content-type") || ""),
    imageResponse ? `${imageResponse.status} ${imageResponse.headers.get("content-type")}` : "no response",
  );
  await shot(page, "07-admin-image-uploaded");

  // Save as a draft first, so publishing is a separate, deliberate step.
  await clickByText(page, /save draft/);
  await page.waitForFunction(() => /\/admin\/products\/[0-9a-f]{24}/.test(location.pathname), { timeout: 20000 }).catch(() => null);
  created.productId = (page.url().match(/\/admin\/products\/([0-9a-f]{24})/) || [])[1] ?? null;
  record("The product is saved and its editor opens", Boolean(created.productId), page.url());

  const draftRecord = created.productId
    ? await adminJson(`${BASE}/api/admin/products/${created.productId}`)
    : null;
  record("The saved product is a draft", draftRecord?.publication_status === "DRAFT", String(draftRecord?.publication_status));
  record(
    "All custom fields were stored",
    Array.isArray(draftRecord?.custom_fields) && draftRecord.custom_fields.length === 3,
    JSON.stringify(draftRecord?.custom_fields?.map((f) => f.label) ?? null),
  );
  record("The uploaded image is attached to the product", (draftRecord?.images ?? []).length === 1, JSON.stringify(draftRecord?.images ?? []));
  created.slug = draftRecord?.slug ?? null;

  const draftPage = await fetch(`${BASE}/products/${created.slug}`, { redirect: "manual" }).catch(() => null);
  record("A draft product has no public page", draftPage?.status === 404, `status ${draftPage?.status}`);
  const sitemapDraft = await (await fetch(`${BASE}/sitemap.xml`)).text();
  record("A draft product is absent from the sitemap", !created.slug || !sitemapDraft.includes(created.slug));

  // ------------------------------------------------------------- publishing --
  await page.goto(`${BASE}/admin/products/${created.productId}`, { waitUntil: "domcontentloaded" });
  const published = await page.evaluate(async (id) => {
    const res = await fetch(`/api/admin/products/${id}/status/PUBLISHED`, { method: "POST" });
    return res.status;
  }, created.productId);
  record("The product can be published from the dashboard", published === 200, `status ${published}`);
  await page.reload({ waitUntil: "domcontentloaded" });
  record("The editor shows the published state", /published/i.test(await bodyText(page)));
  await shot(page, "08-admin-product-published");

  // ------------------------------------- the public page and its generated SEO --
  await page.goto(`${BASE}/products/${created.slug}`, { waitUntil: "domcontentloaded" });
  const status = await page.title();
  const html = await page.content();
  const publicText = await bodyText(page);
  record("The published product has a public page", (await page.evaluate(() => document.title)).length > 0 && /Sanzira/.test(status), status);
  record("The product name is the page H1", (await text(page, "h1")).includes(NEW_NAME), await text(page, "h1"));
  record("Custom field 'Shelf Life' is rendered publicly", /Shelf Life/i.test(publicText) && /24 Months/i.test(publicText));
  record("Custom field 'Flavour' is rendered publicly", /Flavour/i.test(publicText) && /Mixed fruit/i.test(publicText));
  record("The uploaded image is shown on the public page", (await page.evaluate(() => Array.from(document.querySelectorAll("img")).some((i) => /\/media\//.test(i.src)))));
  record(
    "SEO title is generated from the product",
    new RegExp(`${NEW_NAME.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")}`).test(status) && status.includes("Sanzira"),
    status,
  );
  const metaDescription = await page.$eval('meta[name="description"]', (el) => el.content).catch(() => "");
  record("Meta description is generated", metaDescription.length >= 40 && /verification syrup/i.test(metaDescription), metaDescription.slice(0, 110));
  record(
    "Canonical URL is self-referencing",
    html.includes(`<link rel="canonical" href="${SITE}/products/${created.slug}"`),
    `${SITE}/products/${created.slug}`,
  );
  record("The product page is indexable", /name="robots" content="index, follow"/.test(html));
  record("Open Graph image points at the uploaded image", /property="og:image" content="[^"]*\/media\//.test(html));
  record("Product structured data (JSON-LD) is present", /application\/ld\+json/.test(html) && /"Product"/.test(html));
  await shot(page, "09-product-public");

  const sitemapPublished = await (await fetch(`${BASE}/sitemap.xml`)).text();
  record("The published product appears in the sitemap", sitemapPublished.includes(`${SITE}/products/${created.slug}`), created.slug);
  const productBlock = sitemapPublished.split("<url>").find((block) => block.includes(`/products/${created.slug}<`));
  record(
    "The sitemap carries a lastmod for the product",
    Boolean(productBlock) && /<lastmod>\d{4}-\d{2}-\d{2}T/.test(productBlock),
    productBlock ? (productBlock.match(/<lastmod>[^<]+/) || [""])[0] : "no url block",
  );

  await page.goto(`${BASE}/products?q=${encodeURIComponent(NEW_SKU)}`, { waitUntil: "domcontentloaded" });
  const searchResults = await bodyText(page);
  record("Catalogue search by SKU finds the new product", searchResults.includes(NEW_NAME), `q=${NEW_SKU}`);
  // The catalogue is cached briefly for visitors, so a fresh publish can take a
  // few seconds to appear in search results; poll instead of failing instantly.
  let nameSearchFound = false;
  for (let attempt = 0; attempt < 8 && !nameSearchFound; attempt += 1) {
    if (attempt) await sleep(3000);
    await page.goto(`${BASE}/products?q=${encodeURIComponent(NEW_NAME)}`, { waitUntil: "domcontentloaded" });
    nameSearchFound = (await bodyText(page)).includes(NEW_NAME);
  }
  record("Catalogue search by name finds the new product", nameSearchFound, `q=${NEW_NAME}`);
  await shot(page, "10-catalogue-search");

  // ------------------------------------------------- a slug change redirects --
  const oldSlug = created.slug;
  const newSlug = `${oldSlug}-rev-a`;
  await page.goto(`${BASE}/admin/products/${created.productId}`, { waitUntil: "domcontentloaded" });
  await setValue(page, "#slug", newSlug);
  await clickByText(page, /save draft|save & publish/);
  await sleep(2200);
  const redirectProbe = await fetch(`${BASE}/products/${oldSlug}`, { redirect: "manual" }).catch(() => null);
  const redirectTarget = redirectProbe?.headers.get("location") || "";
  record(
    "Changing the slug leaves a permanent redirect from the old URL",
    [301, 307, 308].includes(redirectProbe?.status) && redirectTarget.includes(newSlug),
    `${redirectProbe?.status} -> ${redirectTarget}`,
  );
  const renamed = await adminJson(`${BASE}/api/admin/products/${created.productId}`);
  record("The product keeps a single canonical slug", renamed?.slug === newSlug, String(renamed?.slug));
  created.slug = renamed?.slug ?? newSlug;

  // ------------------------------------------- remove one custom field again --
  await page.goto(`${BASE}/admin/products/${created.productId}`, { waitUntil: "domcontentloaded" });
  const removed = await page.evaluate(() => {
    const labelInput = Array.from(document.querySelectorAll('input[id^="cf-label-"]')).find((el) => el.value === "Flavour");
    if (!labelInput) return false;
    const btn = labelInput.closest("li")?.querySelector("button");
    if (!btn) return false;
    btn.click();
    return true;
  });
  record("A custom field can be removed in the editor", removed);
  await clickByText(page, /save draft|save & publish/);
  // Wait for the save to land instead of guessing: the editor PATCHes a moment
  // after the click, and reading the public page before that shows the old data.
  let savedFields = null;
  for (let attempt = 0; attempt < 12; attempt += 1) {
    await sleep(700);
    savedFields = await adminJson(`${BASE}/api/admin/products/${created.productId}`);
    const labels = (savedFields?.custom_fields ?? []).map((f) => f.label);
    if (!labels.includes("Flavour")) break;
  }
  record(
    "The field removal is saved on the product",
    !(savedFields?.custom_fields ?? []).some((f) => f.label === "Flavour"),
    (savedFields?.custom_fields ?? []).map((f) => f.label).join(", "),
  );
  let afterRemoval = "";
  for (let attempt = 0; attempt < 6; attempt += 1) {
    await page.goto(`${BASE}/products/${created.slug}`, { waitUntil: "domcontentloaded" });
    afterRemoval = await bodyText(page);
    if (!/Flavour/i.test(afterRemoval)) break;
    await sleep(1500);
  }
  record("The removed custom field is gone from the public page", !/Flavour/i.test(afterRemoval) && !/Mixed fruit/i.test(afterRemoval));
  record("The remaining custom fields are still shown", /Shelf Life/i.test(afterRemoval) && /Storage/i.test(afterRemoval));
  await shot(page, "11-product-after-field-removal");

  // ---------------------------------------------------------------- enquiries --
  const enquiryPage = await browser.newPage();
  await enquiryPage.setViewport({ width: 1440, height: 900 });
  await enquiryPage.goto(`${BASE}/contact`, { waitUntil: "domcontentloaded" });
  await enquiryPage.type("#customer_name", CONTACT_NAME);
  await enquiryPage.type("#phone", "9876500011");
  await enquiryPage.type("#email", `e2e-${token}@example.com`);
  await enquiryPage.type("#subject", "Bulk supply question");
  await enquiryPage.type("#message", "Automated verification: please confirm the pack sizes available.");
  await enquiryPage.click('input[name="privacy_consent"]');
  await shot(enquiryPage, "12-contact-form");
  await enquiryPage.click('button[type="submit"]');
  await enquiryPage.waitForFunction(() => /enquiry received|thank/i.test(document.body.innerText), { timeout: 20000 }).catch(() => null);
  const contactResult = await bodyText(enquiryPage);
  // Reference numbers look like SZ-261218-2BA0 (prefix-date-code).
  const reference = (contactResult.match(/\b[A-Z]{2}-\d{6}-[A-Z0-9]{4}\b/) || [])[0] || "";
  const rateLimited = /too many requests|try again in/i.test(contactResult);
  record(
    "The Contact Us form submits and confirms receipt",
    /enquiry received/i.test(contactResult),
    rateLimited
      ? "RATE LIMITED — restart the backend to reset the enquiry window, then run again"
      : reference || contactResult.slice(0, 90),
  );
  if (rateLimited) {
    // The rest of the enquiry checks depend on a successful submission; stop here
    // with one clear reason instead of a cascade of confusing failures.
    record("Enquiry checks skipped because the rate limit was reached", false, "restart the backend and re-run");
    throw new Error("Public enquiry rate limit reached before the run — restart the backend and re-run.");
  }
  record("The confirmation shows a reference number", reference.length > 0, reference);
  await shot(enquiryPage, "13-contact-confirmed");

  await enquiryPage.goto(`${BASE}/products/${created.slug}`, { waitUntil: "domcontentloaded" });
  await enquiryPage.type("#customer_name", PRODUCT_ENQUIRER);
  await enquiryPage.type("#phone", "9876500022");
  await enquiryPage.type("#email", `e2e-product-${token}@example.com`);
  await enquiryPage.type("#message", "Automated verification: requesting the technical data sheet.");
  await enquiryPage.click('input[name="privacy_consent"]');
  await enquiryPage.click('button[type="submit"]');
  await enquiryPage.waitForFunction(() => /enquiry received|thank/i.test(document.body.innerText), { timeout: 20000 }).catch(() => null);
  record("The product page enquiry form submits", /enquiry received/i.test(await bodyText(enquiryPage)));
  await shot(enquiryPage, "14-product-enquiry");
  await enquiryPage.close();

  // ------------------------------------------------------- enquiries in admin --
  await page.goto(`${BASE}/admin/enquiries`, { waitUntil: "domcontentloaded" });
  const inbox = await bodyText(page);
  record("The contact enquiry appears in the admin inbox", inbox.includes(CONTACT_NAME));
  record("The product enquiry appears in the admin inbox", inbox.includes(PRODUCT_ENQUIRER));
  record("A new enquiry is marked NEW", /new/i.test(inbox));
  await shot(page, "15-admin-enquiries");

  const enquiryList = await adminJson(
    `${BASE}/api/admin/enquiries?status=NEW&q=${encodeURIComponent(CONTACT_NAME)}`,
  );
  const contactEnquiry = (enquiryList?.items ?? []).find((e) => e.customer_name === CONTACT_NAME);
  record("The contact enquiry is stored with status NEW", contactEnquiry?.status === "NEW", String(contactEnquiry?.status));
  const productEnquiryList = await adminJson(
    `${BASE}/api/admin/enquiries?q=${encodeURIComponent(PRODUCT_ENQUIRER)}`,
  );
  const productEnquiry = (productEnquiryList?.items ?? []).find((e) => e.customer_name === PRODUCT_ENQUIRER);
  record("The product enquiry is linked to the product", productEnquiry?.product_id === created.productId, String(productEnquiry?.product_id));
  created.enquiries = [contactEnquiry?.id, productEnquiry?.id].filter(Boolean);

  // Open the enquiry the way a user does — click its row link — and confirm the
  // navigation actually landed before reading the detail panel. A client-side
  // route change replaces the document, so polling the old one can miss it.
  await page.goto(`${BASE}/admin/enquiries?q=${encodeURIComponent(CONTACT_NAME)}`, { waitUntil: "domcontentloaded" });
  const rowHref = await page.evaluate((name) => {
    const link = Array.from(document.querySelectorAll("a")).find((a) => (a.textContent || "").includes(name));
    return link ? link.getAttribute("href") : null;
  }, CONTACT_NAME);
  record("An enquiry row links to its detail view", Boolean(rowHref && rowHref.includes("open=")), String(rowHref));
  if (rowHref) {
    await page.goto(`${BASE}${rowHref}`, { waitUntil: "domcontentloaded" });
  }
  await page
    .waitForFunction(
      () => /private notes/i.test(document.body.innerText) && Boolean(document.querySelector("textarea")),
      { timeout: 20000 },
    )
    .catch(() => null);
  const detailText = await bodyText(page);
  record(
    "The enquiry detail shows its message and private notes field",
    /private notes/i.test(detailText) && /pack sizes available/i.test(detailText),
    detailText.slice(0, 100),
  );

  const marked = await page.evaluate(() => {
    const btn = Array.from(document.querySelectorAll("button")).find((b) => /^contacted$/i.test((b.textContent || "").trim()));
    if (!btn) return false;
    btn.click();
    return true;
  });
  record("The detail view offers a CONTACTED status button", marked);
  // Confirm on the server, retrying while the PATCH and the refresh settle.
  let afterStatus = null;
  for (let attempt = 0; attempt < 10; attempt += 1) {
    await sleep(700);
    afterStatus = await adminJson(`${BASE}/api/admin/enquiries/${contactEnquiry?.id}`);
    if (afterStatus?.status === "CONTACTED") break;
  }
  await shot(page, "16-enquiry-detail");
  record("The enquiry status can be updated to CONTACTED", afterStatus?.status === "CONTACTED", String(afterStatus?.status));

  await page.goto(`${BASE}/admin/enquiries?q=${encodeURIComponent(CONTACT_NAME)}`, { waitUntil: "domcontentloaded" });
  record("The updated status persists in the inbox", /contacted/i.test(await bodyText(page)));

  // -------------------------------------------------- remaining admin screens --
  // Each screen is checked by its own <h1> and its main region, so the shared
  // sidebar cannot make a blank page look populated.
  for (const [url, name, heading] of [
    ["/admin/products", "17-admin-products", /^Products$/i],
    ["/admin/seo", "18-admin-seo", /^SEO overview$/i],
    ["/admin/settings", "19-admin-settings", /^Settings$/i],
    ["/admin/content", "20-admin-content", /^Website content$/i],
  ]) {
    await page.goto(`${BASE}${url}`, { waitUntil: "domcontentloaded" });
    const h1 = await text(page, "h1");
    const main = await page.$eval("main", (el) => el.innerText.replace(/\s+/g, " ").trim()).catch(() => "");
    record(`Admin screen ${url} renders the right page`, heading.test(h1) && main.length > 40, `h1="${h1}" main=${main.length}ch`);
    await shot(page, name);
  }
  const csv = await adminFetch(`${BASE}/api/admin/enquiries/export.csv`).catch(() => null);
  const csvText = csv ? await csv.text() : "";
  record("Enquiries export as CSV", Boolean(csv?.ok) && csvText.split(/\r?\n/)[0].includes(","), `${csv?.status} ${csvText.slice(0, 40)}`);

  // ------------------------------------------------------------- responsive --
  for (const [url, label] of [
    ["/", "home"],
    ["/products", "catalogue"],
    [`/products/${created.slug}`, "product"],
    ["/contact", "contact"],
    ["/admin", "admin dashboard"],
    ["/admin/products", "admin products"],
    [`/admin/products/${created.productId}`, "admin editor"],
    ["/admin/enquiries", "admin enquiries"],
  ]) {
    for (const width of [1440, 820, 390]) {
      const { overflow, offenders } = await overflowAt(page, url, width, width === 390 ? 844 : 900);
      record(
        `${label} fits ${width}px without sideways scroll`,
        overflow <= 1,
        overflow > 1 ? `overflow ${overflow}px ${offenders.join(" ")}` : "",
      );
    }
  }
  await page.setViewport({ width: 390, height: 844 });
  await page.goto(`${BASE}/products/${created.slug}`, { waitUntil: "domcontentloaded" });
  await shot(page, "21-product-390");
  await page.goto(`${BASE}/admin`, { waitUntil: "domcontentloaded" });
  await shot(page, "22-admin-390");
  await page.setViewport({ width: 820, height: 1000 });
  await page.goto(`${BASE}/products/${created.slug}`, { waitUntil: "domcontentloaded" });
  await shot(page, "23-product-820");
  await page.setViewport({ width: 1440, height: 900 });

  // --------------------------------------------------------------- unpublish --
  await page.goto(`${BASE}/admin/products/${created.productId}`, { waitUntil: "domcontentloaded" });
  const unpublishedStatus = await page.evaluate(async (id) => {
    const res = await fetch(`/api/admin/products/${id}/status/DRAFT`, { method: "POST" });
    return res.status;
  }, created.productId);
  record("The product can be unpublished", unpublishedStatus === 200, `status ${unpublishedStatus}`);
  const sitemapAfter = await (await fetch(`${BASE}/sitemap.xml`)).text();
  record("An unpublished product leaves the sitemap", !sitemapAfter.includes(created.slug), created.slug);
  const gone = await fetch(`${BASE}/products/${created.slug}`, { redirect: "manual" }).catch(() => null);
  record("An unpublished product page returns 404", gone?.status === 404, `status ${gone?.status}`);
  const apiGone = await fetch(`${API}/api/products/slug/${created.slug}`).catch(() => null);
  record("The unpublished product is hidden from the public API", apiGone?.status === 404, `status ${apiGone?.status}`);
  // Same short catalogue cache as search: poll until the listing catches up.
  let leftCatalogue = false;
  for (let attempt = 0; attempt < 8 && !leftCatalogue; attempt += 1) {
    if (attempt) await sleep(3000);
    await page.goto(`${BASE}/products`, { waitUntil: "domcontentloaded" });
    leftCatalogue = !(await bodyText(page)).includes(NEW_NAME);
  }
  record("The unpublished product leaves the public catalogue", leftCatalogue);

  // ---------------------------------------------------------------- cleanup --
  if (!KEEP_DATA) {
    const del = await adminJson(`${BASE}/api/admin/products/${created.productId}?permanent=true`, { method: "DELETE" });
    record("The verification product is removed again", del?.deleted === true, JSON.stringify(del));
    if (created.categoryId) {
      const delCat = await adminFetch(`${BASE}/api/admin/categories/${created.categoryId}`, { method: "DELETE" }).catch(() => null);
      record("The verification category is removed again", [200, 204, 404].includes(delCat?.status), `status ${delCat?.status}`);
    }
    for (const id of created.enquiries) {
      // Real delete: an enquiry holds personal data, and a verification record has
      // no reason to stay in the inbox as a phantom "archived" row.
      const res = await adminFetch(`${BASE}/api/admin/enquiries/${id}`, { method: "DELETE" }).catch(() => null);
      record(`Verification enquiry ${id.slice(-4)} is deleted`, res?.ok === true, `status ${res?.status}`);
    }
    fs.rmSync(imageFile, { force: true });
  }

  const realErrors = consoleErrors.filter(
    (e) => !/favicon|429|401|404|403|Failed to load resource|status of \d{3}/i.test(e),
  );
  record("No unexpected browser console errors", realErrors.length === 0, realErrors.slice(0, 3).join(" | "));
} catch (error) {
  record("The browser run reached the end without an exception", false, String(error).slice(0, 400));
} finally {
  await browser.close();
}

fs.writeFileSync(
  path.join(SHOTS, "results.json"),
  JSON.stringify({ base: BASE, api: API, site: SITE, created, results }, null, 2),
);
console.log(`\n${results.length - failures}/${results.length} checks passed`);
process.exit(failures ? 1 : 0);
