# Current Printeze Shop Architecture

This audit captures the repository baseline before the multi-vendor marketplace implementation. It describes the code at commit `b9c6071`; the implementation design and milestone plan are separate documents under `docs/superpowers/`.

## Runtime and deployment

- `frontend/` is a Next.js 15 App Router application using React 19, TypeScript, project CSS, and server-rendered catalogue pages.
- `backend/` is a FastAPI application using SQLAlchemy 2 and Alembic. SQLite is the local default; PostgreSQL is the production target.
- `start-dev.ps1` creates local environment files, prepares `backend/.venv`, installs dependencies when lock inputs change, applies migrations, seeds data, and starts the API and frontend.
- `docker-compose.yml` provides PostgreSQL 16 for development or integration use.
- `.github/workflows/ci.yml` validates the application. `.github/workflows/cd.yml` builds and deploys the frontend and backend configuration for the `prod` branch.
- `deploy/` contains nginx, server bootstrap, deployment, host-key, and GitHub-secret setup assets.

## Backend modules and routes

`backend/app/main.py` mounts all current routers below `/api/v1` and provides `/health`.

| Module | Prefix and behavior |
| --- | --- |
| `catalog/router.py` | `/products/`, `/products/{slug}`, and `/products/{slug}/price` public catalogue and price estimates |
| `catalog/commerce.py` | `/collections/`, `/bulk-solutions/`, and `/categories/` public merchandising data |
| `catalog/cart.py` | `/carts`, `/cart`, `/cart/items`, and `/orders` token-backed cart and staged order creation |
| `catalog/designs.py` | `/design-requests` uploads, requests, attachments, messages, status reads, and approval |
| `catalog/quotes.py` | `/quotes/` bulk inquiry creation |
| `catalog/admin.py` | `/admin/design-requests` review and proof operations |
| `catalog/product_admin.py` | `/admin/products`, categories, dashboard, orders, bulk requests, and design-request status administration |
| `catalog/media.py` | `/media/{key}` local development media delivery |

HTTP and validation errors use the shared `{ "error": { "code", "message" } }` envelope.

## Existing data model

All baseline models are currently in `backend/app/models/catalog.py`:

- Catalogue: `Category`, `Product`, `ProductVariant`, `ProductImage`, `BulkPriceTier`, and `PrintArea`.
- Commerce: `Cart`, `CartItem`, `Order`, and `OrderItem`.
- Bulk merchandising: `BulkInquiry`, `BulkInquiryItem`, `ProductCollection`, and `BulkSolution`.
- Design assistance: `DesignRequest`, `DesignRequestAttachment`, `DesignVersion`, and `DesignMessage`.

The catalogue already supports relational variants, stock quantities, images, price tiers, print-area position JSON, product capability/configuration JSON, collections, gifts, and customization modes. Cart/order pricing is recalculated by backend code, but the baseline order is only an awaiting-payment record and has no verified payment or print-job lifecycle.

## Migration chain

The migration order is:

1. `0001_catalog`
2. `0002_commerce_design`
3. `e0b950e98d58` relational catalogue
4. `0003_product_image_crop`
5. `0004_normalize_legacy_uuids`

Marketplace work must extend this chain and remain compatible with both SQLite and PostgreSQL.

## Storage and trust boundaries

- `backend/app/core/storage.py` chooses local or S3 storage from configuration and exposes media URL/existence behavior.
- Development uploads live under ignored `backend/local_uploads/`; generated SQLite data lives under ignored `backend/data/`.
- Product images can be public. Customer artwork and future production assets require authenticated private-download routes rather than unrestricted public URLs.
- Cart authorization currently uses the opaque token returned by `POST /api/v1/carts`, stored in browser local storage and sent as `X-Cart-Token`.
- Shop Admin currently compares `X-Admin-Key` with `ADMIN_API_KEY` using a constant-time comparison. The development default is `local-development-admin`; production must replace it. Role-secured admin sessions are not present in the baseline.
- CORS currently permits the configured frontend origin and the content, CSRF, admin-key, and cart-token headers.

## Frontend routes

The baseline contains:

- Storefront: `/`, `/shop`, `/shop/[slug]`, `/cart`, and `/checkout`.
- Personalization collections: `/personalised-gifts`, `/personalised-mugs`, `/custom-t-shirts`, `/custom-caps`, and `/gifts/[slug]`.
- Print services: `/id-card-printing`, `/magazine-printing`, and `/pamphlet-printing`.
- Bulk: `/bulk`, `/bulk/[segment]`, and `/quotes/new`.
- Design assistance: `/design-requests/[reference]` and `/shop-admin/design-requests`.
- Administration: `/admin`.
- Metadata: `/robots.txt` and `/sitemap.xml`.

The header exposes account, wishlist, cart, tracking, and search affordances, but the baseline has no `/account` page. Customer and seller authentication, dashboards, seller storefronts, canonical `/products/[slug]` pages, and a dedicated canvas editor are absent.

## Existing working journeys

- Public catalogue search, category/collection discovery, product detail, configurable variants, tier estimates, and related merchandising.
- Browser-side text/image preview and basic scale/offset/rotation controls.
- Local/S3-aware artwork upload and human design-assistance requests with proof versions, messages, revision, and approval.
- Token-backed carts, gift metadata, server-recalculated totals, address capture, and awaiting-payment order creation.
- Admin catalogue CRUD, category CRUD, image management, variant/stock/print-area configuration, request management, and basic metrics.
- Idempotent development catalogue seed with 27 products.

## PRD gaps at baseline

- No customer or seller identity, password, verified email, secure session, password reset, role authorization, or authentication rate limiting.
- No seller profile, category membership/approval, seller-owned listing lifecycle, public seller storefront, or seller dashboards.
- No structured multi-object, multi-view design document, undo/redo canvas, reopenable saved design, physical-dimension export, or private authorized artwork model.
- No seller promotion model or explicit best-promotion/stacking engine.
- No verified payment event, inventory-safe confirmation, print job, production asset, job state machine, or seller/admin fulfilment dashboard.
- No SMTP outbox, retry worker, branded transactional templates, delivery log, or in-app notification model.
- No end-to-end seller/customer/fulfilment scenario tests.

## Baseline verification

Verified on 2026-10-12 before marketplace code changes:

- Ruff: passed.
- Backend pytest: 11 passed, with two existing dependency/serialization warnings.
- Frontend tests: 2 passed.
- ESLint: passed.
- Next.js production build: passed and generated 20 routes.

Run backend tests from the backend directory so Python resolves the `app` package:

```powershell
& .\backend\.venv\Scripts\ruff.exe check backend\app backend\migrations backend\seed.py backend\tests
Push-Location backend
& .\.venv\Scripts\python.exe -m pytest -q tests
Pop-Location
npm test --prefix frontend
npm run lint --prefix frontend
npm run build --prefix frontend
```

Running `python -m pytest backend/tests` from the repository root fails collection because the baseline project is not installed as a package and `backend` is not added to `PYTHONPATH`.

## Implementation references

- [Marketplace architecture specification](superpowers/specs/2026-10-12-printeze-marketplace-design.md)
- [Sequential milestone implementation plan](superpowers/plans/2026-10-12-printeze-marketplace.md)
