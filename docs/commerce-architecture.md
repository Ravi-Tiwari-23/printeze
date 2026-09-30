# Printeze Shop commerce architecture

## Applications

- `frontend/` is a Next.js 15 App Router application using React 19 and TypeScript. Server components fetch catalogue data; interactive catalogue, customiser, cart, checkout, and admin components call the FastAPI API.
- `backend/` is a FastAPI application using SQLAlchemy 2 and Alembic. Local development uses SQLite. Production uses the existing `DATABASE_URL` PostgreSQL/Neon-compatible configuration.
- `start-dev.ps1` installs pinned dependencies, applies migrations, runs the idempotent seed, and starts both applications.

## Security and authentication

- Public catalogue, design-request, bulk-quote, cart, and order endpoints live under `/api/v1`.
- Admin endpoints require the configured `X-Admin-Key` on the backend. The admin browser keeps this credential in component memory and does not persist or bundle it.
- Cart access uses a random opaque browser token. Only a SHA-256 digest is stored in the database.
- Customer artwork and design proofs are private storage objects. The public media route serves only keys in the `products/` namespace.
- Uploads are size-limited, MIME-limited, and content-validated. Product photos accept PNG and JPEG. Customer references may also accept PDF where the workflow allows it.

## Catalogue and pricing

- Categories, products, images, variants, bulk tiers, and print areas are normalized tables with foreign keys and validation constraints.
- Legacy product JSON columns remain temporarily for backwards-compatible reads and are populated by the seed, but storefront APIs prefer relational records.
- `app/catalog/pricing.py` is the authoritative price calculator used by price previews, cart writes, cart reads, and order creation.
- Catalogue filtering, sorting, and pagination run in SQL. Product detail reads one product and its eager-loaded catalogue relationships.

## Cart and orders

- `carts` and `cart_items` preserve selected variants and customisation metadata. The server ignores client prices and recalculates every line.
- `orders` and `order_items` preserve product and customisation snapshots. Order creation is idempotent for an existing awaiting-payment cart.
- Razorpay credentials remain configured but live payment initiation and webhook fulfillment are outside the current implementation.

## Storage

- Development stores files under `backend/local_uploads`.
- Production supports the existing S3 public and private bucket settings. Product media uses `products/{product_id}/...`; artwork and proofs remain in private namespaces.

## Existing integrations retained

- Database: `DATABASE_URL`
- Storage: `STORAGE_BACKEND`, `AWS_REGION`, `S3_PUBLIC_BUCKET`, `S3_PRIVATE_BUCKET`
- Payment configuration: `RAZORPAY_KEY_ID`, `RAZORPAY_KEY_SECRET`, `RAZORPAY_WEBHOOK_SECRET`
- Admin authorization: `ADMIN_API_KEY`
- Frontend/API origins: `FRONTEND_ORIGIN`, `NEXT_PUBLIC_API_URL`, `NEXT_PUBLIC_SITE_URL`
