"""Local, non-network production configuration checks. Never print secret values."""
from urllib.parse import urlparse

from app.core.config import Settings, settings


def production_issues(config: Settings) -> list[str]:
    issues=[]
    if len(config.secret_key)<40 or config.secret_key.startswith("local-"):
        issues.append("SECRET_KEY must be a unique random secret of at least 40 characters.")
    origin=urlparse(config.frontend_origin)
    if origin.scheme!="https" or not origin.hostname or origin.hostname in {"localhost","127.0.0.1"} or origin.path not in {"","/"}:
        issues.append("FRONTEND_ORIGIN must be the exact HTTPS frontend origin.")
    if config.limited_launch:
        if not config.database_url.startswith(("sqlite:///", "postgresql://", "postgresql+psycopg://")):
            issues.append("DATABASE_URL must use persistent SQLite or PostgreSQL.")
        if config.database_url in {"sqlite:///:memory:", "sqlite:///"}:
            issues.append("DATABASE_URL must use a persistent database file.")
        if config.active_storage_backend != "local":
            issues.append("Limited launch requires STORAGE_BACKEND=local.")
        return issues
    if not config.database_url.startswith(("postgresql://","postgresql+psycopg://")):
        issues.append("DATABASE_URL must use the production PostgreSQL database.")
    if config.active_storage_backend!="s3" or not config.s3_private_bucket or not config.s3_public_bucket or config.s3_private_bucket==config.s3_public_bucket:
        issues.append("Configure separate S3_PRIVATE_BUCKET and S3_PUBLIC_BUCKET with STORAGE_BACKEND=s3.")
    for name in ("smtp_host","smtp_username","smtp_password","razorpay_key_id","razorpay_key_secret","razorpay_webhook_secret"):
        if not getattr(config,name):
            issues.append(f"{name.upper()} is required for production acceptance.")
    if not config.smtp_use_tls:
        issues.append("SMTP_USE_TLS must be enabled.")
    if config.razorpay_key_id and not config.razorpay_key_id.startswith("rzp_live_"):
        issues.append("RAZORPAY_KEY_ID must be a live-mode key for production.")
    for name in ("smtp_from_email","support_email","admin_notification_email"):
        if not getattr(config,name).endswith("@printezy.shop"):
            issues.append(f"{name.upper()} must use your verified printezy.shop domain.")
    return issues


def main():
    issues=production_issues(settings)
    if issues:
        print("Production configuration incomplete:")
        for issue in issues:
            print(f"- {issue}")
        raise SystemExit(1)
    print("Configuration checks passed. SMTP delivery, Razorpay signatures, storage policies, backups and monitoring still require live operational verification.")


if __name__=="__main__":
    main()
