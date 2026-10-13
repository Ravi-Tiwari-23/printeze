# Production deployment

## Limited launch

The current production workflow explicitly enables LIMITED_LAUNCH on the server
and builds with NEXT_PUBLIC_LIMITED_LAUNCH=true. This supports persistent SQLite
and local private uploads without S3, SMTP or Razorpay. Checkout/payment creation,
customer/seller registration and verification/recovery email requests return 503;
the storefront explains those limitations. Email workers do not send, and newly
created notification emails are marked DISABLED rather than queued for later.

The deployment setup retains a strong existing SECRET_KEY or securely generates
one if the current key is weak and no encrypted staff/email records exist. It
refuses to invalidate existing encrypted data. Environment and SQLite backups are
retained under APP_DIR/.deployment-backups before migrations. Local uploads remain
under APP_DIR/backend/local_uploads; arrange off-server backups separately.
The configured public origin/API are https://printezy.shop and its /api/v1 path.

To enable full production commerce later, configure all requirements below,
remove the limited-launch preparation call from deploy.sh, set LIMITED_LAUNCH=false
on the server and rebuild without NEXT_PUBLIC_LIMITED_LAUNCH=true. Do not rotate
the application key casually; encrypted data depends on it. Production catalogue
content must be supplied separately; development seeders are not run by deployment.

CI runs on pushes to main and pull requests targeting main. CD checks both apps,
builds Next.js on an Ubuntu x86_64 GitHub runner, then deploys on pushes to prod.
The server uses Node.js 24 and Python 3.12. No frontend build or npm install runs
on the server.

Configure repository Settings > Secrets and variables > Actions with:

| Secret | Value |
| --- | --- |
| SSH_HOST | 3.25.27.130 |
| SSH_USER | ec2-user |
| SSH_PORT | 22 |
| APP_DIR | /printeze-shop |
| SSH_SECRET_KEY | Complete private-key contents from C:\Users\mercu\.ssh\velox0, including BEGIN/END lines |

Never commit the private key. `deploy/known_hosts` contains only the server's
public host key. Verify and update it if the instance is replaced.

An authenticated GitHub CLI can set all five secrets without printing the key:

```powershell
gh auth login
.\deploy\set-github-secrets.ps1
```

One-time server setup (Amazon Linux 2023):

```bash
sudo dnf install -y python3.12 python3.12-pip rsync
bash deploy/setup-server.sh /printeze-shop ec2-user
```

Keep backend settings in `/printeze-shop/.env` with mode 600. Setup copies an
existing backend/.env there if needed. Current production startup requires
APP_ENV=production, a stable unique SECRET_KEY (40+ characters), an exact HTTPS
FRONTEND_ORIGIN, PostgreSQL DATABASE_URL, STORAGE_BACKEND=s3 and distinct
S3_PUBLIC_BUCKET/S3_PRIVATE_BUCKET. Configure SMTP_HOST, SMTP_USERNAME,
SMTP_PASSWORD, SMTP_USE_TLS=true, verified printezy.shop email addresses, and
live RAZORPAY_KEY_ID, RAZORPAY_KEY_SECRET and RAZORPAY_WEBHOOK_SECRET. See the
root README release checklist. SQLite/local uploads are development settings,
not a production fallback. Production administration requires staff MFA;
ADMIN_API_KEY is development-only. Data and uploads survive deployments.

Replace the existing nginx default server block with `deploy/nginx.conf` and
run `sudo nginx -t` before reloading. Frontend and API listen on loopback; nginx
uses public port 80. Build URLs are http://3.25.27.130 and
http://3.25.27.130/api/v1. Update both workflow build variables and server
origin/nginx configuration when adopting a domain/HTTPS. NEXT_PUBLIC values
are embedded during build; changing a server env file does not update them.
The committed HTTP/IP build URLs are legacy settings: configure and verify
the actual HTTPS domain, TLS proxy and matching build URLs before production
promotion. Do not weaken the backend production-readiness checks to use them.

Before promoting, validate server configuration without printing secret values:

```bash
cd /printeze-shop/backend
.venv/bin/python -m app.core.readiness
```

This is a non-network check; it does not certify credentials, TLS, PostgreSQL,
S3, SMTP or payment-provider connectivity. Missing settings must be supplied
on the server before deploying the current application.

Frontend files live in `$APP_DIR/frontend/releases/<commit>-<run>-<attempt>/`: server.js,
runtime node_modules, .next and public. `$APP_DIR/frontend/current` points to
the active release. Standalone, static and public files all come from the
runner. Old releases are retained for recovery; remove them manually only
after checking that they are no longer active or needed.

Backend source updates preserve .venv, environment files, data and uploads.
Deployment validates the incoming application's production settings against the
server environment before replacing backend files or applying migrations. A
failed preflight leaves the running application unchanged and reports setting
names without secret values.
Only binary Python packages install on the server. Alembic runs before restart;
back up the production database before promoting schema changes. Failed
frontend health checks restore the preceding frontend when available. Backend
code and schema migrations are not automatically rolled back.

```bash
systemctl status printeze-shop-frontend printeze-shop-backend
journalctl -u printeze-shop-frontend -u printeze-shop-backend -n 100
curl -f http://127.0.0.1:8000/health
curl -f http://127.0.0.1:3000/
```

Promote reviewed commits to prod to deploy. The deploy user must own APP_DIR
and have noninteractive sudo for service restarts (ec2-user already has sudo).
Set the five secrets before the first production push.
