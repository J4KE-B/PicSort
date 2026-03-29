import datetime as dt

from fastapi import APIRouter, Cookie, Depends, HTTPException, Response
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session

from ..config import settings
from ..db import get_db
from ..deps import get_current_user
from ..google_oauth import build_auth_url, exchange_code, fetch_userinfo, new_oauth_state, upsert_user_and_tokens
from ..models import Session as AppSession
from ..models import User
from ..schemas import UserOut
from ..security import hash_session_token, new_session_token, sign_state, verify_state


router = APIRouter(prefix="/auth", tags=["auth"])


@router.get("/google/start")
def google_start():
    nonce, payload = new_oauth_state()
    response = RedirectResponse(url=build_auth_url(nonce), status_code=302)
    response.set_cookie(
        "picsort_oauth_state",
        sign_state(payload | {"nonce": nonce}),
        httponly=True,
        samesite="lax",
        secure=settings.session_cookie_secure,
        max_age=600,
    )
    return response


@router.get("/google/callback")
def google_callback(
    code: str,
    state: str,
    db: Session = Depends(get_db),
    picsort_oauth_state: str | None = Cookie(default=None, alias="picsort_oauth_state"),
):
    if not picsort_oauth_state:
        raise HTTPException(status_code=400, detail="Missing oauth state cookie")
    decoded = verify_state(picsort_oauth_state)
    if not decoded or decoded.get("nonce") != state:
        raise HTTPException(status_code=400, detail="Invalid oauth state")

    token_payload = exchange_code(code)
    userinfo = fetch_userinfo(token_payload["access_token"])
    user = upsert_user_and_tokens(db, token_payload, userinfo)

    raw_token = new_session_token()
    expires_at = dt.datetime.utcnow() + dt.timedelta(hours=settings.session_ttl_hours)
    row = AppSession(user_id=user.id, token_hash=hash_session_token(raw_token), expires_at=expires_at)
    db.add(row)
    db.commit()

    redirect = RedirectResponse(url=f"{settings.web_origin}/", status_code=302)
    redirect.delete_cookie("picsort_oauth_state")
    redirect.set_cookie(
        settings.session_cookie_name,
        raw_token,
        httponly=True,
        samesite="lax",
        secure=settings.session_cookie_secure,
        max_age=settings.session_ttl_hours * 3600,
    )
    return redirect


@router.post("/logout")
def logout(response: Response, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    db.query(AppSession).filter(AppSession.user_id == user.id).delete()
    db.commit()
    response.delete_cookie(settings.session_cookie_name)
    return {"ok": True}


@router.get("/me", response_model=UserOut)
def me(user: User = Depends(get_current_user)):
    return UserOut(id=user.id, email=user.email, name=user.name)
