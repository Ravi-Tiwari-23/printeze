# Printezy.shop

Responsive multi-vendor custom-printing marketplace built with Next.js, React, TypeScript, Tailwind CSS, FastAPI, SQLAlchemy, Alembic, and PostgreSQL for production.

See the [current architecture audit](docs/current-architecture.md) for the existing routes, modules, data model, trust boundaries, verified baseline, and marketplace implementation gaps.

## Windows local setup

1. Clone or open this repository in VS Code.
2. Ensure Python 3.12 and Node.js are installed.
3. Open a PowerShell terminal in the project root and run:

   ```powershell
   .\start-dev.ps1
   ```

4. Open [http://localhost:3000](http://localhost:3000).

The first run creates safe local environment files, installs missing dependencies, creates the SQLite database, applies Alembic migrations, seeds the demo commerce catalogue, and starts both applications. Later runs use the same command and skip dependency installation when lock files have not changed.

Press `Ctrl+C` in the startup terminal to stop both servers. From another terminal, you can also run:

```powershell
.\stop-dev.ps1
```

Local URLs:

- Storefront: [http://localhost:3000](http://localhost:3000)
- API: [http://localhost:8000](http://localhost:8000)
- API documentation: [http://localhost:8000/docs](http://localhost:8000/docs)
- Health check: [http://localhost:8000/health](http://localhost:8000/health)

If PowerShell blocks local scripts, run this once in the current terminal and then retry:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
```

## What the launcher manages

`start-dev.ps1` uses `backend\.venv\Scripts\python.exe` directly, so manual virtual-environment activation is unnecessary. It:

- verifies Python, Node.js, and npm;
- creates `backend\.venv` if it does not exist;
- creates `.env` and `frontend\.env.local` from their templates when missing;
- installs backend/frontend dependencies only when the requirements or package lock changes;
- creates `backend\data\printeze_shop.db` and `backend\local_uploads`;
- applies Alembic migrations and runs the idempotent demo seed;
- starts FastAPI and Next.js, waits for both health checks, and prints their URLs;
- records only its own process IDs and stops those processes when the script ends.

If port `3000` or `8000` is already occupied by an unrelated process, startup stops with a clear message rather than killing it.

## Local and production services

Local development uses SQLite at `backend\data\printeze_shop.db` and local files at `backend\local_uploads`. Neither directory’s generated contents are committed.

Production remains PostgreSQL-compatible. Set `DATABASE_URL` to the AWS RDS PostgreSQL connection string and set `APP_ENV=production`. The SQLAlchemy engine selects SQLite-specific connection options only for SQLite URLs; PostgreSQL continues to use the normal pooled driver configuration.

Storage selection is environment-aware:

- development defaults to `STORAGE_BACKEND=local`;
- production defaults to `s3` when `STORAGE_BACKEND` is omitted;
- S3 and Razorpay values are optional during local startup and can be supplied later.

No AWS, Cloudflare, S3, or Razorpay credentials are required to run the current local feature set.

## Storefront and custom design workflows

The seed script upserts by slug, so repeated starts do not duplicate records. The current catalogue contains 27 configurable products across mugs, apparel, caps, ID cards, magazines, flyers, brochures, gifts, and bulk solutions.

The storefront supports three journeys throughout the site:

- personal and single-product purchases;
- personalised gifting with messages, packaging and recipient details;
- bulk and institutional ordering with tier pricing and multi-product quotes.

Product pages offer text, photo, logo, final-artwork upload, and **Design It For Me** modes according to each product’s backend configuration. Browser previews use React state without an API request for each keystroke. Original uploads, browser previews, production artwork, and approved proofs remain separate.

Design requests support idea-only submissions, optional references, status tracking, immutable proof versions, customer feedback, and explicit customer approval before production. The complete local Shop Admin workspace is available at [http://localhost:3000/admin](http://localhost:3000/admin). Proof management remains available at [http://localhost:3000/shop-admin/design-requests](http://localhost:3000/shop-admin/design-requests). Sign in with a provisioned or invited MFA-enabled staff account. The legacy development key is not accepted in production.

The admin workspace manages products, categories, product photographs, variants, stock, print areas, customisation modes, bulk tiers, orders, design requests, and bulk requests. Storefront carts and orders are database-backed. The backend recalculates authoritative prices for every cart read, update, and order creation.

Useful routes include:

- `/personalised-gifts`, `/personalised-mugs`, `/custom-t-shirts`, `/custom-caps`;
- `/id-card-printing`, `/magazine-printing`, `/pamphlet-printing`;
- `/bulk`, `/bulk/schools-colleges`, `/bulk/corporate`, `/bulk/events`;
- `/quotes/new` for the six-step, multi-product quote builder.

## Useful VS Code commands

The repository includes recommended extensions, workspace settings, tasks, and debug configurations under `.vscode`.

- **Terminal → Run Task → Development: Start all** runs the same one-command launcher.
- **Terminal → Run Task → Development: Stop all** stops launcher-owned processes.
- **Terminal → Run Task → Workspace: Validate** runs Ruff, pytest, frontend tests, ESLint, and the production frontend build.
- **Run and Debug → FastAPI: Debug API** and **Next.js: Debug in Chrome** remain available for focused debugging after the first launcher run has prepared the environment.

## Environment files

The launcher creates these ignored local files when missing, then ensures their database, storage, and local URL values are suitable for development:

- `.env` for FastAPI, SQLAlchemy, local storage, and optional service settings;
- `frontend\.env.local` for `NEXT_PUBLIC_API_URL` and `NEXT_PUBLIC_SITE_URL`.

Templates are committed as `.env.example` and `frontend\.env.example`. Never commit local environment files or real credentials.

### Development marketplace seed

With `APP_ENV=development`, apply migrations and run the explicit idempotent seed:

```powershell
Push-Location backend
& .\.venv\Scripts\python.exe -m alembic upgrade head
& .\.venv\Scripts\python.exe seed.py
Pop-Location
```

The seed creates the 27 representative products and four approved sellers below. These accounts are local demonstrations only; all use password `DemoSeller2026!`.

| Shop | Email |
| --- | --- |
| Printezy Official | `official@demo.printeze.shop` |
| Campus Prints | `campus@demo.printeze.shop` |
| PrintCraft Studio | `studio@demo.printeze.shop` |
| Corporate Print Hub | `corporate@demo.printeze.shop` |

The command refuses to run outside development. It creates no fabricated ratings or testimonials.

Key production overrides:

| Variable | Purpose |
| --- | --- |
| `DATABASE_URL` | PostgreSQL/RDS SQLAlchemy URL |
| `APP_ENV=production` | Disables development API documentation |
| `SECRET_KEY` | Strong production-only application secret |
| `FRONTEND_ORIGIN` | Exact allowed storefront origin |
| `NEXT_PUBLIC_SUPPORT_EMAIL` | Optional verified, monitored mailbox shown only when ticket submission fails |
| `STORAGE_BACKEND=s3` | Selects production file storage |
| `AWS_REGION`, `S3_PUBLIC_BUCKET`, `S3_PRIVATE_BUCKET` | AWS storage settings |
| `RAZORPAY_KEY_ID`, `RAZORPAY_KEY_SECRET`, `RAZORPAY_WEBHOOK_SECRET` | Future payment integration settings |
| `ADMIN_API_KEY` | Development-only compatibility key; production administration requires staff MFA sessions |
| `SMTP_HOST`, `SMTP_PORT`, `SMTP_USERNAME`, `SMTP_PASSWORD` | Transactional email delivery |
| `ADMIN_NOTIFICATION_EMAIL` | Recipient for marketplace order and fulfilment alerts |

Run the retry-safe transactional email worker beside the API:

```powershell
Push-Location backend
& .\.venv\Scripts\python.exe -m app.notifications.worker
Pop-Location
```

Use `--once` for a single queue-processing pass in a scheduled job or deployment check.

## Checks

### Phase 4 — Admin control center

- [x] MFA-protected staff sign-in, expiring sessions, and session revocation.
- [x] Server-side role permissions, staff invitations, and audit records.
- [x] Seller decisions, catalogue moderation, print templates, marketplace orders, payment records, reports, and service settings.
- [x] Refund request and Super Admin authorization records; provider settlement remains a separate action.
- [x] Phase 5: persistent support chat, staff queues and ticket workflow.
- [x] Phase 6: notification hardening, local security checks and automated verification.
- [ ] External production acceptance: configure and validate live services before deployment.

Apply migrations and provision the first Super Admin interactively:

```powershell
Set-Location D:\printeze-shop\backend
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m app.admin.provision
```

The command prompts for email and password, and prints a one-time authenticator setup URI. Store it securely, add it to your authenticator, and sign in at `/admin/login`. There is no public admin registration or preset staff password. Provisioning refuses to create a second Super Admin. Use `/admin/dashboard` → Staff to invite additional staff, choose their roles/permissions, suspend access, or revoke sessions. Invitations expire after 48 hours, are single-use, and are delivered through the existing encrypted email outbox. Run the existing notification worker after configuring SMTP.

Staff MFA secrets and invitation email payloads use the existing `SECRET_KEY` encryption; configure a strong stable secret before production provisioning. Changing it without migrating encrypted records invalidates authenticator secrets and queued email payloads. Staff sessions last 12 hours and require both password and a fresh authenticator code. Permission changes revoke existing sessions.

The old admin API key is accepted only in development for local tools and legacy tests, and never overrides staff-session permissions. Production rejects API-key authentication. `/admin/catalogue` uses staff sessions to access existing catalogue tools. `/support/dashboard` provides support activity. Refund authorization does not claim payment settlement or modify paid orders; complete approved refunds through the payment provider. No production refund or SMTP transaction was performed during implementation.

### Phases 5–6 — Support and release readiness

Customer entry: `/help` and `/support/chat`. Staff entry: `/support/login` and `/support/dashboard`. Invite Support Agents/Managers through Admin → Staff; MFA is required and there is no public staff signup. Customers must sign in to protect conversation ownership. Offline conversations become tickets automatically; acknowledgements enter the encrypted email outbox, not a simulated delivered state.

Chat uses authenticated three-second polling with automatic reconnection, persistent messages, timestamps, read receipts, typing and private PNG/JPEG/PDF attachments (20 MB maximum). Staff presence expires after 60 seconds without a heartbeat. Agents explicitly select availability; working hours are informational, not an automatic scheduler. Only the assigned agent or a support manager can read/reply to a conversation. Unassigned queue summaries are visible to support staff; claiming is atomic. Internal notes and their attachments are never exposed to customers. Managers can assign, reopen and view actual status totals; agents can categorize, prioritize, escalate and resolve tickets. Saved replies are private to each agent. Long queues show the newest 200 conversations and history displays the latest 500 messages; older records remain in the database.

Run locally (separate PowerShell terminals for API, frontend and optional email worker):

```powershell
Set-Location D:\printeze-shop\backend
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000
```

```powershell
Set-Location D:\printeze-shop\frontend
npm run dev
```

```powershell
Set-Location D:\printeze-shop\backend
# Optional development demo; never allowed in production. Does not send email.
.\.venv\Scripts\python.exe -m app.support.seed
# Run only after configuring your intended SMTP recipient/delivery environment.
.\.venv\Scripts\python.exe -m app.notifications.worker --interval 15
# Non-network configuration validation; exits 1 until production settings are complete.
.\.venv\Scripts\python.exe -m app.core.readiness
```

The demo customer is `support-demo@example.com` / `LocalSupportDemo2026!`, development-only. It creates clearly labelled conversations without reviews, orders, payments or staff credentials. The existing `python seed.py` supplies development products, sellers, variants, templates and tiers.

Release checklist (no automatic deployment):

- Configure `APP_ENV=production`, an exact HTTPS `FRONTEND_ORIGIN`, PostgreSQL `DATABASE_URL`, and a unique random `SECRET_KEY` (40+ characters; retain it securely for encrypted data).
- Configure `SMTP_HOST`, `SMTP_PORT`, `SMTP_USERNAME`, `SMTP_PASSWORD`, `SMTP_FROM_EMAIL`, `SMTP_USE_TLS=true`, `SUPPORT_EMAIL`, and `ADMIN_NOTIFICATION_EMAIL`. Verify the `printezy.shop` sending domain, SPF/DKIM/DMARC and actual inbox delivery. No secrets belong in Git.
- Configure distinct public/private S3 buckets, least-privilege IAM, private access and lifecycle/retention rules. Uploaded support files are private and downloaded as attachments; deploy a malware scanning/quarantine policy before accepting untrusted production files at scale.
- Configure live Razorpay keys and webhook secret; validate captured-payment signatures, retry/idempotency and a real controlled end-to-end order. Never rely on the frontend payment callback alone.
- Apply migrations, provision the first administrator, verify MFA and invited role boundaries, run the outbox worker under a service supervisor, and test TLS/CORS/session behavior on the actual domains. API production startup refuses incomplete configuration.
- Configure reverse-proxy/distributed rate limits (application counters are per-process), request-size limits, backups with a tested restore, HTTPS/HSTS, log retention, monitoring and alerts for failed/stalled deliveries and production exceptions.
- The outbox atomically claims work to prevent concurrent duplicate delivery and uses stable Message-ID values. SMTP cannot guarantee exactly-once delivery after connection loss. Inspect `SENDING`/`UNCERTAIN`/`FAILED` deliveries and provider logs before manually requeueing; do not blindly reset them. Retries stop after eight failed attempts. Error records exclude SMTP exception text to avoid leaking credentials.
- Complete browser/device and accessibility acceptance on mobile/tablet/desktop, live SMTP and provider checks. Local tests do not certify external infrastructure. Do not run development seeders against a production database.

Manual validation commands, when needed:

```powershell
& .\backend\.venv\Scripts\ruff.exe check backend\app backend\migrations backend\seed.py backend\tests
Push-Location backend
& .\.venv\Scripts\python.exe -m pytest -q tests
Pop-Location
npm run lint --prefix frontend
npm test --prefix frontend
npm run build --prefix frontend
npm run test:e2e --prefix frontend
```

GitHub Actions runs equivalent backend and frontend checks on pull requests targeting `main` and pushes to `main`. Pushes to `prod` run checks, build the frontend on the GitHub runner, and deploy the prebuilt runtime over SSH. See [production deployment setup](deploy/README.md) for secrets and systemd services.

The storefront browser checks require both local services and Playwright Chromium
(`npx playwright install chromium` from `frontend`). They exercise local customer,
wishlist, saved-design and cart flows and save screenshots under `.dev/browser`.
See [reference UI verification](docs/frontend-ui-verification.md) for details.

## Current scope

The application now includes separate verified customer and seller identities, seller approval/category/listing workflows, relational variants and mockups, physical print areas, a multi-view editor with saved designs, authoritative tier/promotion pricing, secure checkout snapshots, idempotent payment confirmation, seller-owned print jobs and production exports, seller/admin fulfilment dashboards, transactional email/in-app notifications, realistic development sellers/products, and responsive marketplace interfaces.

Local payment confirmation remains a development simulator. Live acceptance requires Razorpay credentials plus a signature-verified production webhook. SMTP, S3, PostgreSQL/RDS, DNS/Cloudflare, monitoring and backups require external production credentials and infrastructure. Production administration now requires an invited staff account, MFA and backend permissions; legacy API keys are development-only.

Private customer artwork is never emailed or exposed as a public URL. Ordered assets remain attached to order/fulfilment records; operators should schedule deletion of abandoned draft artwork after their chosen retention window (30 days is recommended). See [current architecture](docs/current-architecture.md) for routes, retention and operational boundaries.
