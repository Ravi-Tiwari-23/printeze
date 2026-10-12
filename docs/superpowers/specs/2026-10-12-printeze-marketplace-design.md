# Printeze Marketplace Implementation Design

**Date:** 2026-10-12

**Source:** Master PRD supplied by the project owner

**Status:** Approved design direction; implementation specification

## Purpose

Extend the existing Printeze Shop repository into a production-oriented multi-vendor custom-printing marketplace without replacing working catalogue, cart, checkout, storage, design-assistance, administration, or deployment code. Customer, seller, and platform-admin journeys must be distinct; prices and authorization must remain authoritative on the backend; saved artwork must survive through checkout and fulfilment; and each confirmed seller order item must create an independently owned print job.

The work will follow the PRD's 22-step implementation order. Each milestone will end in a verified local Git commit. No commit will be pushed by the implementation workflow.

## Existing Architecture and Constraints

The repository is a modular monolith:

- Next.js App Router, React, TypeScript, and project CSS provide the storefront and current admin interface.
- FastAPI exposes versioned JSON APIs.
- SQLAlchemy and Alembic provide persistence and migrations, using SQLite locally and PostgreSQL in production.
- The existing catalogue already includes products, categories, variants, images, bulk tiers, print areas, carts, orders, design requests, uploads, seed data, and admin endpoints.
- The storage adapter supports private local development storage and S3 configuration.
- Existing development scripts, CI, deployment configuration, public catalogue routes, cart-token flow, and design-assistance workflow must remain operational.

The implementation will extend these structures rather than create parallel catalogues or replace the current application. Historical order records will not cascade-delete with mutable catalogue or seller data.

## Chosen Approach

Use the existing FastAPI/Next.js modular monolith and divide new backend behavior into focused modules for identity, sellers, marketplace products, designs, pricing, fulfilment, and notifications. This approach has the lowest integration risk and keeps local Windows development simple.

Rejected alternatives:

1. Rebuilding the application would violate the PRD and discard functioning commerce code.
2. Splitting services now would add deployment, transaction, and consistency overhead without a current scaling requirement.
3. Creating seller-only product or order stores would duplicate existing concepts and disconnect marketplace listings from the public catalogue.

## Identity, Authentication, and Authorization

A `User` identity owns a unique normalized email, password digest, role, email-verification state, session version, timestamps, and account status. Customer and seller-specific fields live in `CustomerProfile` and `SellerProfile`. Platform administrators use the same identity boundary with an admin role; the existing development admin key remains only as a migration-compatible development mechanism until protected admin sessions are introduced.

Passwords use a modern adaptive password hash. Login creates an opaque, random server-side session whose digest is stored in the database; the browser receives only a secure, HTTP-only, same-site cookie. State-changing cookie-authenticated requests require a CSRF token. Registration, login, verification resend, forgot-password, and reset-password endpoints are rate limited. Logout revokes the active session, and password changes invalidate older sessions.

Email verification and password-reset tokens are random, single-use, time-limited values. Only token digests are stored. Customer, seller, and admin authorization dependencies enforce roles and resource ownership at the API boundary. Unverified customers may browse and save draft work but may not confirm a paid order. Seller publishing requires verified email and `ACTIVE` approval status.

## Seller Onboarding and Categories

Seller registration creates a user, seller profile, and requested category memberships in one transaction. GSTIN remains optional and is format-validated only when supplied. Status progresses through `PENDING_EMAIL_VERIFICATION`, `PENDING_APPROVAL`, and `ACTIVE`, with explicit `SUSPENDED` and `REJECTED` states. Verification moves the seller to pending approval and creates an admin notification; only an admin decision can activate publishing.

The existing category table remains the shared taxonomy and is seeded with the PRD hierarchy. Seller-category membership records retain approval state so sellers can request new categories without gaining immediate listing rights. Category changes do not delete or invalidate historical product associations.

## Seller Products and Public Catalogue

Existing products gain immutable seller ownership for marketplace listings, lifecycle status, production lead time, shipping attributes, and category-specific capabilities. The lifecycle is `DRAFT`, `PENDING_REVIEW`, `PUBLISHED`, `REJECTED`, or `ARCHIVED`. Seller APIs always scope reads and mutations to the authenticated seller. Only products owned by an active seller and in `PUBLISHED` state are returned publicly.

Variants, media, inventory, mockups, and print areas extend existing models. Mockups identify view and color variant. Print areas use normalized preview coordinates plus real-world width, height, unit, target DPI, bleed, and safe-margin metadata. Ready-made category templates can be copied into seller products. Public listings remain in the shared catalogue and seller storefront rather than a disconnected seller catalogue.

## Customization Architecture

The editor uses a structured, versioned design document rather than treating a preview screenshot as production artwork. A saved design contains product, seller, selected variant, color, size, document version, preview reference, approval state, and one canvas per printable view. Each canvas contains ordered text or image layers with normalized position, dimensions, rotation, style, asset reference, and print-area ownership.

The browser editor provides multiple text and image objects, selection, move, resize, rotate, delete, duplicate, layer ordering, undo/redo, and independent front/back/side state. Product capabilities decide which controls appear for apparel, mugs, paper products, pendants, bracelets, and artwork-only products. Color or variant switches change the mockup without discarding layers.

Bounds are validated in both browser and backend. Uploads are content-checked server-side, size-limited, privately stored, and retain original dimensions. PNG, JPEG, and WEBP are accepted initially; SVG is rejected until a dedicated sanitizer is present. Resolution warnings are based on physical output size and configured DPI. Saved designs are owner-readable and reopenable.

Production export converts the versioned design document into per-view output at seller-configured real dimensions. Raster output is transparent PNG at target DPI; a specification PDF records product, variant, areas, dimensions, bleed, safe margins, and source assets. Original uploads remain authorized private assets. Curved mug previews remain visual only; their bounded flat wrap canvas is the production source.

## Pricing, Inventory, Cart, and Checkout

Pricing is a deterministic backend service. It selects variant price, selects exactly one non-overlapping quantity tier, applies the best eligible non-stackable seller promotion by default, adds customization/print-area/design-service charges, then reports taxes and shipping separately. Currency is represented with exact decimals and persisted snapshots. Invalid ranges, negative totals, and ambiguous overlaps are rejected.

Inventory supports fixed stock, made-to-order, availability, and low-stock thresholds. Fixed-stock confirmation uses a database transaction and conditional stock update so concurrent confirmations cannot oversell. Draft cart operations may show availability but do not permanently reserve stock.

Cart items reference saved designs, product, seller, variant, quantity, and a server-generated pricing snapshot. Checkout requires an authenticated, verified customer for order confirmation. Existing guest carts can be claimed after login. Multi-seller checkout creates one order with seller-owned order-item snapshots.

The repository currently has no live payment processor. The implementation therefore defines a payment-provider boundary, signed webhook/event contract, idempotency keys, and a development-only confirmation provider. Razorpay configuration can implement the same boundary, but production payment is not represented as live until real credentials and webhook verification have been exercised. A failed or unverified payment never confirms an order or creates print jobs.

## Orders and Print Jobs

Trusted payment confirmation runs an idempotent transaction that marks the order confirmed, snapshots approved design revisions, decrements managed inventory, and creates one seller-owned print job per eligible order item. Multi-seller orders therefore generate separately authorized jobs while remaining visible to platform administrators.

Print-job status transitions follow an explicit state machine from `NEW` through design review, production, quality, packing, shipping, delivery, and completion, with cancellation only from allowed states. Seller endpoints always scope jobs to the authenticated seller. Admin endpoints expose all jobs with filtering and audited access. Customer tracking exposes only customer-safe progress.

Each job links immutable order, seller, product, variant, pricing, customization summary, design revision, and production assets. Download endpoints authorize every request and never expose unrestricted private storage URLs.

## Email and Notifications

SMTP settings come exclusively from environment variables. Email rendering produces branded HTML and equivalent plain text. An email outbox table records template, recipient, deduplication key, payload, attempts, next-attempt time, and delivery status. Application transactions enqueue messages; a background worker sends and retries them without blocking registration or checkout.

Verification, welcome, password reset, seller acknowledgement/approval/rejection, seller new-order, customer confirmation, admin marketplace-order, design-attention, shipping, delivery, cancellation, and escalation templates use the same delivery service. Unique event/template/recipient keys prevent duplicates. Emails link to authenticated pages and never attach private customer artwork.

## Frontend Routes and Experiences

The implementation adds working routes for:

- `/account`, `/account/customer/login`, `/account/customer/register`, and `/account/customer/dashboard`
- `/seller/login`, `/seller/register`, `/seller/dashboard`, `/seller/products`, `/seller/products/new`, `/seller/orders`, `/seller/print-jobs`, `/seller/pricing`, and `/seller/inventory`
- `/products/[slug]` and `/products/[slug]/customize`, while retaining compatibility with the current `/shop/[slug]` route
- `/stores/[seller-slug]`
- protected admin modules for seller approvals, product moderation, print jobs, customers, notifications, and email delivery

The current deep-green, white, and neutral visual language remains. Dashboards use real API data. Mobile layouts use compact navigation, full-width editor previews, collapsible tools, and sticky purchase actions. Accessibility includes labelled fields and controls, keyboard-reachable editor actions, visible focus, status announcements, and color-independent state indicators.

## Error Handling, Auditing, and Privacy

APIs retain the existing structured error envelope and add stable error codes for authentication, authorization, validation, pricing, inventory, payment, and state-transition failures. Transactions roll back partial registration, checkout, confirmation, and fulfilment changes. Security-sensitive events and admin decisions create audit records without logging credentials, tokens, full payment data, or artwork content.

Private artwork is available only to its customer owner, the assigned seller for an active operational purpose, and authorized platform administrators. The application documents retention and deletion behavior. Filenames are generated server-side; upload content and declared MIME type must agree; SVG is not accepted initially; and all user text renders through React escaping.

## Testing and Verification

Every behavior-changing milestone follows test-driven development: add a failing test, confirm the expected failure, implement the smallest complete behavior, run focused tests, and run the relevant full suites before committing. Backend tests cover identities, ownership, state transitions, pricing, inventory, uploads, order confirmation, print-job idempotency, and email outbox behavior. Frontend tests cover routing, forms, dashboard data, editor persistence, variant retention, view independence, validation warnings, pricing displays, and responsive navigation.

The final regression milestone runs Ruff, the complete backend test suite, frontend tests, ESLint, and the production Next.js build. End-to-end scenarios cover seller onboarding/product publication, customer customization/checkout, and seller/admin fulfilment. Capabilities that require external SMTP, payment, or object-storage credentials are reported separately from locally verified adapter behavior.

## Sequential Milestones and Commit Contract

The local commit sequence follows the PRD exactly:

1. Repository architecture audit and documentation
2. Account routing repair
3. Customer registration and login
4. Seller registration and login
5. SMTP and email verification
6. Seller categories and approvals
7. Seller dashboard
8. Seller product CRUD
9. Product variants and mockups
10. Printable-area configuration
11. Live customization editor
12. Save and reopen designs
13. Quantity pricing and promotions
14. Product detail page
15. Cart and checkout integration
16. Confirmed orders and print-job generation
17. Seller print-job dashboard
18. Printeze admin print-job monitoring
19. Email notifications
20. Development seed data
21. Responsive design refinements
22. Automated tests and regression checks

Commit subjects use `milestone NN: <outcome>`. A milestone is not committed until its named tests and relevant regression suite pass. Documentation for this approved architecture precedes milestone 1 as `docs: define marketplace implementation architecture`. No push, force-push, history rewrite, or remote mutation is part of this work.

## Completion Reporting

The final handoff will enumerate architecture, completed features, changed files, migrations, endpoints, customer/seller/admin routes, customization and print-job design, SMTP variables, seed command, demo credentials, launch commands, verification results, remaining limitations, and production deployment requirements. It will distinguish locally tested behavior from integrations requiring real external credentials.
