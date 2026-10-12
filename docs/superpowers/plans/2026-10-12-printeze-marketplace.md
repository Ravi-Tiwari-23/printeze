# Printeze Marketplace Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Extend the existing Printeze Shop into the complete multi-vendor custom-printing marketplace described by the approved PRD, using one verified local commit per implementation milestone.

**Architecture:** Extend the FastAPI/SQLAlchemy modular monolith with focused identity, seller, design, pricing, fulfilment, and notification modules while retaining the shared catalogue and commerce data. Extend the Next.js App Router UI with role-specific account, seller, customization, storefront, and admin experiences; enforce ownership, pricing, payment confirmation, and production state on the backend.

**Tech Stack:** Python 3.11+, FastAPI, SQLAlchemy 2, Alembic, Pydantic, pwdlib/Argon2, SQLite/PostgreSQL, SMTP, Next.js 15, React 19, TypeScript, Konva/react-konva, Node test runner, Ruff, pytest, ESLint.

**Spec:** `docs/superpowers/specs/2026-10-12-printeze-marketplace-design.md`

## Global Constraints

- Modify the existing project; do not rebuild it or replace working catalogue, cart, checkout, design-assistance, storage, CI, or deployment modules.
- Keep Windows/PowerShell and VS Code development working; SQLite remains the local database and PostgreSQL remains the production target.
- Use exact decimal currency calculations, backend-authoritative prices, private artwork storage, and immutable historical order snapshots.
- Every seller-owned read and mutation must enforce ownership in the backend; only `ACTIVE` sellers may publish and only `PUBLISHED` listings appear publicly.
- Browser sessions use opaque random tokens in HTTP-only, secure-in-production, same-site cookies; state-changing cookie requests require CSRF validation.
- Store only digests for sessions, verification tokens, and password-reset tokens; passwords use Argon2.
- Accept PNG, JPEG, and WEBP artwork after content validation; reject SVG until a sanitizer is implemented.
- Payment confirmation and print-job creation must be trusted, transactional, and idempotent; development confirmation must never masquerade as a live provider.
- Application transactions enqueue emails in an outbox; SMTP delivery is retryable and must not block checkout.
- Each task uses RED-GREEN-REFACTOR and ends with exactly one local commit named `milestone NN: <outcome>`; do not push or rewrite remote history.

## File Structure

- `backend/app/models/identity.py`: users, profiles, sessions, verification/reset tokens.
- `backend/app/models/marketplace.py`: seller memberships, mockups, promotions, inventory, storefront data.
- `backend/app/models/designs.py`: saved designs, canvases/layers, private artwork metadata.
- `backend/app/models/fulfillment.py`: payment events, print jobs, assets, transition history.
- `backend/app/models/notifications.py`: notification and email-outbox records.
- `backend/app/auth/`: password/token primitives, dependencies, rate limiting, customer and seller routes.
- `backend/app/marketplace/`: seller categories, dashboard, products, templates, pricing, inventory, storefront routes.
- `backend/app/customization/`: document validation, uploads, saved-design and production-export routes.
- `backend/app/fulfillment/`: payment-provider boundary, confirmation service, seller/admin print-job routes.
- `backend/app/notifications/`: message templates, outbox service, SMTP worker.
- `frontend/app/account/`, `frontend/app/seller/`, `frontend/app/products/`, `frontend/app/stores/`: public and role-specific pages.
- `frontend/components/account/`, `seller/`, `editor/`, `marketplace/`: focused client components.
- `frontend/lib/auth-api.ts`, `seller-api.ts`, `design-api.ts`: credentialed API clients and shared types.
- `backend/tests/` and `frontend/tests/`: behavior tests aligned to each milestone.

## Review Focus

- Concurrent confirmation of the same payment event must create one confirmation and one print job per order item; Task 16 adds a duplicate-event test.
- A seller changing a URL identifier must never read or mutate another seller's product, design asset, or print job; Tasks 8, 10, 12, and 17 add cross-owner tests.
- A color/variant or printable-view switch must preserve unsaved editor layers and keep front/back state independent; Task 11 adds reducer serialization tests.
- Quantity boundaries, overlapping tiers, expired promotions, and combined charges must never select an ambiguous price or produce a negative total; Task 13 adds boundary/property-table tests.
- Malformed or deceptively named uploads must not become private artwork; Task 12 adds content-signature, size, ownership, and traversal tests.

---

### Task 1: Audit Existing Architecture

**Files:**
- Create: `docs/current-architecture.md`
- Modify: `README.md`
- Test: repository commands documented in `README.md`

**Interfaces:**
- Consumes: existing repository at commit `b9c6071` plus the approved specification.
- Produces: authoritative route/module/data inventory and baseline verification commands used by all later tasks.

- [ ] Document every existing frontend route, backend router, model, migration, storage boundary, cart token, admin key, seed command, and known PRD gap in `docs/current-architecture.md`.
- [ ] Run `& .\backend\.venv\Scripts\ruff.exe check backend\app backend\migrations backend\seed.py backend\tests`; expect exit 0.
- [ ] Run `& .\backend\.venv\Scripts\python.exe -m pytest -q backend\tests`; expect all current backend tests pass.
- [ ] Run `npm test --prefix frontend`, `npm run lint --prefix frontend`, and `npm run build --prefix frontend`; expect exit 0 for each and record counts in the audit.
- [ ] Link the audit from `README.md`, run `git diff --check`, and commit `milestone 01: audit existing marketplace architecture`.

### Task 2: Repair Account Routing

**Files:**
- Create: `frontend/app/account/page.tsx`
- Create: `frontend/app/account/customer/login/page.tsx`
- Create: `frontend/app/account/customer/register/page.tsx`
- Create: `frontend/app/account/customer/dashboard/page.tsx`
- Create: `frontend/app/seller/login/page.tsx`
- Create: `frontend/app/seller/register/page.tsx`
- Create: `frontend/app/seller/dashboard/page.tsx`
- Create: `frontend/app/seller/products/page.tsx`
- Create: `frontend/app/seller/products/new/page.tsx`
- Create: `frontend/app/seller/orders/page.tsx`
- Create: `frontend/app/products/[slug]/page.tsx`
- Create: `frontend/app/products/[slug]/customize/page.tsx`
- Create: `frontend/app/stores/[seller-slug]/page.tsx`
- Modify: `frontend/components/site-header.tsx`
- Test: `frontend/tests/account-routes.test.tsx`

**Interfaces:**
- Consumes: existing `/shop`, `/shop/[slug]`, header, and product API.
- Produces: non-404 route modules and compatibility redirect/rendering for `/products/[slug]`.

- [ ] Add route-module tests asserting Account links to `/account`, all PRD route files exist, and `/products/[slug]` delegates to the existing product lookup.
- [ ] Run `npm test --prefix frontend`; expect the new route test to fail because `/account` and seller route modules are absent.
- [ ] Implement the route shells with working navigation and existing catalogue components; do not add simulated authentication actions.
- [ ] Run frontend tests, lint, and build; expect exit 0.
- [ ] Run `git diff --check` and commit `milestone 02: repair account and marketplace routes`.

### Task 3: Customer Registration and Login

**Files:**
- Create: `backend/app/models/identity.py`
- Create: `backend/app/auth/security.py`
- Create: `backend/app/auth/dependencies.py`
- Create: `backend/app/auth/rate_limit.py`
- Create: `backend/app/auth/schemas.py`
- Create: `backend/app/auth/customer.py`
- Create: `backend/migrations/versions/0005_customer_identity.py`
- Create: `frontend/components/account/customer-auth.tsx`
- Create: `frontend/lib/auth-api.ts`
- Modify: `backend/app/models/__init__.py`, `backend/app/main.py`, customer account pages, requirements files and lockfile
- Test: `backend/tests/test_customer_auth.py`, `frontend/tests/customer-auth.test.tsx`

**Interfaces:**
- Produces: `hash_password(str)->str`, `verify_password(str,str)->bool`, `issue_session(db,user,request)->SessionGrant`, `get_current_user(request,db)->User`, `/api/v1/auth/customer/register|login|logout|me|password`.
- Produces frontend `authRequest<T>(path, init?)` with credentials and CSRF support.

- [ ] Write backend tests for normalized unique email, terms acceptance, optional phone, Argon2 hash, login failure, opaque session cookie, CSRF rejection, logout revocation, password change, and rate-limit response; write frontend tests for required registration fields and dashboard navigation.
- [ ] Run the focused backend/frontend tests; expect import/route failures for missing identity modules.
- [ ] Add identity tables, migration, password/session/rate-limit services, customer endpoints, typed client, forms, and dashboard profile shell.
- [ ] Run focused tests and the complete backend/frontend test suites; expect all pass.
- [ ] Run Ruff, ESLint, build, and `git diff --check`; commit `milestone 03: add secure customer authentication`.

### Task 4: Seller Registration and Login

**Files:**
- Create: `backend/app/auth/seller.py`
- Create: `backend/migrations/versions/0006_seller_identity.py`
- Create: `frontend/components/seller/seller-auth.tsx`
- Modify: identity models/schemas/dependencies, seller login/register pages, `frontend/lib/auth-api.ts`
- Test: `backend/tests/test_seller_auth.py`, `frontend/tests/seller-auth.test.tsx`

**Interfaces:**
- Consumes: Task 3 session/password interfaces.
- Produces: `SellerStatus`, `validate_gstin(str|None)->str|None`, `/api/v1/auth/seller/register|login|me`, and complete seller registration payload.

- [ ] Write tests for every required field, optional/valid/invalid GSTIN, experience enum, seller agreement, initial status, seller-only login, and responsive form copy.
- [ ] Run focused tests; expect missing seller endpoints/models.
- [ ] Implement seller profile/migration, registration and login APIs, form, logo upload reference, and status-aware seller session response.
- [ ] Run focused and complete suites, Ruff, lint, build, and `git diff --check`; expect exit 0.
- [ ] Commit `milestone 04: add separate seller onboarding and login`.

### Task 5: SMTP and Email Verification

**Files:**
- Create: `backend/app/notifications/outbox.py`
- Create: `backend/app/notifications/templates.py`
- Create: `backend/app/notifications/worker.py`
- Create: `backend/app/auth/tokens.py`
- Create: `backend/app/models/notifications.py`
- Create: `backend/migrations/versions/0007_verification_email_outbox.py`
- Create: `frontend/app/account/verify/page.tsx`
- Create: `frontend/app/account/forgot-password/page.tsx`
- Create: `frontend/app/account/reset-password/page.tsx`
- Modify: config, env templates, registration endpoints, main router
- Test: `backend/tests/test_email_verification.py`, `backend/tests/test_email_outbox.py`, `frontend/tests/account-verification.test.tsx`

**Interfaces:**
- Produces: `issue_one_time_token(db,user,purpose,ttl)->str`, `consume_one_time_token(db,raw,purpose)->User`, `enqueue_email(db,template,recipient,payload,dedupe_key)->EmailDelivery`, `deliver_due_email_ids(session_factory,limit)->DeliverySummary`.

- [ ] Write tests for digest-only single-use expiring tokens, resend throttling, welcome-after-verification, reset invalidation, deduplicated outbox, SMTP retry scheduling, and HTML/plain templates.
- [ ] Run focused tests; expect missing token/outbox modules.
- [ ] Implement token records, outbox, SMTP settings/worker, verification/reset APIs, account pages, and customer/seller verification templates.
- [ ] Run focused/full suites, Ruff, lint, build, and `git diff --check`; expect exit 0.
- [ ] Commit `milestone 05: add email verification and smtp outbox`.

### Task 6: Seller Categories and Approval

**Files:**
- Create: `backend/app/models/marketplace.py`
- Create: `backend/app/marketplace/categories.py`
- Create: `backend/app/marketplace/approvals.py`
- Create: `backend/migrations/versions/0008_seller_categories.py`
- Create: `frontend/components/seller/category-selector.tsx`
- Create: `frontend/components/admin/seller-approvals.tsx`
- Modify: seller registration, seed category taxonomy, admin page/main router
- Test: `backend/tests/test_seller_categories.py`, `backend/tests/test_seller_approval.py`, `frontend/tests/seller-categories.test.tsx`

**Interfaces:**
- Produces: `require_active_seller`, `/api/v1/seller/categories`, `/api/v1/admin/sellers/{id}/approve|reject|suspend|restore`, and approved `SellerCategory` membership.

- [ ] Write tests for at least one category, multi-select, request-only additions, hierarchy stability, activation gates, rejection reason, and admin notification.
- [ ] Run focused tests; expect missing memberships and approval routes.
- [ ] Implement memberships, PRD taxonomy seed, seller selector API/UI, admin approval API/UI, and audit events.
- [ ] Run focused/full suites and static checks; expect exit 0.
- [ ] Commit `milestone 06: add seller categories and approvals`.

### Task 7: Seller Dashboard

**Files:**
- Create: `backend/app/marketplace/dashboard.py`
- Create: `frontend/components/seller/seller-shell.tsx`
- Create: `frontend/components/seller/dashboard-overview.tsx`
- Modify: seller dashboard page and global CSS
- Test: `backend/tests/test_seller_dashboard.py`, `frontend/tests/seller-dashboard.test.tsx`

**Interfaces:**
- Consumes: `require_active_seller`.
- Produces: `/api/v1/seller/dashboard` returning real listing/order/job/inventory counts and the full seller navigation shell.

- [ ] Write ownership-scoped metric and non-static UI/navigation tests.
- [ ] Run focused tests; expect missing dashboard endpoint/component.
- [ ] Implement aggregate queries, typed response, authenticated dashboard loader, sidebar, loading/empty/error states.
- [ ] Run focused/full suites and static checks; expect exit 0.
- [ ] Commit `milestone 07: add seller dashboard with live metrics`.

### Task 8: Seller Product CRUD

**Files:**
- Create: `backend/app/marketplace/products.py`
- Create: `backend/migrations/versions/0009_seller_products.py`
- Create: `frontend/components/seller/product-list.tsx`
- Create: `frontend/components/seller/product-form.tsx`
- Create: `frontend/app/seller/products/[id]/edit/page.tsx`
- Modify: catalogue model/router, seller product pages, API types
- Test: `backend/tests/test_seller_products.py`, `frontend/tests/seller-products.test.tsx`

**Interfaces:**
- Produces: seller-scoped CRUD/duplicate/archive/submit endpoints, `ProductLifecycle`, immutable `seller_id`, and public query rule `(seller.active AND product.PUBLISHED)`.

- [ ] Write tests for enabled-category validation, required product data, ownership denial, lifecycle transitions, duplication, archive, moderation, and public visibility.
- [ ] Run focused tests; expect missing ownership/lifecycle behavior.
- [ ] Implement migration, seller CRUD APIs, moderation hook, list/form UI, and shared catalogue filtering.
- [ ] Run focused/full suites and static checks; expect exit 0.
- [ ] Commit `milestone 08: add seller-owned product lifecycle`.

### Task 9: Product Variants and Mockups

**Files:**
- Create: `backend/app/marketplace/mockups.py`
- Create: `backend/migrations/versions/0010_product_mockups.py`
- Create: `frontend/components/seller/variant-editor.tsx`
- Create: `frontend/components/seller/mockup-editor.tsx`
- Modify: product schemas/form, media upload validation, public product response
- Test: `backend/tests/test_product_mockups.py`, `frontend/tests/product-mockups.test.tsx`

**Interfaces:**
- Produces: `ProductMockup(view,color,variant_id,image,sort_order)`, seller-scoped variant/mockup CRUD, and variant-aware public gallery data.

- [ ] Write tests for SKU uniqueness, color/size/material variants, stock, multi-view/color mockups, image ownership/type validation, and another seller's denial.
- [ ] Run focused tests; expect missing mockup model/routes.
- [ ] Implement migration, routes, schemas, editor components, thumbnails, and gallery integration.
- [ ] Run focused/full suites and static checks; expect exit 0.
- [ ] Commit `milestone 09: add product variants and seller mockups`.

### Task 10: Printable-Area Configuration

**Files:**
- Create: `backend/app/marketplace/print_areas.py`
- Create: `backend/app/marketplace/templates.py`
- Create: `backend/migrations/versions/0011_print_area_dimensions.py`
- Create: `frontend/components/seller/print-area-editor.tsx`
- Modify: print-area model/schemas, product form, admin template module
- Test: `backend/tests/test_print_areas.py`, `frontend/tests/print-area-editor.test.tsx`

**Interfaces:**
- Produces: `PrintAreaGeometry` with normalized preview bounds and physical width/height/unit/DPI/bleed/safe margin; reusable category template copy API; `validate_layer_bounds(area,layer)` contract for Task 11.

- [ ] Write tests for geometry bounds, real dimensions, unique view/code, seller ownership, template copying, and cross-owner access denial.
- [ ] Run focused tests; expect schema/validation failures.
- [ ] Implement migration, geometry validator, seller/admin template APIs, and drag/resize configuration UI with numeric fallback controls.
- [ ] Run focused/full suites and static checks; expect exit 0.
- [ ] Commit `milestone 10: add printable area configuration`.

### Task 11: Live Customization Editor

**Files:**
- Create: `frontend/components/editor/design-state.ts`
- Create: `frontend/components/editor/design-canvas.tsx`
- Create: `frontend/components/editor/editor-toolbar.tsx`
- Create: `frontend/components/editor/product-editor.tsx`
- Modify: customize page, frontend dependencies/lockfile, product types, global CSS
- Test: `frontend/tests/design-state.test.tsx`, `frontend/tests/product-editor.test.tsx`

**Interfaces:**
- Consumes: product capabilities, variants, mockups, and print-area geometry.
- Produces: `DesignDocumentV1`, `designReducer(state,action)`, `serializeDesign(state)`, and editor actions for add/move/resize/rotate/delete/duplicate/reorder/undo/redo/view/variant.

- [ ] Write reducer tests for multiple text/images, transformations, duplication, ordering, undo/redo, bounds clamping, retained layers on color switch, independent views, and category capability controls.
- [ ] Run focused frontend tests; expect missing reducer/editor.
- [ ] Add Konva dependencies, implement the pure reducer first, then canvas/tool/property panels and apparel/mug/paper/engraving capability layouts.
- [ ] Run frontend tests, lint, and build; expect exit 0.
- [ ] Commit `milestone 11: add live multi-surface customization editor`.

### Task 12: Save and Reopen Designs

**Files:**
- Create: `backend/app/models/designs.py`
- Create: `backend/app/customization/documents.py`
- Create: `backend/app/customization/uploads.py`
- Create: `backend/app/customization/designs.py`
- Create: `backend/migrations/versions/0012_saved_designs.py`
- Create: `frontend/lib/design-api.ts`
- Modify: editor/account dashboard/storage adapter/main router
- Test: `backend/tests/test_saved_designs.py`, `backend/tests/test_artwork_uploads.py`, `frontend/tests/saved-designs.test.tsx`

**Interfaces:**
- Consumes: `DesignDocumentV1`, `validate_layer_bounds`.
- Produces: saved-design create/update/list/get APIs with optimistic `version`, private artwork upload/download APIs, and `loadDesign(id)->DesignDocumentV1`.

- [ ] Write tests for round-trip documents, customer ownership, seller/admin operational authorization, version conflicts, signatures for PNG/JPEG/WEBP, deceptive extension, size/resolution warning, traversal name, private storage, and cross-owner denial.
- [ ] Run focused tests; expect missing models/routes.
- [ ] Implement migration, document schema/validation, upload sniffing/metadata, authorized storage access, save/reopen UI, preview snapshot, and account design list.
- [ ] Run focused/full suites and static checks; expect exit 0.
- [ ] Commit `milestone 12: persist and reopen customer designs`.

### Task 13: Quantity Pricing and Promotions

**Files:**
- Create: `backend/app/marketplace/pricing.py`
- Create: `backend/migrations/versions/0013_promotions.py`
- Create: `frontend/components/seller/pricing-editor.tsx`
- Modify: existing pricing module/cart estimate, seller pricing page, schemas
- Test: `backend/tests/test_marketplace_pricing.py`, `frontend/tests/pricing-editor.test.tsx`

**Interfaces:**
- Produces: `calculate_line_price(PricingInput)->PricingBreakdown`, tier/promotion CRUD, one-best-promotion default, and preview quantities `[1,2,5,10,25,50,100]`.

- [ ] Write table tests for exact PRD ₹599/quantity-2/20%-off result, every tier boundary, gaps, overlaps, variant adjustment, expired/inactive rules, fixed/percentage discounts, print/design charges, stacking, and non-negative totals.
- [ ] Run focused tests; expect pricing/promotion failures.
- [ ] Implement exact-decimal engine, validation, migration, seller pricing API/UI, and replace old estimate path while keeping its response compatibility.
- [ ] Run focused/full suites and static checks; expect exit 0.
- [ ] Commit `milestone 13: add authoritative tier and promotion pricing`.

### Task 14: Product Detail Page

**Files:**
- Create: `frontend/components/marketplace/product-detail.tsx`
- Create: `frontend/components/marketplace/product-gallery.tsx`
- Create: `frontend/components/marketplace/purchase-panel.tsx`
- Modify: `/products/[slug]`, `/shop/[slug]`, catalogue response/types, global CSS
- Test: `frontend/tests/product-detail.test.tsx`, `backend/tests/test_public_products.py`

**Interfaces:**
- Consumes: published product, seller storefront summary, variants, mockups, print areas, tiers.
- Produces: canonical `/products/[slug]` detail experience and compatible `/shop/[slug]` route.

- [ ] Write tests for unpublished filtering, seller info, gallery views/zoom, variants, pricing, delivery prompt, customize link, bulk quote, related products, and mobile action ordering.
- [ ] Run focused tests; expect missing detail components/data.
- [ ] Implement backend response additions and desktop/mobile product detail components without copying third-party branding.
- [ ] Run full suites, lint, build, and `git diff --check`; expect exit 0.
- [ ] Commit `milestone 14: add marketplace product detail experience`.

### Task 15: Cart and Checkout Integration

**Files:**
- Create: `backend/app/fulfillment/payments.py`
- Create: `backend/migrations/versions/0014_checkout_snapshots.py`
- Modify: cart/order models, cart routes, checkout flow, cart view, auth dependencies, env templates
- Test: `backend/tests/test_checkout_integration.py`, `frontend/tests/checkout-integration.test.tsx`

**Interfaces:**
- Consumes: authenticated verified customer, saved design, pricing engine, inventory availability.
- Produces: claimed carts, design-linked `CartItem`, immutable `PricingSnapshot`, `PaymentProvider.create_checkout(order)->PaymentIntent`, development intent, Razorpay-ready provider boundary.

- [ ] Write tests for guest-cart claim, design survival, server repricing, unverified-customer block, wrong-owner design, address, multi-seller snapshots, payment intent, and failed/untrusted confirmation.
- [ ] Run focused tests; expect missing snapshot/provider behavior.
- [ ] Implement migration, cart claim/design association, verified checkout, provider boundary, development-only confirmation flag, and checkout UI payment-state disclosure.
- [ ] Run focused/full suites and static checks; expect exit 0.
- [ ] Commit `milestone 15: integrate saved designs with secure checkout`.

### Task 16: Confirmed Orders and Print Jobs

**Files:**
- Create: `backend/app/models/fulfillment.py`
- Create: `backend/app/fulfillment/confirmation.py`
- Create: `backend/app/fulfillment/exports.py`
- Create: `backend/migrations/versions/0015_print_jobs.py`
- Modify: payment endpoint/main router/order models/storage
- Test: `backend/tests/test_order_confirmation.py`, `backend/tests/test_production_exports.py`

**Interfaces:**
- Produces: `confirm_payment(db,VerifiedPaymentEvent)->ConfirmationResult`, one `PrintJob` per order item, state transition map, transparent PNG/specification PDF export metadata, authorized private assets.

- [ ] Write tests for success, failure, duplicate event, concurrent idempotency, multi-seller split, immutable seller/design snapshot, managed-stock decrement, made-to-order behavior, allowed/invalid transitions, output pixel dimensions/DPI, and separate front/back assets.
- [ ] Run focused tests; expect missing fulfilment models/service.
- [ ] Implement migration, transactional confirmation, uniqueness constraints, inventory conditional update, job/asset creation, transition service, and Pillow/reportlab-compatible export path.
- [ ] Run focused/full suites and static checks; expect exit 0.
- [ ] Commit `milestone 16: create idempotent print jobs from confirmed orders`.

### Task 17: Seller Print-Job Dashboard

**Files:**
- Create: `backend/app/fulfillment/seller_jobs.py`
- Create: `frontend/components/seller/print-job-list.tsx`
- Create: `frontend/components/seller/print-job-detail.tsx`
- Create: `frontend/app/seller/print-jobs/page.tsx`
- Create: `frontend/app/seller/print-jobs/[id]/page.tsx`
- Modify: seller shell/routes
- Test: `backend/tests/test_seller_print_jobs.py`, `frontend/tests/seller-print-jobs.test.tsx`

**Interfaces:**
- Consumes: authenticated active seller and print-job transition service.
- Produces: seller-scoped job list/detail/download/transition/problem-report APIs and print-friendly specification view.

- [ ] Write tests for tabs, filters, detail summary, authorized asset download, allowed transitions, problem report, and ID-swapped cross-seller denial.
- [ ] Run focused tests; expect missing routes/components.
- [ ] Implement seller job APIs/UI, preview, production downloads, specification sheet, and status actions.
- [ ] Run focused/full suites and static checks; expect exit 0.
- [ ] Commit `milestone 17: add seller print job operations`.

### Task 18: Printeze Admin Print-Job Monitoring

**Files:**
- Create: `backend/app/fulfillment/admin_jobs.py`
- Create: `frontend/components/admin/print-job-monitor.tsx`
- Modify: admin page/navigation/auth/audit events
- Test: `backend/tests/test_admin_print_jobs.py`, `frontend/tests/admin-print-jobs.test.tsx`

**Interfaces:**
- Produces: admin list/detail/download/escalation APIs with order/seller/category/status filters and audited private-data access.

- [ ] Write tests for complete marketplace visibility, filtering, seller ownership retention, authorized download, redacted customer fields in list responses, detail audit event, and escalation.
- [ ] Run focused tests; expect missing monitoring routes/UI.
- [ ] Implement APIs, monitor UI, filters, detail panel, escalation, and access logging.
- [ ] Run focused/full suites and static checks; expect exit 0.
- [ ] Commit `milestone 18: add central print job monitoring`.

### Task 19: Transactional Email Notifications

**Files:**
- Create: `backend/app/notifications/events.py`
- Create: `backend/app/notifications/order_templates.py`
- Modify: templates/outbox/worker, confirmation and job transitions, account/order pages
- Test: `backend/tests/test_order_notifications.py`, `frontend/tests/order-notifications.test.tsx`

**Interfaces:**
- Consumes: transactional outbox and confirmed-order/job events.
- Produces: seller new-order, customer confirmation, admin order/job, design attention, shipped/delivered/cancelled email and in-app notifications with dedupe keys.

- [ ] Write tests for exact recipients/subjects/data, authenticated links, no artwork attachment, duplicate-event suppression, SMTP retry, notification read state, and absence of secret/private URLs.
- [ ] Run focused tests; expect missing event templates/handlers.
- [ ] Implement event-to-outbox mapping, templates, notification APIs/UI, and worker command documentation.
- [ ] Run focused/full suites and static checks; expect exit 0.
- [ ] Commit `milestone 19: add order and fulfilment notifications`.

### Task 20: Development Seed Data

**Files:**
- Modify: `backend/seed.py`
- Create: `backend/tests/test_seed_marketplace.py`
- Modify: `README.md`

**Interfaces:**
- Produces: idempotent explicit development seed with four demo sellers, approximately 24 PRD products, variants, mockups, areas, tiers, promotions, and documented demo credentials.

- [ ] Write a test that runs seed twice and asserts stable counts/slugs, four named sellers, required products/categories, no production ratings/testimonials, and development-only refusal guard.
- [ ] Run focused test; expect absent seller marketplace seed data.
- [ ] Extend seed through service interfaces, generate only representative/local assets, and document explicit command and credentials.
- [ ] Run seed test/full suites/static checks; expect exit 0.
- [ ] Commit `milestone 20: seed realistic marketplace demonstrations`.

### Task 21: Responsive Design Refinements

**Files:**
- Modify: `frontend/app/globals.css`, account/seller/editor/product/admin components
- Create: `frontend/tests/responsive-layout.test.tsx`

**Interfaces:**
- Consumes: all completed frontend experiences.
- Produces: keyboard-accessible desktop/mobile layouts, collapsible mobile editor tools, sticky purchase actions, responsive dashboards, focus/status semantics.

- [ ] Write structural tests for landmarks, labels, focusable actions, mobile ordering hooks, editor tool disclosure, sticky actions, and color-independent status text.
- [ ] Run focused tests; expect missing responsive/accessibility hooks.
- [ ] Implement deep-green/neutral responsive CSS and semantic component refinements without excessive gradients, shadows, or generic dashboard styling.
- [ ] Run frontend tests, lint, production build, and inspect core pages at mobile/desktop breakpoints; expect no overflow or inaccessible controls.
- [ ] Commit `milestone 21: refine responsive marketplace experiences`.

### Task 22: Automated Tests and Regression Verification

**Files:**
- Create: `backend/tests/test_marketplace_scenarios.py`
- Create: `frontend/tests/marketplace-scenarios.test.tsx`
- Modify: `.github/workflows/ci.yml`, `README.md`, `docs/current-architecture.md`

**Interfaces:**
- Consumes: all milestone interfaces.
- Produces: full seller/customer/notification scenarios, regression gate, and final operational documentation.

- [ ] Add end-to-end service tests for the PRD Campus Prints seller scenario, customer customization/order scenario, and seller/admin notification scenario; add regressions for catalogue, navigation, cart, checkout, ownership, pricing, and mobile structure.
- [ ] Run new scenario tests and confirm they fail for any uncovered integration gap; implement only the missing integration wiring and rerun to green.
- [ ] Run `& .\backend\.venv\Scripts\ruff.exe check backend\app backend\migrations backend\seed.py backend\tests`; expect exit 0.
- [ ] Run `& .\backend\.venv\Scripts\python.exe -m pytest -q backend\tests`; expect all backend tests pass with zero failures.
- [ ] Run `npm test --prefix frontend`, `npm run lint --prefix frontend`, and `npm run build --prefix frontend`; expect exit 0 for each.
- [ ] Apply migrations to a fresh SQLite database and run the seed twice; expect successful upgrade and stable seeded counts.
- [ ] Update README and architecture documentation with endpoints, routes, migrations, SMTP variables, worker/seed/launch commands, demo credentials, tested integrations, external-credential limitations, artwork retention, and deployment requirements.
- [ ] Run `git diff --check`, inspect `git status`, and commit `milestone 22: complete marketplace regression verification`.

## Final Verification and Review

- Run the complete validation commands from Task 22 again after its commit and retain their fresh outputs.
- Generate the execution ledger and whole-branch review package against commit `7c140ab`.
- Request one independent whole-branch code review, fix all Critical/Important findings with RED-GREEN tests in a final local fix commit, and record deferred Minor findings.
- Confirm `git status --short` is clean, list the ordered local commits, and report that no push occurred.
