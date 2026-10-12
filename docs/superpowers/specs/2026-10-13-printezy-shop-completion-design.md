# Printezy.shop Completion Design

**Date:** 2026-10-13

**Status:** Approved design direction; awaiting written-spec review

## Purpose

Complete the existing Printezy.shop modular monolith as a production-oriented, responsive, multi-vendor customizable-printing marketplace. Preserve the working FastAPI, Next.js, SQLAlchemy, Alembic, storage, catalogue, customization, checkout, seller, fulfilment, notification, and deployment foundations. Use the supplied navy-blue, coral-red, and white reference image as the visual authority without reproducing its unverified customer counts, shipping promises, ratings, discounts, or delivery guarantees.

Work will be delivered natively in five phases, with one verified Git commit per phase. No changes will be pushed or deployed automatically.

## Existing Baseline

The repository already provides:

- Next.js 15, React 19, TypeScript, and responsive CSS;
- FastAPI, SQLAlchemy 2, Alembic, SQLite development, and PostgreSQL production support;
- customer and seller identities, email verification, sessions, password reset, and seller approval;
- relational products, categories, variants, mockups, print areas, pricing tiers, and promotions;
- saved designs, private artwork, cart, checkout snapshots, orders, payment-confirmation plumbing, and print jobs;
- seller and API-key-protected shop-admin interfaces;
- transactional email outbox and in-app notifications;
- development seed data and substantial backend/frontend regression coverage.

The main gaps are universal `.shop` branding, the approved visual system, database-backed wishlist behavior, canonical account routes, identity-backed administration with MFA/RBAC, and the support/chat/ticket system.

## Delivery Phases

### Phase 1 — Branding and responsive storefront

- Replace customer-facing old-brand text and `.in` URLs with `Printezy.shop` and `support@printezy.shop` while retaining operational identifiers that would break compatibility if renamed.
- Add reusable horizontal and icon SVG logos, light/dark variants, favicon assets, Apple/app icons, and Open Graph artwork.
- Introduce navy `#102C4B`, coral `#E64E45`, white, and soft-background design tokens.
- Recompose the homepage, header, category navigation, hero, category shortcuts, product cards, secondary merchandising sections, FAQ, and help entry points from the approved reference.
- Preserve real API-backed category/product/pricing/review/count behavior. Omit or replace unsupported claims.
- Add canonical category routing and ensure every visible navigation destination resolves.
- Verify desktop, tablet, and mobile layouts without horizontal overflow.

### Phase 2 — Customer marketplace completion

- Add canonical account routes while retaining compatibility redirects for existing URLs.
- Add a database-backed authenticated wishlist with counts, add/remove, move-to-cart, and optional anonymous merge only if it fits the existing cart-token architecture cleanly.
- Complete account dashboard, orders, addresses, designs, and wishlist presentation using ownership-scoped APIs.
- Fill product detail and category-filter gaps without duplicating the catalogue.
- Verify that distinct customizations remain distinct cart lines and that checkout uses authoritative backend prices.
- Extend customization controls only where product templates expose relevant print areas and options.

### Phase 3 — Administration and staff security

- Replace the public-facing API-key admin login with separately provisioned staff identities while retaining an explicit, temporary operational compatibility path during migration.
- Add staff roles, permissions, invitations, session revocation, MFA enrollment/challenge, and audited sensitive actions.
- Bootstrap the first super admin through a management command using environment-provided credentials; never seed or log administrator secrets.
- Enforce permissions in backend dependencies and queries. Frontend navigation reflects granted permissions but is not an authorization boundary.
- Extend the dashboard across seller, customer, product, category, order, print-job, payment/refund, staff, notification, settings, report, and audit sections using existing services where possible.

### Phase 4 — Support chat and ticket operations

- Add support conversations, ordered messages, assignments, tickets, attachments, internal notes, events, availability, queue rules, and satisfaction records through Alembic migrations.
- Provide public help/chat routes and permission-scoped support login/dashboard routes.
- Persist messages before acknowledgement or broadcast. Refresh and reconnection reload canonical message history.
- Use transactional compare-and-set assignment so only one eligible agent can claim a queued conversation.
- Support queued, assigned, active, waiting, escalated, resolved, and closed states with transition timestamps.
- Use the repository's deployment-compatible real-time mechanism. Prefer authenticated WebSockets; permit a persistence-first polling/SSE fallback if the hosting stack cannot safely support sockets.
- Limit support access to job-relevant customer/order data and keep refund/payment mutations behind separate permissions.

### Phase 5 — Operations, verification, and documentation

- Complete missing SMTP templates, retry/idempotency behavior, and support/offline notifications using the existing encrypted outbox.
- Extend the development-only seed with clearly marked support demo records without fake production reviews, transactions, or credentials.
- Add rate limits, audit coverage, upload validation, private-object authorization, and retention documentation where gaps remain.
- Run migrations from a clean database and against the current development schema, seed twice for idempotency, run backend/frontend automated suites, lint, and a production build.
- Update architecture, routes, commands, environment variables, bootstrap/staff procedures, external dependencies, and explicitly incomplete functionality.

## Architecture and Boundaries

The system remains a modular monolith. New backend behavior is grouped into focused identity/administration and support modules, mounted under the existing `/api/v1` surface. New frontend routes use App Router pages backed by focused components and the existing API helpers. Existing catalogue, commerce, customization, fulfilment, storage, and notification modules remain authoritative.

All state-changing operations validate authentication, role/permission, object ownership, and current state on the server. Product prices, discounts, taxes, delivery charges, inventory, payment state, print-job creation, chat assignment, and ticket transitions are never trusted from the browser.

Private artwork and support attachments use private storage keys and authorized download endpoints or short-lived redirects. Email and real-time notifications contain authenticated links, not private files.

## Data Flow and Consistency

- Public catalogue reads include only publishable products from eligible sellers.
- Customer designs flow through saved design, cart line, immutable checkout snapshot, order item, and seller-owned print job without collapsing distinct customization payloads.
- Staff authorization flows through identity, active session, MFA state, assigned roles, and explicit permissions.
- Support initiation creates the conversation and initial message atomically. Assignment uses a guarded transaction. Message sequence/order is database-backed, and only persisted messages may be emitted to connected clients.
- Email and dashboard notifications use deduplicated outbox/event records so retries do not create duplicate operational effects.

## Error Handling and Security

- Continue the existing `{ "error": { "code", "message" } }` API error contract.
- Reject invalid state transitions, overlapping pricing tiers, duplicate assignment, unauthorized object access, unsafe uploads, replayed payment events, and repeated notification events server-side.
- Use secure password hashing, HttpOnly sessions, CSRF protection, verification/reset expiry, MFA for privileged staff, rate limiting, and audit records for sensitive operations.
- Avoid destructive migrations. Add forward migrations and preserve historical order, design, payment, print-job, and support evidence.
- Secrets remain environment-provided and excluded from logs, responses, fixtures, commits, and browser bundles.

## Visual Rules

The supplied approved image controls hierarchy and visual rhythm: compact utility bar, prominent branded navigation/search, full-width category strip, asymmetrical hero and promotion composition, circular category shortcuts, dense but readable product cards, and simplified mobile flows. The implementation will reproduce that system with semantic HTML and live application data, not embed the reference screenshot.

Typography, spacing, borders, focus indicators, image aspect ratios, and touch targets must remain legible and usable at desktop, tablet, and narrow mobile widths. Animations remain restrained and respect reduced-motion preferences.

## Testing and Commit Strategy

Every behavioral change follows test-driven development: add a focused test, observe the expected failure, implement the minimum behavior, and keep the targeted suite green. Each phase ends with relevant backend tests, frontend tests, lint, and a production build; the final phase runs the complete clean-database verification matrix.

Commits are phase-scoped and contain no secrets or generated runtime state. Existing user changes are preserved. A phase is not reported complete unless its tests pass; unrelated baseline failures and external-service limitations are reported by name.

## External Production Dependencies

The code may prepare integrations, but production acceptance still requires real PostgreSQL, private/public object storage, SMTP credentials, payment-provider credentials and verified webhooks, DNS/TLS, monitoring, backups, and a deployment environment capable of the selected real-time transport. These dependencies will be documented and never represented as locally verified services without evidence.

## Completion Report

The final report will list changed files, migrations, routes, APIs, environment variables, bootstrap and invitation procedures, development seed commands, launch commands, test evidence, remaining production dependencies, and every incomplete function. No feature will be described as implemented unless its behavior was exercised by automated or explicitly documented manual verification.
