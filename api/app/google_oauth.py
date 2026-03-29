import datetime as dt
import secrets
from urllib.parse import urlencode

import requests
from sqlalchemy.orm import Session

from .config import settings
from .models import OAuthToken, User
from .security import decrypt_text, encrypt_text


GOOGLE_AUTH_URL = "https://accounts.google.com/o/oauth2/v2/auth"
GOOGLE_TOKEN_URL = "https://oauth2.googleapis.com/token"
GOOGLE_USERINFO_URL = "https://openidconnect.googleapis.com/v1/userinfo"


def new_oauth_state() -> tuple[str, dict]:
    nonce = secrets.token_urlsafe(24)
    payload = {
        "nonce": nonce,
        "exp": (dt.datetime.utcnow() + dt.timedelta(minutes=10)).timestamp(),
    }
    return nonce, payload


def build_auth_url(state_nonce: str) -> str:
    params = {
        "client_id": settings.google_client_id,
        "redirect_uri": settings.google_redirect_uri,
        "response_type": "code",
        "scope": settings.google_oauth_scopes,
        "access_type": "offline",
        "include_granted_scopes": "true",
        "prompt": "consent",
        "state": state_nonce,
    }
    return f"{GOOGLE_AUTH_URL}?{urlencode(params)}"


def exchange_code(code: str) -> dict:
    resp = requests.post(
        GOOGLE_TOKEN_URL,
        data={
            "code": code,
            "client_id": settings.google_client_id,
            "client_secret": settings.google_client_secret,
            "redirect_uri": settings.google_redirect_uri,
            "grant_type": "authorization_code",
        },
        timeout=20,
    )
    resp.raise_for_status()
    return resp.json()


def refresh_access_token(refresh_token: str) -> dict:
    resp = requests.post(
        GOOGLE_TOKEN_URL,
        data={
            "client_id": settings.google_client_id,
            "client_secret": settings.google_client_secret,
            "refresh_token": refresh_token,
            "grant_type": "refresh_token",
        },
        timeout=20,
    )
    resp.raise_for_status()
    return resp.json()


def fetch_userinfo(access_token: str) -> dict:
    resp = requests.get(
        GOOGLE_USERINFO_URL,
        headers={"Authorization": f"Bearer {access_token}"},
        timeout=20,
    )
    resp.raise_for_status()
    return resp.json()


def upsert_user_and_tokens(db: Session, token_payload: dict, userinfo: dict) -> User:
    google_id = userinfo["sub"]
    email = userinfo["email"]
    name = userinfo.get("name")

    user = db.query(User).filter(User.google_id == google_id).first()
    if not user:
        user = User(google_id=google_id, email=email, name=name)
        db.add(user)
        db.flush()
    else:
        user.email = email
        user.name = name

    expires_in = token_payload.get("expires_in")
    expires_at = dt.datetime.utcnow() + dt.timedelta(seconds=expires_in) if expires_in else None

    row = db.query(OAuthToken).filter(OAuthToken.user_id == user.id).first()
    if not row:
        row = OAuthToken(
            user_id=user.id,
            access_token_enc=encrypt_text(token_payload["access_token"]),
            refresh_token_enc=encrypt_text(token_payload.get("refresh_token", "")) if token_payload.get("refresh_token") else None,
            expires_at=expires_at,
        )
        db.add(row)
    else:
        row.access_token_enc = encrypt_text(token_payload["access_token"])
        if token_payload.get("refresh_token"):
            row.refresh_token_enc = encrypt_text(token_payload["refresh_token"])
        row.expires_at = expires_at

    db.commit()
    db.refresh(user)
    return user


def get_valid_access_token(db: Session, user_id) -> str:
    row = db.query(OAuthToken).filter(OAuthToken.user_id == user_id).first()
    if not row:
        raise ValueError("Missing OAuth token")

    now = dt.datetime.utcnow()
    if row.expires_at and row.expires_at > now + dt.timedelta(minutes=2):
        return decrypt_text(row.access_token_enc)

    if not row.refresh_token_enc:
        return decrypt_text(row.access_token_enc)

    refreshed = refresh_access_token(decrypt_text(row.refresh_token_enc))
    row.access_token_enc = encrypt_text(refreshed["access_token"])
    expires_in = refreshed.get("expires_in")
    row.expires_at = now + dt.timedelta(seconds=expires_in) if expires_in else None
    db.commit()
    return decrypt_text(row.access_token_enc)
