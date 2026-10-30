# Printezy.shop

A custom-printing marketplace for personalised products, gifts, and bulk orders. Customers can customise products and request design help; sellers manage catalogues and print jobs; staff manage marketplace operations and customer support.

Built with **Next.js 15 · React 19 · TypeScript · FastAPI · SQLAlchemy**.

> **Project status:** Local development includes demo commerce and simulated payments. The deployment workflow currently targets a limited-launch storefront. Full production checkout requires implementation of the live payment adapter as well as configured and verified external services; adding Razorpay credentials alone does not enable live checkout.

## Contents

- [Features](#features)
- [Architecture](#architecture)
- [Quick start](#quick-start)
- [Configuration](#configuration)
- [Accounts and administration](#accounts-and-administration)
- [Development and checks](#development-and-checks)
- [Deployment](#deployment)
- [Documentation](#documentation)

## Features

| Area | Capabilities |
| --- | --- |
| Storefront | Product discovery, categories, seller storefronts, personalised gifts, and bulk enquiry journeys |
| Customisation | Multi-view canvas editor, text and image artwork, print areas, mockups, and saved designs |
| Design assistance | Design requests, versioned proofs, feedback, and explicit customer approval |
| Commerce | Database-backed carts, server-calculated prices, quantity tiers, promotions, and order snapshots |
| Customer accounts | Email verification, order history, wishlists, saved designs, and notifications |
| Seller workspace | Seller applications, approval workflows, product variants, category access, orders, and print jobs |
| Administration | MFA-protected staff accounts, permissions, invitations, catalogue moderation, audit records, and refund authorisation records |
| Support | Persistent conversations, ticket queues, assignments, internal notes, and private attachments |
| Fulfilment | Seller-owned production jobs, artwork exports, order tracking, and transactional email outbox |

Refund authorisation records do not settle refunds with a payment provider. External payment and email delivery must be verified separately.

## Architecture

```text
Browser
  └─ Next.js storefront and customer / seller / staff workspaces
       └─ FastAPI API (/api/v1)
            ├─ SQLAlchemy + Alembic → SQLite locally / PostgreSQL for full production
            ├─ Artwork storage → local files / S3
            └─ Encrypted email outbox → notification worker → SMTP
```

| Layer | Technology |
| --- | --- |
| Frontend | Next.js App Router, React, TypeScript, Tailwind CSS |
| Product editor | Konva and React Konva |
| API | FastAPI, Pydantic Settings, Uvicorn |
| Persistence | SQLAlchemy 2, Alembic, SQLite, PostgreSQL via Psycopg |
| Authentication | Argon2 password hashing, sessions, staff MFA, role permissions |
| Verification | pytest, Ruff, TypeScript tests, ESLint, Playwright |
| Delivery | GitHub Actions, Next.js standalone output, SSH, systemd, Nginx |

```text
printeze-shop/
├─ frontend/
│  ├─ app/                 # Routes and layouts
│  ├─ components/          # Storefront, editor, seller, admin, and support UI
│  ├─ lib/                 # API clients, types, and client state
│  ├─ public/              # Images and bundled fonts
│  ├─ tests/               # Frontend tests
│  └─ scripts/             # Browser verification scripts
├─ backend/
│  ├─ app/                 # API domains, models, storage, and workers
│  ├─ migrations/          # Alembic schema migrations
│  ├─ tests/               # API and business-rule tests
│  └─ seed.py              # Development-only catalogue and seller seed
├─ deploy/                 # Server setup, deployment scripts, and Nginx config
├─ docs/                   # Architecture and operating guides
├─ .github/workflows/      # CI and production deployment
├─ .env.example            # Backend configuration template
├─ docker-compose.yml      # Optional local PostgreSQL service
├─ start-dev.ps1            # Windows development launcher
└─ stop-dev.ps1             # Stop launcher-owned services
```

## Quick start

### Prerequisites

- Git and access to this private repository.
- **Python 3.12**.
- **Node.js 22.13 or newer** and npm; CI uses Node.js 24.
- Windows PowerShell for the automated launcher.

### Windows: one-command startup

```powershell
git clone https://github.com/Ravi-Tiwari-23/printeze-shop.git
Set-Location printeze-shop
.\start-dev.ps1
```

The launcher creates the Python virtual environment and local environment files, installs dependencies, applies migrations, seeds the development catalogue, and starts both applications. Subsequent runs reuse the environment and install dependencies when dependency files change. AWS, S3, SMTP, and Razorpay credentials are not required for local startup.

| Service | Address |
| --- | --- |
| Storefront | http://localhost:3000 |
| API | http://localhost:8000 |
| Interactive API documentation | http://localhost:8000/docs |
| Health check | http://localhost:8000/health |

Press **Ctrl+C** in the launcher terminal to stop both services, or run `./stop-dev.ps1` from another PowerShell terminal.

If PowerShell blocks scripts, allow them for the current terminal session and retry:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\start-dev.ps1
```

### macOS / Linux: manual startup

From the repository root:

```bash
cp .env.example .env
cp frontend/.env.example frontend/.env.local
python3.12 -m venv backend/.venv
cd backend
.venv/bin/python -m pip install -r requirements-dev.txt
.venv/bin/python -m alembic upgrade head
.venv/bin/python seed.py
.venv/bin/python -m uvicorn app.main:app --reload --port 8000
```

In a second terminal, from the repository root:

```bash
cd frontend
npm ci
npm run dev
```

Run backend commands from `backend/` so the template's relative SQLite path resolves consistently. The development seed is idempotent and refuses to run outside development.

## Configuration

Copy templates rather than committing real configuration:

| File | Purpose |
| --- | --- |
| `.env.example` → `.env` | Backend environment, database, storage, email, and service settings |
| `frontend/.env.example` → `frontend/.env.local` | Browser-facing API and site URLs |

| Setting | Local default / purpose |
| --- | --- |
| `APP_ENV` | `development`; production enables stricter configuration checks |
| `DATABASE_URL` | `sqlite:///data/printeze_shop.db`; use PostgreSQL for full production |
| `FRONTEND_ORIGIN` | `http://localhost:3000`; exact allowed storefront origin |
| `SECRET_KEY` | Development placeholder; production requires a strong, stable secret |
| `STORAGE_BACKEND` | `local`; full production storage uses `s3` |
| `LOCAL_UPLOAD_DIR` | `local_uploads`, under the backend working directory |
| `NEXT_PUBLIC_API_URL` | `http://localhost:8000/api/v1` |
| `NEXT_PUBLIC_SITE_URL` | `http://localhost:3000` |
| `NEXT_PUBLIC_SUPPORT_EMAIL` | Optional verified support mailbox shown on submission failure |
| `SMTP_*` | Transactional email connection and sender configuration |
| `AWS_REGION`, `S3_PUBLIC_BUCKET`, `S3_PRIVATE_BUCKET` | S3 storage configuration |
| `RAZORPAY_*` | Reserved payment-provider settings; live adapter still required |
| `LIMITED_LAUNCH`, `NEXT_PUBLIC_LIMITED_LAUNCH` | Backend and frontend limited-launch controls; see deployment guide |

Variables prefixed with `NEXT_PUBLIC_` are visible to browsers and must never contain secrets. Local environment files, database contents, uploads, dependency directories, and build outputs are excluded from Git.

`docker compose up -d db` starts only the optional local PostgreSQL service, not the application. Update `DATABASE_URL` to use it and apply migrations before starting the API. The Compose credentials are for local development only.

## Accounts and administration

The development catalogue includes 27 representative products and four demo sellers. Demo seller credentials and optional support demo setup are documented in the [development and operations guide](docs/development-and-operations.md#development-marketplace-seed).

There is **no preset staff password or public admin registration**. After local setup, provision the first Super Admin interactively:

```powershell
Push-Location backend
& .\.venv\Scripts\python.exe -m app.admin.provision
Pop-Location
```

Save the one-time authenticator setup information securely, then sign in at `/admin/login`. Additional staff are invited through the admin workspace. Staff accounts require MFA; the legacy admin API key is development-only.

| Workspace | Route |
| --- | --- |
| Customer account | `/account` |
| Seller sign-in | `/seller/login` |
| Seller workspace | `/seller/dashboard` |
| Staff sign-in | `/admin/login` |
| Admin workspace | `/admin/dashboard` |
| Help centre / customer chat | `/help` / `/support/chat` |
| Support staff workspace | `/support/dashboard` |
| Bulk quote builder | `/quotes/new` |

To process transactional email after configuring SMTP, run the worker in a separate backend terminal:

```powershell
.\.venv\Scripts\python.exe -m app.notifications.worker
```

Use `--once` for a single processing pass. Keep `SECRET_KEY` stable: encrypted staff secrets and queued email payloads depend on it.

## Development and checks

From the repository root after installing dependencies:

```powershell
& .\backend\.venv\Scripts\ruff.exe check backend\app backend\migrations backend\seed.py backend\tests
Push-Location backend
& .\.venv\Scripts\python.exe -m pytest -q tests
Pop-Location
npm run lint --prefix frontend
npm test --prefix frontend
npm run build --prefix frontend
```

For browser checks, first start both development services, then:

```powershell
Push-Location frontend
npx playwright install chromium
npm run test:e2e
Pop-Location
```

Browser checks write screenshots under `.dev/browser`. See [UI verification](docs/frontend-ui-verification.md) for scope and details. VS Code tasks also provide **Development: Start all**, **Development: Stop all**, and **Workspace: Validate**.

GitHub Actions runs backend lint/tests/migration-and-seed checks and frontend lint/tests/builds on pushes to `main` and pull requests targeting `main`.

### Troubleshooting

| Symptom | Action |
| --- | --- |
| Port 3000 or 8000 is occupied | Stop the conflicting application, or use `stop-dev.ps1` for launcher-owned processes |
| Python cannot be found | Install Python 3.12 and confirm `py -3.12 --version` on Windows |
| Frontend cannot reach the API | Check the API health endpoint and `frontend/.env.local`, then restart Next.js |
| Database schema errors | Run `python -m alembic upgrade head` using the backend virtual environment from `backend/` |
| Email is not delivered locally | Configure SMTP and run the notification worker; queued messages are not proof of delivery |
| Production checkout is unavailable | Review limited-launch settings and the incomplete live payment adapter |

## Deployment

Read the [deployment guide](deploy/README.md) before promoting changes. The existing workflow deploys on pushes to **`prod`**, using GitHub Actions to build and SSH to install the application. Repository Actions secrets are configured separately and are not copied with Git history.

The current workflow enables **limited launch**, which disables checkout/payment creation and registration/email verification flows while allowing the storefront to operate with persistent SQLite and local storage. Full production commerce additionally requires a completed live payment adapter, PostgreSQL, private/public storage configuration, SMTP, HTTPS, backups, and external-service acceptance testing.

The backend readiness command validates configuration without contacting external services:

```powershell
Push-Location backend
& .\.venv\Scripts\python.exe -m app.core.readiness
Pop-Location
```

Passing local tests or readiness checks does not verify live payment settlement, email delivery, storage permissions, or infrastructure availability.

## Documentation

- [Current architecture](docs/current-architecture.md) — routes, models, trust boundaries, and known gaps.
- [Commerce architecture](docs/commerce-architecture.md) — commerce and design workflow details.
- [Development and operations](docs/development-and-operations.md) — detailed setup, demo accounts, staff provisioning, support behaviour, and release checklist. Historical phase notes should be read alongside the current deployment guide.
- [Production deployment](deploy/README.md) — limited launch, server setup, secrets, and recovery.
- [Frontend UI verification](docs/frontend-ui-verification.md) — browser workflows and visual QA.

## Repository access and licensing

This is a private project. No project-wide open-source licence is included. Bundled fonts retain their licence notices in `frontend/public/fonts/`.
