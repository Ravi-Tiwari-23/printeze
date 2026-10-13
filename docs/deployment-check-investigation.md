# PR and deployment investigation — 2026-10-13

Repository: https://github.com/printeze/printeze-shop
Active PR: [#2 Prod](https://github.com/printeze/printeze-shop/pull/2), `prod` into `main`.
The existing origin URL uses the legacy `printeze-shop` owner; Git fetch works,
but GitHub REST queries required the current `printeze` owner.

## Git history

The working tree was clean. Fetch advanced origin/prod to bdb7e69; origin/main
remained a425cb1. Both branches had 32 unique commits but identical trees
(b4f9cca47bcd5209b8d4b64b4254c34da9ddef4d).
GitHub reported mergeable=true, rebaseable=false. There were **no merge-conflict
files**: merge-tree and a normal merge both completed cleanly.

A local codex/pr-conflicts-deployment branch starts from origin/prod and merges
origin/main without rewriting either history. Existing main and all Phase 1,
Phase 2, marketplace and frontend stabilization work remain intact. No UI or
application behavior changed, and no remote branch was modified.

## Independent deployment failure

[Failed deployment run](https://github.com/printeze/printeze-shop/actions/runs/38413370809)
passed backend checks, then failed the frontend branding test: it expected the
default https://printezy.shop sitemap while NEXT_PUBLIC_SITE_URL supplied the
workflow's HTTP/IP origin. Packaging and SSH never ran. This was not caused by
merge conflicts or proven missing credentials.

The test now explicitly tests the unset-variable default, restores inherited
environment settings, avoids live catalogue calls, and separately verifies the
configured-origin behavior. Workflow configuration did not need a speculative
change. The deployment guide was corrected to match current production guards.

## Verification and remaining external requirements

- 67 frontend tests passed with the deployment URLs and again with default URLs.
- Frontend lint, TypeScript checks and production build passed. Build used an
  isolated .next-pr-deployment directory to preserve the running local preview;
  standalone server.js, BUILD_ID and static assets were present.
- Backend compile checks, Ruff and 87 tests passed (three existing warnings).
- All migrations and two idempotent seed runs passed against a separate test DB.
- Deployment/setup shell syntax and git diff whitespace checks passed.
- [PR frontend/backend CI](https://github.com/printeze/printeze-shop/actions/runs/38415217006)
  had already finished successfully. Remote deployment remains failed until a
  separately authorized publication/rerun; nothing was pushed or deployed.
- All five repository SSH secret names exist: SSH_HOST, SSH_USER, SSH_PORT,
  SSH_SECRET_KEY, APP_DIR. Values were not inspected or printed; validity and
  server settings remain unverified. No GitHub environments or Actions variables
  are configured. Branch-protection inspection returned HTTP 403.
- Before production promotion, verify matching HTTPS build URLs/TLS/origin,
  PostgreSQL, stable SECRET_KEY, separate S3 buckets/IAM, SMTP and live Razorpay
  settings. Current backend production startup rejects the old HTTP/SQLite/local
  setup. See deploy/README.md and the root release checklist. These require
  operator credentials/configuration, not weaker readiness checks.
