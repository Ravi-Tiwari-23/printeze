# Production deployment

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
existing backend/.env there if needed. Use unique SECRET_KEY and ADMIN_API_KEY,
APP_ENV=production and FRONTEND_ORIGIN=http://3.25.27.130. Retain database and
storage settings. The current small-server setup uses SQLite and local uploads
until RDS/S3 credentials are configured. Data and uploads survive deployments.

Replace the existing nginx default server block with `deploy/nginx.conf` and
run `sudo nginx -t` before reloading. Frontend and API listen on loopback; nginx
uses public port 80. Build URLs are http://3.25.27.130 and
http://3.25.27.130/api/v1. Update both workflow build variables and server
origin/nginx configuration when adopting a domain/HTTPS. NEXT_PUBLIC values
are embedded during build; changing a server env file does not update them.

Frontend files live in `$APP_DIR/frontend/releases/<commit>-<run>-<attempt>/`: server.js,
runtime node_modules, .next and public. `$APP_DIR/frontend/current` points to
the active release. Standalone, static and public files all come from the
runner. Old releases are retained for recovery; remove them manually only
after checking that they are no longer active or needed.

Backend source updates preserve .venv, environment files, data and uploads.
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
