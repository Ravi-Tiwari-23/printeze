import getpass
from urllib.parse import quote

from app.admin.security import provision_admin
from app.core.config import settings
from app.core.database import SessionLocal


def main():
    if settings.app_env == "production" and (len(settings.secret_key)<40 or settings.secret_key.startswith("local-")):
        raise SystemExit("Configure a strong SECRET_KEY first.")
    email = input("Super Admin email: ").strip()
    from pydantic import EmailStr, TypeAdapter
    email = str(TypeAdapter(EmailStr).validate_python(email))
    password = getpass.getpass("Password (12+ characters): ")
    if password != getpass.getpass("Confirm password: "):
        raise SystemExit("Passwords do not match.")
    with SessionLocal.begin() as db:
        secret = provision_admin(db, email, password)
    print("Store this authenticator setup securely; it is shown only once:")
    print(f"otpauth://totp/{quote('Printezy.shop:' + email)}?secret={secret}&issuer=Printezy.shop")
    print("Add it to your authenticator, then sign in at /admin/login.")


if __name__ == "__main__":
    main()
