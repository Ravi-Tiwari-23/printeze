import hashlib
import io
import uuid
from pathlib import Path

from botocore.exceptions import BotoCoreError, ClientError
from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from fastapi.responses import FileResponse, RedirectResponse
from PIL import Image, UnidentifiedImageError
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.auth.dependencies import require_active_seller, require_customer
from app.catalog.admin import require_admin
from app.core.config import settings
from app.core.database import get_db
from app.core.storage import MAX_UPLOAD_BYTES, s3_client
from app.models import ArtworkAsset, SavedDesign, User

router = APIRouter(prefix="/artwork", tags=["private-artwork"])
seller_router = APIRouter(prefix="/seller/artwork", tags=["private-artwork"])
admin_router = APIRouter(prefix="/admin/artwork", tags=["private-artwork"], dependencies=[Depends(require_admin)])
FORMATS = {"PNG": ("image/png", ".png"), "JPEG": ("image/jpeg", ".jpg"), "WEBP": ("image/webp", ".webp")}


def private_response(key: str, media_type: str):
    if ".." in key or key.startswith(("/", "\\")) or "\\" in key:
        raise HTTPException(404, {"code": "ASSET_NOT_FOUND", "message": "Artwork not found."})
    if settings.active_storage_backend == "local":
        path = (Path(settings.local_upload_dir) / key).resolve()
        root = Path(settings.local_upload_dir).resolve()
        if root not in path.parents or not path.is_file():
            raise HTTPException(404, {"code": "ASSET_NOT_FOUND", "message": "Artwork not found."})
        return FileResponse(path, media_type=media_type, headers={"Cache-Control": "private, no-store"})
    return RedirectResponse(s3_client().generate_presigned_url(
        "get_object", Params={"Bucket": settings.s3_private_bucket, "Key": key}, ExpiresIn=120
    ))


@router.post("", status_code=status.HTTP_201_CREATED)
async def upload_artwork(file: UploadFile = File(...), design_id: str | None = None, user: User = Depends(require_customer), db: Session = Depends(get_db)) -> dict:
    content = await file.read(MAX_UPLOAD_BYTES + 1)
    if len(content) > MAX_UPLOAD_BYTES:
        raise HTTPException(413, {"code": "FILE_TOO_LARGE", "message": "Artwork must be 20 MB or smaller."})
    try:
        with Image.open(io.BytesIO(content)) as image:
            image.load()
            image_format, width, height = image.format, image.width, image.height
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError) as error:
        raise HTTPException(415, {"code": "INVALID_IMAGE", "message": "Upload a valid PNG, JPEG or WEBP image."}) from error
    if image_format not in FORMATS or file.content_type != FORMATS[image_format][0]:
        raise HTTPException(415, {"code": "SIGNATURE_MISMATCH", "message": "File content does not match its declared image type."})
    design = None
    if design_id:
        design = db.scalar(select(SavedDesign).where(SavedDesign.id == design_id, SavedDesign.customer_id == user.id))
        if design is None:
            raise HTTPException(404, {"code": "DESIGN_NOT_FOUND", "message": "Design not found."})
    filename = f"{uuid.uuid4().hex}{FORMATS[image_format][1]}"
    key = f"customer-artwork/{user.id}/{filename}"
    if settings.active_storage_backend == "local":
        destination = Path(settings.local_upload_dir) / "customer-artwork" / user.id
        destination.mkdir(parents=True, exist_ok=True)
        (destination / filename).write_bytes(content)
    else:
        try:
            s3_client().put_object(Bucket=settings.s3_private_bucket, Key=key, Body=content,
                                   ContentType=file.content_type, ServerSideEncryption="AES256")
        except (BotoCoreError, ClientError) as error:
            raise HTTPException(503, {"code": "STORAGE_UNAVAILABLE", "message": "Artwork storage is unavailable."}) from error
    asset = ArtworkAsset(customer_id=user.id, design_id=design.id if design else None, storage_key=key,
                         original_filename=Path(file.filename or "artwork").name[:255], media_type=file.content_type,
                         byte_size=len(content), width=width, height=height, sha256=hashlib.sha256(content).hexdigest())
    db.add(asset)
    db.commit()
    return {"id": asset.id, "media_type": asset.media_type, "size": asset.byte_size, "width": width, "height": height,
            "resolution_warning": width < 600 or height < 600}


@router.get("/{asset_id}")
def download_artwork(asset_id: str, user: User = Depends(require_customer), db: Session = Depends(get_db)):
    asset = db.scalar(select(ArtworkAsset).where(ArtworkAsset.id == asset_id, ArtworkAsset.customer_id == user.id))
    if asset is None:
        raise HTTPException(404, {"code": "ASSET_NOT_FOUND", "message": "Artwork not found."})
    return private_response(asset.storage_key, asset.media_type)


@seller_router.get("/{asset_id}")
def seller_download_artwork(asset_id: str, user: User = Depends(require_active_seller), db: Session = Depends(get_db)):
    asset = db.get(ArtworkAsset, asset_id)
    design = db.get(SavedDesign, asset.design_id) if asset and asset.design_id else None
    if asset is None or design is None or design.seller_id != user.id or design.status not in {"ORDERED", "IN_PRODUCTION"}:
        raise HTTPException(404, {"code": "ASSET_NOT_FOUND", "message": "Artwork not found."})
    return private_response(asset.storage_key, asset.media_type)


@admin_router.get("/{asset_id}")
def admin_download_artwork(asset_id: str, db: Session = Depends(get_db)):
    asset = db.get(ArtworkAsset, asset_id)
    if asset is None:
        raise HTTPException(404, {"code": "ASSET_NOT_FOUND", "message": "Artwork not found."})
    return private_response(asset.storage_key, asset.media_type)
