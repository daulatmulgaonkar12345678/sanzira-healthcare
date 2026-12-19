# SANZIRA HEALTHCARE — DESIGN.md

## Audience
- Primary: pharmacy purchase managers, distributors, stockists and clinic procurement staff in Maharashtra and across India who search for a *specific product or brand name* ("Sanzira <product>"), arrive from Google on a product page, and want composition, strength, packing and a way to ask for information.
- Secondary: doctors and chemists checking whether a formulation exists in the Sanzira range.
- The one action: **send a product or general enquiry**. There is no cart, no price checkout, no account.
- They leave when: they cannot tell what the company actually is, whether a product is real/available, or how to get a reply.
- What they use now: IndiaMART-style listings, distributor PDFs, and other pharma corporate sites that hide the catalogue behind a brochure.

## What makes them hesitate
- "Is this a real company or a dropshipper?" → show GSTIN, registered address, and a real, sourced catalogue.
- "Are these claims regulated?" → never state approvals, certifications or therapeutic claims. Product pages show only verified specification data.
- "Will anyone answer?" → the enquiry form says exactly what happens next, and what to include.

## Brief answers (assumed where unknown, see report)
- Content that really exists: company legal name, GSTIN, full registered address, product records entered by the admin. No certifications, no facility photos, no testimonials, no customer logos — so none are shown.
- Phone / email / website domain: unknown → configurable placeholders, never invented.
- Likes: a catalogue that leads, calm institutional typography. Dislikes: smiling-stock-doctor carousels and claim counters.

## Autopilot default (the page to avoid)
White page, blue→teal gradient hero with a stock doctor photo, "Unlock the power of healthcare", three identical icon cards, a 4-up product grid, a testimonial slider, a stats counter band, a navy footer. We do none of this.

## Dealt direction
`echo $RANDOM` → 2777, 32087, 12148, 31734, 12014, 15490, 25493, 20169

| Axis | Draw | Value |
|---|---|---|
| Composition | 2777 % 5 = 2 | **Editorial column** — a measured text spine with sticky section labels on the left, content to the right |
| Type | 32087 % 4 = 3 | **Condensed display** — Archivo Narrow for headings, Inter for body |
| Colour logic | 12148 % 4 = 0 | **Near-monochrome + one accent** — navy ink on white/light grey, emerald only for actions |
| Density | 31734 % 3 = 0 | **Airy** — generous vertical rhythm, few things per screen |
| Hero | 12014 % 5 = 4 | **No hero, content first** — a typographic statement block, not an image banner |
| Section structure | 15490 % 5 = 0 | **Story arc** — what we are → the catalogue → how enquiry works → company facts |
| Imagery | 25493 % 4 = 1 | **Illustration** — hand-written SVG line art (blister lattice, capsule geometry), no stock photos |

## Palette (roles)
| Token | Value | Role |
|---|---|---|
| `--ink` | #0A1F33 | Headings, body on light |
| `--ink-soft` | #3C5165 | Secondary text |
| `--line` | #DDE4EA | Rules, borders, table lines |
| `--paper` | #FFFFFF | Page ground |
| `--paper-2` | #F5F7F8 | Alternating ground, table headers |
| `--accent` | #0E7A5F | Primary buttons, active states, links **only** |
| `--accent-deep` | #0A5C47 | Hover |
| `--accent-tint` | #E8F3EF | Accent badges, focus rings |
| `--danger` | #9B2C2C | Destructive / archive actions |
| `--warn` | #8A5A00 | Draft / unpublished states |
Navy is the ink, not a gradient. No second accent. No gradient backgrounds anywhere.

## Type scale (rem, 16px base)
- Display: Archivo Narrow 600, tracking -0.01em — h1 2.75 / h2 2.0 / h3 1.375
- Section label (left spine, uppercase, 0.75rem, letter-spacing .12em, ink-soft)
- Body: Inter 400/500 — 1.0625rem body, 1.75 line-height, max 68ch
- Metablock / spec labels: Inter 500 0.8125rem uppercase tracking .06em
- Numerals in spec tables: Inter 500 tabular-nums

## Spacing and layout
- 4px base; rhythm 8 / 16 / 24 / 40 / 64 / 96 / 128
- Container 1200px, gutters 20px mobile / 40px desktop
- Editorial grid: `grid-template-columns: 200px 1fr` from 1024px, stacked below; sticky labels
- Hairline rules (`--line`, 1px) instead of cards-with-shadows for section separation
- Radii: 2px on inputs/buttons (institutional, not pill), 0 on section frames
- Exactly one shadow in the whole UI: the admin table sticky header

## Components
- **Nav**: wordmark + lotus/heartbeat mark, 5 links, emerald "Enquire" button. Hairline bottom. Mobile: full-width sheet.
- **Statement block** (home, in place of hero): legal name as small caps label, one display line of what the company does, address + GSTIN as a spec line, two actions ("Browse the catalogue", "Request information"), and a line illustration at right on desktop.
- **Catalogue index**: numbered typographic list of categories with product counts — a table of contents, not icon cards.
- **Product card**: 4:5 image cell on `--paper-2` with hairline border, monogram placeholder when no image; name (display), one-line composition, pack size, SKU in mono-ish tracking; "View product" + "Request information".
- **Spec table**: label/value rows, hairlines, used for product details **and** custom fields (same renderer — custom fields can never look bolted on).
- **Procedure list**: numbered steps with rules for the enquiry flow.
- **Admin**: sidebar (hairline, navy ink, emerald active bar), dense tables, inline status chips (DRAFT / PUBLISHED / ARCHIVED), forms as label-above-input with 2-column grid.

## Section order (home)
1. Masthead nav
2. Statement block (name, what we do, address/GSTIN, actions)
3. "The range" — category index with counts
4. Featured formulations — 3 product cards, data only
5. "How an enquiry works" — 3 numbered steps + what to include
6. "Company record" — GSTIN/address spec table (no invented claims)
7. Enquiry band → contact form link
8. Footer with full registered address

## Rules
- Real copy only; admin-supplied product data; placeholder fields visibly marked, never invented.
- No certificates, approvals, efficacy or "WHO-GMP" style badges unless the admin adds verified text.
- Contrast AA minimum; visible focus (`2px` emerald ring, 2px offset); all animation removed under `prefers-reduced-motion`.
- Works at 375px and 1440px with no horizontal scroll.
