#!/usr/bin/env bash
set -euo pipefail
app_dir=${1:?APP_DIR required}
release_id=${2:?release ID required}
archive=${3:?archive required}
[[ "$app_dir" =~ ^/[a-zA-Z0-9/_-]+$ && "$app_dir" != / ]]
[[ "$release_id" =~ ^[a-f0-9]{40}-[0-9]+-[0-9]+$ ]]
[[ "$archive" == "/tmp/shop-${release_id%%-*}.tar.gz" ]]
test -d "$app_dir/backend"
test -x "$app_dir/backend/.venv/bin/python"
sudo -n systemctl cat printeze-shop-frontend.service >/dev/null
sudo -n systemctl cat printeze-shop-backend.service >/dev/null
staging=$(mktemp -d "$app_dir/.deploy-XXXXXXXX")
trap 'rm -rf -- "$staging"; rm -f -- "$archive"' EXIT
tar -xzf "$archive" -C "$staging"
test -f "$staging/frontend/server.js"
test -f "$staging/frontend/.next/BUILD_ID"
"$app_dir/backend/.venv/bin/python" "$staging/deploy/prepare-limited-launch.py" "$app_dir"
# Validate the incoming application's requirements before touching the live app.
# Settings resolves its .env relative to the staged project root.
test -f "$app_dir/.env" || { echo 'Production environment file is missing.' >&2; exit 1; }
ln -s "$app_dir/.env" "$staging/.env"
(
  cd "$staging/backend"
  "$app_dir/backend/.venv/bin/python" - <<'PY'
import sys

try:
    from app.core.config import settings
    from app.core.readiness import production_issues

    issues = production_issues(settings)
    if settings.app_env != "production":
        issues.insert(0, "APP_ENV must be production.")
except Exception:
    # Validation exceptions can contain configuration values; do not print them.
    print("Production preflight could not load settings or dependencies.", file=sys.stderr)
    raise SystemExit(1) from None
if issues:
    print("Production preflight failed; running application was not changed.", file=sys.stderr)
    for issue in issues:
        print(f"- {issue}", file=sys.stderr)
    raise SystemExit(1)
print("Production configuration preflight passed.")
PY
)
# Keep environment files, database, uploads and virtualenv on the server.
rsync -a --delete "$staging/backend/app/" "$app_dir/backend/app/"
rsync -a --delete "$staging/backend/migrations/" "$app_dir/backend/migrations/"
cp "$staging/backend/requirements.txt" "$staging/backend/alembic.ini" "$staging/backend/seed.py" "$app_dir/backend/"
"$app_dir/backend/.venv/bin/python" -m pip install --only-binary=:all: -r "$app_dir/backend/requirements.txt"
(
  cd "$app_dir/backend"
  .venv/bin/python -m alembic upgrade head
)
sudo -n systemctl restart printeze-shop-backend.service
for attempt in {1..30}; do
  if curl -fsS http://127.0.0.1:8000/health >/dev/null; then break; fi
  sleep 2
done
curl -fsS http://127.0.0.1:8000/health >/dev/null
release="$app_dir/frontend/releases/$release_id"
mkdir -p "$app_dir/frontend/releases"
test ! -e "$release" || { echo "Release already exists: $release" >&2; exit 1; }
mv "$staging/frontend" "$release"
previous=$(readlink "$app_dir/frontend/current" || true)
ln -s "$release" "$app_dir/frontend/.current-$release_id"
mv -Tf "$app_dir/frontend/.current-$release_id" "$app_dir/frontend/current"
sudo -n systemctl restart printeze-shop-frontend.service
healthy=false
for attempt in {1..30}; do
  if curl -fsS http://127.0.0.1:3000/ >/dev/null; then healthy=true; break; fi
  sleep 2
done
if [ "$healthy" != true ]; then
  if [ -n "$previous" ]; then
    ln -s "$previous" "$app_dir/frontend/.rollback-$release_id"
    mv -Tf "$app_dir/frontend/.rollback-$release_id" "$app_dir/frontend/current"
    sudo -n systemctl restart printeze-shop-frontend.service
  else
    sudo -n systemctl stop printeze-shop-frontend.service
    rm -f "$app_dir/frontend/current"
  fi
  echo 'Frontend failed health check; previous frontend restored when available.' >&2
  exit 1
fi
sudo -n systemctl is-active --quiet printeze-shop-backend.service printeze-shop-frontend.service
echo "Deployed $release_id to $app_dir"
