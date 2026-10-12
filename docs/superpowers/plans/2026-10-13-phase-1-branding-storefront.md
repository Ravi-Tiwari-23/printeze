# Phase 1 Branding and Storefront Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Deliver the approved navy/coral Printezy.shop identity and responsive storefront using live catalogue data and working routes.

**Architecture:** Keep the existing Next.js App Router frontend and FastAPI catalogue unchanged. Add a small shared brand/navigation layer, render categories from the existing API, and recompose existing storefront components around the approved reference without embedding the screenshot or inventing commerce claims.

**Tech Stack:** Next.js 15, React 19, TypeScript 5.7, project CSS/Tailwind directives, Node test runner, React server rendering, Lucide icons.

**Spec:** `docs/superpowers/specs/2026-10-13-printezy-shop-completion-design.md`

## Global Constraints

- Use Primary Navy `#102C4B`, Accent Coral `#E64E45`, White `#FFFFFF`, Soft background `#F8F7F5`, and Primary text `#102C4B`.
- Brand customer-facing copy as `Printezy.shop` and use `support@printezy.shop`; do not rename operational identifiers.
- Use the supplied reference for layout and hierarchy, not as a website screenshot.
- Show only API-backed products, categories, prices, discounts, reviews, and counts; omit unsupported claims.
- Preserve current FastAPI, commerce, customization, seller, admin, storage, and deployment behavior.
- Do not add product dependencies, migrations, secrets, deployment actions, or destructive database operations in Phase 1.
- Perform test-first changes and create one verified commit for the complete phase.

## Review Focus

- Empty or failed catalogue responses must render honest empty states rather than sample claims or broken grids.
- Products without media must retain accessible fallback presentation and usable product links.
- Unknown category slugs must produce a not-found response, while valid empty categories remain usable listing pages.
- Corrupt anonymous wishlist storage must recover to an empty count without breaking the header or product cards.
- Long product/category names and a 320px viewport must wrap or truncate without horizontal page overflow.

---

### Task 1: Brand foundation and metadata

**Files:**
- Create: `frontend/components/brand-logo.tsx`
- Create: `frontend/public/brand/printezy-logo.svg`
- Create: `frontend/public/brand/printezy-logo-dark.svg`
- Create: `frontend/public/brand/printezy-gift.svg`
- Create: `frontend/app/icon.svg`
- Create: `frontend/app/apple-icon.tsx`
- Create: `frontend/app/opengraph-image.tsx`
- Modify: `frontend/app/layout.tsx`
- Modify: `frontend/app/robots.ts`
- Modify: `frontend/app/sitemap.ts`
- Modify: `frontend/components/site-footer.tsx`
- Test: `frontend/tests/branding.test.tsx`

**Interfaces:**
- Produces: `BrandLogo({ variant?: "light" | "dark"; compact?: boolean }): JSX.Element`.
- Produces: metadata and crawler URLs defaulting to `https://printezy.shop`.

- [ ] **Step 1: Write the failing brand tests**

  Assert that both logo variants contain the gift mark and exact `Printezy.shop` wordmark; the header/footer use `BrandLogo`; metadata names `Printezy.shop`; and default robots/sitemap URLs contain `https://printezy.shop` rather than `.in`.

- [ ] **Step 2: Run the focused test and observe the expected failure**

  Run: `npm test --prefix frontend -- --test-name-pattern="brand"`

  Expected: FAIL because the reusable brand component and `.shop` metadata defaults do not exist.

- [ ] **Step 3: Implement the brand assets and metadata**

  Build the gift-box emblem as accessible vector markup using navy and coral. Use the reusable component in shell UI; provide static light/dark/icon SVGs plus Next-generated Apple/Open Graph images; update title, description, canonical base, robots, sitemap, footer copy, and support mail link.

- [ ] **Step 4: Re-run the focused test**

  Expected: PASS with no `.in` customer-facing metadata defaults.

### Task 2: Navigation model, live counts, and canonical category routes

**Files:**
- Create: `frontend/lib/storefront-navigation.ts`
- Create: `frontend/lib/storefront-state.ts`
- Create: `frontend/app/category/[slug]/page.tsx`
- Modify: `frontend/lib/api.ts`
- Modify: `frontend/components/site-header.tsx`
- Modify: `frontend/components/product-card.tsx`
- Test: `frontend/tests/storefront-navigation.test.tsx`
- Test: `frontend/tests/storefront-state.test.tsx`

**Interfaces:**
- Produces: `primaryNavigation: ReadonlyArray<{ label: string; href: string }>` containing only working destinations.
- Produces: `getCategories(): Promise<Category[]>` and `getCategory(slug: string): Promise<Category | null>`.
- Produces: `readAnonymousWishlist(storage: Pick<Storage, "getItem">): string[]` that returns unique product IDs and tolerates malformed data.
- Produces: `cartItemCount(cart: { items?: Array<{ quantity: number }> }): number`.
- Consumes: existing `/categories/`, `/products/?category=…`, cart token, and `printeze-cart-updated` browser event.

- [ ] **Step 1: Write failing route/state tests**

  Assert exact navigation labels and working hrefs; malformed wishlist JSON returns `[]`; duplicate IDs are removed; non-positive/non-numeric quantities contribute zero; the header renders Help & Support, Account, Wishlist, Cart, count badges, search, and mobile menu semantics; valid category rendering uses its name and filters products; unknown slugs call `notFound()`.

- [ ] **Step 2: Run the focused tests and observe failure**

  Run: `npm test --prefix frontend -- --test-name-pattern="navigation|storefront state|category route"`

  Expected: FAIL because the shared contracts, counts, and canonical category page are missing.

- [ ] **Step 3: Implement navigation, state helpers, and category route**

  Keep anonymous wishlist behavior temporary until Phase 2 replaces it with account persistence. Read the cart only when a cart token exists; never create an empty cart from header rendering. Refresh counts on storage and application cart/wishlist events. Close the mobile menu after navigation and preserve keyboard/ARIA behavior.

- [ ] **Step 4: Re-run focused tests**

  Expected: PASS for route contracts, corrupt storage recovery, counts, and header semantics.

### Task 3: Reference-matched homepage and product cards

**Files:**
- Modify: `frontend/app/page.tsx`
- Modify: `frontend/components/home-page.tsx`
- Modify: `frontend/components/product-card.tsx`
- Create: `frontend/components/home/announcement-bar.tsx`
- Create: `frontend/components/home/category-shortcuts.tsx`
- Create: `frontend/components/home/help-faq.tsx`
- Modify: `frontend/lib/types.ts`
- Test: `frontend/tests/homepage.test.tsx`
- Test: `frontend/tests/product-card.test.tsx`

**Interfaces:**
- `HomePage` consumes `{ products: Product[]; categories: Category[]; collections: Collection[]; solutions: BulkSolution[] }`.
- `CategoryShortcuts` consumes only active API categories and a representative product image map; every tile links to `/category/{slug}`.
- `ProductCard` links image/title/action to `/products/{slug}` and derives percentage-off only when `compare_at_price > starting_price`.

- [ ] **Step 1: Write failing homepage/card tests**

  Assert the exact heading `Your Ideas` / `Our Prints`, approved supporting copy and CTAs, real category hrefs, `Bestselling Custom Products`, balanced bulk/corporate/gift/school/design/help sections, no `10,000+`, no unconditional free-shipping threshold, safe empty states, accessible missing-image fallback, real seller attribution, and mathematically derived discounts only.

- [ ] **Step 2: Run focused tests and observe failure**

  Run: `npm test --prefix frontend -- --test-name-pattern="homepage|product card"`

  Expected: FAIL against the current green visual system and inferred category grid.

- [ ] **Step 3: Recompose the homepage and cards**

  Match the reference hierarchy with a compact announcement row, navy/coral hero, right promotion panel populated only from real product data, horizontal category shortcuts, compact responsive cards, and restrained secondary sections. Preserve existing customization preview capability as a compact Design Your Own section rather than removing it.

- [ ] **Step 4: Re-run focused tests**

  Expected: PASS for content integrity, route integrity, empty data, fallback media, seller display, and calculated discounts.

### Task 4: Responsive visual system and regression gate

**Files:**
- Modify: `frontend/app/globals.css`
- Modify: `frontend/tests/responsive-layout.test.tsx`
- Modify: `README.md`
- Modify: `docs/current-architecture.md`

**Interfaces:**
- Consumes: class names and component contracts from Tasks 1–3.
- Produces: navy/coral design tokens and responsive breakpoints for wide desktop, tablet at `max-width: 900px`, compact navigation at `max-width: 800px`, and mobile at `max-width: 520px`.

- [ ] **Step 1: Extend responsive tests before changing CSS**

  Assert the semantic hooks for full desktop category navigation, horizontally scrollable mobile category shortcuts, compact two-column mobile product grid, menu/search separation, long-name wrapping, and no fixed child width wider than the 320px viewport. Include the empty catalogue and missing-media review-focus cases.

- [ ] **Step 2: Run responsive tests and observe failure**

  Run: `npm test --prefix frontend -- --test-name-pattern="responsive marketplace structure"`

  Expected: FAIL because the approved layout hooks and navy/coral tokens are absent.

- [ ] **Step 3: Replace conflicting legacy visual rules with the approved system**

  Consolidate storefront selectors around the exact tokens, keep existing seller/admin/editor selectors functional, set stable product image aspect ratios, add overflow guards and accessible focus states, and respect reduced motion.

- [ ] **Step 4: Run the full Phase 1 verification gate**

  Run:

  - `npm test --prefix frontend`
  - `npm run lint --prefix frontend`
  - `npm run build --prefix frontend`
  - `Push-Location backend; & .\.venv\Scripts\python.exe -m pytest -q tests; Pop-Location`
  - `git diff --check`

  Expected: all existing and new tests pass, lint is clean, the production build succeeds, backend regressions remain green, and no whitespace errors are reported.

- [ ] **Step 5: Inspect desktop/tablet/mobile renders**

  Start the existing development launcher and inspect `/`, `/category/apparel`, `/products/custom-t-shirt`, and an empty/unknown category at desktop, tablet, and mobile widths. Confirm no unsupported claim, broken route, distorted image, unreadable text, or horizontal page overflow.

- [ ] **Step 6: Commit Phase 1**

  Stage only Phase 1 files and commit with: `feat: apply Printezy branding and responsive storefront`.

## Plan Self-Review

- Spec coverage: Phase 1 branding, assets, metadata, reference layout, live data, working category routes, responsive behavior, errors, and verification are covered. Wishlist persistence, account routes, admin, and support remain explicitly assigned to later phases.
- Step scan: each change is preceded by a named failing-test step and followed by a focused verification step; only the final task commits, matching the approved one-commit-per-phase constraint.
- Type consistency: `Category`, `Product`, `getCategories`, `getCategory`, `HomePage`, `BrandLogo`, and storefront-state helper names are consistent across tasks.
- Review focus: all five listed failure modes are pinned to Tasks 2–4.
- Proportion: the plan fixes interfaces and assertions without scripting implementation bodies.
