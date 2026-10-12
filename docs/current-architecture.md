# Current Printezy.shop Architecture

This document describes the implemented multi-vendor marketplace after milestones 1–22. The design rationale and ordered execution plan remain under `docs/superpowers/`.

## Runtime and deployment

- `frontend/` is a Next.js 15 App Router application using React 19 and responsive project CSS.
- `backend/` is FastAPI with SQLAlchemy 2 and Alembic. SQLite is the local default; PostgreSQL is the production target.
- `start-dev.ps1` prepares environment files, installs dependencies, migrates, seeds, and starts both runtimes.
- `.github/workflows/ci.yml` runs Ruff, pytest, migrations, a twice-run seed, frontend tests, ESLint, and a production build.
- `deploy/` contains nginx, systemd/server bootstrap, SSH deployment, and production setup material.

## Identity and trust boundaries

- Customer and seller registration/login use separate routes and role checks, password hashing, verified-email gates, server-side sessions, CSRF tokens, password reset tokens, and session revocation.
- Sellers must be email-verified, approved, and `ACTIVE` before seller operations. Category approvals and product moderation are independent controls.
- Shop Admin currently uses a constant-time `X-Admin-Key` comparison. Production must replace the development value; a role-based admin identity provider remains an external deployment decision.
- Customer artwork and production assets are private. Download endpoints re-check the authenticated customer, owning seller, or admin credential. Emails contain authenticated dashboard links, never private object URLs or attachments.

## Main API surfaces

All application routers are mounted below `/api/v1`.

| Area | Representative routes |
| --- | --- |
| Public catalogue | `/products/`, `/products/{slug}`, `/products/{slug}/price`, `/categories/`, `/collections/` |
| Customer identity | `/auth/customer/*`, `/auth/verify`, `/auth/password/*` |
| Seller identity and approval | `/auth/seller/*`, `/admin/sellers/*`, `/seller/categories` |
| Seller catalogue | `/seller/products`, `/seller/products/{id}`, variants, mockups, print areas, pricing and promotions |
| Customization | `/designs`, `/artwork`, seller/admin-authorized artwork downloads |
| Commerce | `/carts`, `/cart/claim`, `/cart/items`, `/orders`, `/payments/development/confirm` |
| Customer orders | `/account/orders`, `/account/orders/{id}` ownership-scoped tracking |
| Seller storefronts | `/stores/{seller-id-or-slug}` active profile and published products |
| Seller fulfilment | `/seller/print-jobs`, detail, asset download, transition and problem report routes |
| Admin fulfilment | `/admin/print-jobs`, filtered detail, audited download and escalation routes |
| Notifications | `/notifications`, `/notifications/{id}/read` plus the encrypted email outbox worker |

HTTP and validation failures use `{ "error": { "code", "message" } }`.

## Data and transaction flow

Products belong to approved sellers and categories. Variants, mockups, physical print areas, quantity tiers and promotions are relational records. Public catalogue queries expose only `PUBLISHED` products owned by active sellers, plus compatible legacy Printeze listings.

Customer customization is stored as a versioned design document. Checkout claims the anonymous cart into the verified customer session, re-prices every item on the server, validates design ownership, and snapshots product, design and pricing facts into order lines.

Verified payment confirmation is idempotent by provider event ID and order-item print-job uniqueness. In one database transaction it conditionally decrements tracked inventory, marks designs ordered, creates seller-owned print jobs and immutable events, generates private production assets/specifications, confirms the order, and queues deduplicated notifications. Job transitions use an explicit state map.

## Storage and retention

- Product imagery may be public. Local development uses `backend/local_uploads`; production defaults to configured private/public S3 buckets.
- Original customer artwork, saved designs, generated print files and specification sheets remain private and are served only through authorization checks or short-lived S3 redirects.
- Ordered design and production records are retained with the order for audit and fulfilment. Unordered customer artwork should be purged by an operator-defined retention job; 30 days after the last draft update is recommended. Completed-order assets should follow merchant tax/dispute retention requirements. No automatic destructive retention job is enabled by default.
- SMTP outbox payloads are encrypted at rest. After successful delivery the worker replaces the payload with a non-sensitive sent marker.

## Frontend experiences

- Navy/coral Printezy.shop brand system with reusable gift-box logos, generated application/Open Graph icons, responsive utility/header/category navigation, canonical category pages, and a reference-matched data-backed homepage.
- Anonymous Wishlist and cart counts retain the existing local cart/favourites keys and update from browser events; account-backed Wishlist synchronization remains Phase 2 work.
- Storefront discovery, product galleries, seller attribution, variants, tier pricing and related products.
- Multi-view customization with layer add/select/move/rotate, undo/redo and serialized saved designs.
- Verified customer checkout, saved-design dashboard and notification center.
- Separate seller portal for dashboard metrics, categories, products, mockups, print areas, pricing and print-job operations.
- Shop Admin catalogue management, seller approvals and audited marketplace print-job monitoring.
- Keyboard focus styles, labelled controls, responsive navigation, scrollable admin tables, collapsible mobile editor tools and mobile purchase actions.

## Migrations and operations

The current Alembic head is `0016_notification_dedupe`; it extends the original catalogue chain with customer/seller identity, verification outbox, seller marketplace records, mockups, print geometry, saved designs, promotions, checkout snapshots, print jobs and notification deduplication.

Development seed:

```powershell
Push-Location backend
& .\.venv\Scripts\python.exe -m alembic upgrade head
& .\.venv\Scripts\python.exe seed.py
Pop-Location
```

Email worker:

```powershell
Push-Location backend
& .\.venv\Scripts\python.exe -m app.notifications.worker
Pop-Location
```

## External credential limitations

Local development uses a simulated payment intent/confirmation endpoint and optional local storage. Live payment acceptance requires configured Razorpay credentials, signature-verified webhooks and production operational review. SMTP delivery requires a real provider. S3 delivery requires AWS credentials/buckets. DNS, Cloudflare, production database, monitoring and backup systems remain deployment infrastructure responsibilities.

## Verification

The regression gate covers customer/seller auth, ownership denial, category/listing moderation, mockups, print geometry, editor state, saved designs, pricing/promotions, checkout snapshots, payment idempotency, exports, seller/admin job access, notification deduplication/retry, development seed stability, responsive structure and the Campus Prints end-to-end scenario.

## References

- [Marketplace architecture specification](superpowers/specs/2026-10-12-printeze-marketplace-design.md)
- [Sequential milestone implementation plan](superpowers/plans/2026-10-12-printeze-marketplace.md)
