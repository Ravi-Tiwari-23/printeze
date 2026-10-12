import base64
import hashlib
import json

from cryptography.fernet import Fernet

from app.core.config import settings


def _fernet() -> Fernet:
    digest = hashlib.sha256(settings.secret_key.encode("utf-8")).digest()
    return Fernet(base64.urlsafe_b64encode(digest))


def encrypt_payload(payload: dict) -> str:
    encoded = json.dumps(payload, separators=(",", ":"), sort_keys=True).encode("utf-8")
    return _fernet().encrypt(encoded).decode("ascii")


def decrypt_payload(ciphertext: str) -> dict:
    decoded = _fernet().decrypt(ciphertext.encode("ascii"))
    return json.loads(decoded)
