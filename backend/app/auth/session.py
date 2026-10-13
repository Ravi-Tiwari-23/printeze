from fastapi import APIRouter, Depends, Header, HTTPException, Request, Response
from sqlalchemy.orm import Session

from app.auth.dependencies import SESSION_COOKIE, get_current_session, session_csrf
from app.auth.security import token_digest
from app.core.database import get_db

router=APIRouter(prefix="/auth/session",tags=["session"])


@router.get("/csrf")
def csrf(request: Request, response: Response, x_csrf_bootstrap: str = Header(default=""), session=Depends(get_current_session), db: Session=Depends(get_db)):
    # A custom header forces cross-origin browsers to pass CORS preflight.
    if x_csrf_bootstrap!="1":
        raise HTTPException(403,"CSRF bootstrap header required.")
    token=session_csrf(request.cookies[SESSION_COOKIE])
    if session.csrf_digest!=token_digest(token):
        session.csrf_digest=token_digest(token);db.commit()
    response.headers["Cache-Control"]="no-store"
    return {"csrf_token":token}
