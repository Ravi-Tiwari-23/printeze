import hmac
import uuid

from fastapi import APIRouter, Depends, File, Header, HTTPException, Request, UploadFile, status
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.catalog.designs import get_request, serialize_request
from app.core.config import settings
from app.core.database import get_db
from app.core.storage import save_upload
from app.models import DesignRequest, DesignVersion

router = APIRouter(prefix="/admin", tags=["shop admin"])


def require_admin(request: Request, x_admin_key: str = Header(default=""), db: Session = Depends(get_db)):
    from app.admin.security import ROLE_PERMISSIONS, audit, path_permission, require_permission
    from app.auth.dependencies import SESSION_COOKIE, get_current_session
    if settings.app_env == "development" and x_admin_key:
        if not settings.admin_api_key or not hmac.compare_digest(x_admin_key, settings.admin_api_key):
            raise HTTPException(401, "Invalid development admin key.")
        # Preserve local catalogue tools; a staff session always uses its own permissions.
        cookie = request.cookies.get(SESSION_COOKIE)
        existing = get_current_session(request, db).user if cookie else None
        if existing is None or existing.role not in ROLE_PERMISSIONS:
            yield None
            return
    user = require_permission(path_permission(request.url.path))(request, db)
    db.info["admin_actor_id"] = user.id
    yield user
    audit(db, user.id, f"ADMIN_{request.method}", request.url.path)
    db.commit()


class ProductConfigurationUpdate(BaseModel):
    options: list[dict] | None = None
    media: list[dict] | None = None
    tags: list[str] | None = None
    collections: list[str] | None = None
    customization_config: dict | None = None
    price_tiers: list[dict] | None = None
    gift_options: dict | None = None
    quote_threshold: int | None = Field(default=None, ge=25, le=1_000_000)
    bulk_available: bool | None = None
    featured: bool | None = None
    active: bool | None = None


@router.get("/design-requests", dependencies=[Depends(require_admin)])
def list_design_requests(request_status: str | None = None, db: Session = Depends(get_db)):
    statement = select(DesignRequest).order_by(DesignRequest.created_at.desc())
    if request_status:
        statement = statement.where(DesignRequest.status == request_status)
    requests = list(db.scalars(statement))
    return [{"reference": item.reference, "status": item.status, "customer_name": item.customer_name, "product_id": item.product_id, "quantity": item.quantity, "created_at": item.created_at} for item in requests]


@router.post("/design-requests/{reference}/proofs", status_code=status.HTTP_201_CREATED, dependencies=[Depends(require_admin)])
async def upload_proof(reference: str, created_by: str, notes: str = "", file: UploadFile = File(...), db: Session = Depends(get_db)):
    request = get_request(reference, db)
    file_key, size = await save_upload(file, f"designs/{request.id}/proofs")
    next_version = (db.scalar(select(func.max(DesignVersion.version_number)).where(DesignVersion.design_request_id == request.id)) or 0) + 1
    version = DesignVersion(
        id=str(uuid.uuid4()), design_request_id=request.id, version_number=next_version,
        preview_file_key=file_key, designer_notes=notes or None, created_by=created_by,
    )
    request.status = "PROOF_READY"
    db.add(version)
    db.commit()
    return {"reference": request.reference, "version_number": next_version, "file_key": file_key, "size": size, "status": request.status}


@router.get("/design-requests/{reference}", dependencies=[Depends(require_admin)])
def admin_read_design_request(reference: str, db: Session = Depends(get_db)):
    return serialize_request(get_request(reference, db))
