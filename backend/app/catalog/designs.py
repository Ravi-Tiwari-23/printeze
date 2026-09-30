import secrets
import uuid
from datetime import UTC, datetime

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload, selectinload

from app.core.database import get_db
from app.core.storage import save_upload
from app.models import DesignMessage, DesignRequest, DesignRequestAttachment, Product
from app.schemas.designs import (
    DesignApproval,
    DesignMessageCreate,
    DesignRequestCreate,
    DesignRequestCreated,
    DesignRequestRead,
)

router = APIRouter(prefix="/design-requests", tags=["design requests"])


def get_request(reference: str, db: Session) -> DesignRequest:
    request = db.scalar(
        select(DesignRequest)
        .options(joinedload(DesignRequest.product), selectinload(DesignRequest.attachments), selectinload(DesignRequest.versions), selectinload(DesignRequest.messages))
        .where(DesignRequest.reference == reference)
    )
    if request is None:
        raise HTTPException(status_code=404, detail={"code": "DESIGN_REQUEST_NOT_FOUND", "message": "This design request could not be found."})
    return request


def serialize_request(request: DesignRequest) -> dict:
    return {
        "id": request.id, "reference": request.reference, "product_slug": request.product.slug,
        "product_name": request.product.name, "customer_name": request.customer_name,
        "customer_email": request.customer_email, "idea_description": request.idea_description,
        "requested_text": request.requested_text, "style_preference": request.style_preference,
        "preferred_colors": request.preferred_colors, "details": request.details, "quantity": request.quantity,
        "deadline": request.deadline, "status": request.status, "approved_at": request.approved_at,
        "approved_version": request.approved_version, "created_at": request.created_at,
        "attachments": [{"id": item.id, "file_key": item.file_key, "file_type": item.file_type, "original_filename": item.original_filename, "purpose": item.purpose} for item in request.attachments],
        "versions": [{"version_number": item.version_number, "preview_file_key": item.preview_file_key, "designer_notes": item.designer_notes, "created_by": item.created_by, "approval_state": item.approval_state, "created_at": item.created_at} for item in sorted(request.versions, key=lambda value: value.version_number)],
        "messages": [{"author_type": item.author_type, "author_name": item.author_name, "message": item.message, "created_at": item.created_at} for item in sorted(request.messages, key=lambda value: value.created_at)],
    }


@router.post("/uploads", status_code=status.HTTP_201_CREATED)
async def upload_customer_artwork(file: UploadFile = File(...)):
    file_key, size = await save_upload(file, "customer-artwork")
    return {"file_key": file_key, "size": size, "content_type": file.content_type, "original_filename": file.filename}


@router.post("/", response_model=DesignRequestCreated, status_code=status.HTTP_201_CREATED)
def create_design_request(payload: DesignRequestCreate, db: Session = Depends(get_db)):
    product = db.scalar(select(Product).where(Product.slug == payload.product_slug, Product.active.is_(True)))
    if product is None or not product.customization_config.get("allow_design_service", False):
        raise HTTPException(status_code=404, detail={"code": "DESIGN_SERVICE_UNAVAILABLE", "message": "Design support is not available for this product."})
    reference = f"DES-{secrets.token_hex(4).upper()}"
    request = DesignRequest(
        id=str(uuid.uuid4()), reference=reference, product_id=product.id,
        customer_name=payload.customer_name, customer_email=str(payload.customer_email),
        idea_description=payload.idea_description, requested_text=payload.requested_text,
        style_preference=payload.style_preference, preferred_colors=payload.preferred_colors,
        details=payload.details, quantity=payload.quantity, deadline=payload.deadline,
        cart_item_id=payload.cart_item_id,
    )
    db.add(request)
    db.commit()
    return DesignRequestCreated(id=request.id, reference=reference, status=request.status, message="Your idea is with our design team.")


@router.get("/{reference}", response_model=DesignRequestRead)
def read_design_request(reference: str, db: Session = Depends(get_db)):
    return serialize_request(get_request(reference, db))


@router.post("/{reference}/attachments", status_code=status.HTTP_201_CREATED)
async def add_attachment(reference: str, purpose: str = "reference", file: UploadFile = File(...), db: Session = Depends(get_db)):
    request = get_request(reference, db)
    file_key, size = await save_upload(file, f"designs/{request.id}/references")
    attachment = DesignRequestAttachment(
        id=str(uuid.uuid4()), design_request_id=request.id, file_key=file_key,
        file_type=file.content_type or "application/octet-stream", original_filename=file.filename or "upload",
        purpose=purpose,
    )
    db.add(attachment)
    db.commit()
    return {"id": attachment.id, "file_key": file_key, "size": size, "purpose": purpose}


@router.post("/{reference}/messages", status_code=status.HTTP_201_CREATED)
def add_message(reference: str, payload: DesignMessageCreate, db: Session = Depends(get_db)):
    request = get_request(reference, db)
    message = DesignMessage(id=str(uuid.uuid4()), design_request_id=request.id, **payload.model_dump())
    if payload.author_type == "CUSTOMER" and request.status == "PROOF_READY":
        request.status = "CUSTOMER_CHANGES_REQUESTED"
    db.add(message)
    db.commit()
    return {"id": message.id, "status": request.status}


@router.post("/{reference}/approve")
def approve_design(reference: str, payload: DesignApproval, db: Session = Depends(get_db)):
    request = get_request(reference, db)
    version = next((item for item in request.versions if item.version_number == payload.version_number), None)
    if version is None:
        raise HTTPException(status_code=404, detail={"code": "VERSION_NOT_FOUND", "message": "Select an available proof version."})
    version.approval_state = "APPROVED"
    request.status = "CUSTOMER_APPROVED"
    request.approved_at = datetime.now(UTC)
    request.approved_by = payload.customer_name
    request.approved_version = version.version_number
    db.commit()
    return {"reference": request.reference, "status": request.status, "approved_version": request.approved_version}
