import base64
import datetime as dt
import hashlib
import hmac
import json
import secrets

from cryptography.fernet import Fernet

from .config import settings


def get_fernet() -> Fernet:
    return Fernet(settings.token_encryption_key)


def encrypt_text(value: str) -> bytes:
    return get_fernet().encrypt(value.encode("utf-8"))


def decrypt_text(value: bytes) -> str:
    return get_fernet().decrypt(value).decode("utf-8")


def new_session_token() -> str:
    return secrets.token_urlsafe(48)


def hash_session_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def sign_state(payload: dict) -> str:
    body = base64.urlsafe_b64encode(json.dumps(payload).encode("utf-8")).decode("utf-8")
    sig = hmac.new(settings.session_secret_key.encode("utf-8"), body.encode("utf-8"), hashlib.sha256).hexdigest()
    return f"{body}.{sig}"


def verify_state(value: str) -> dict | None:
    try:
        body, sig = value.rsplit(".", 1)
    except ValueError:
        return None

    expected = hmac.new(settings.session_secret_key.encode("utf-8"), body.encode("utf-8"), hashlib.sha256).hexdigest()
    if not hmac.compare_digest(expected, sig):
        return None

    decoded = json.loads(base64.urlsafe_b64decode(body.encode("utf-8")).decode("utf-8"))
    exp = decoded.get("exp")
    if exp is None or dt.datetime.utcnow().timestamp() > exp:
        return None
    return decoded
