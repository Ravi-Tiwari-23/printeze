from pathlib import Path

from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse, RedirectResponse

from app.core.config import settings
from app.core.storage import s3_client

router=APIRouter(tags=["product media"])

@router.get("/media/{key:path}")
def product_media(key: str):
    # Only product photos are public; customer artwork and proofs stay private.
    if not key.startswith("products/") or ".." in key or "\\" in key: raise HTTPException(404, detail="Image unavailable.")
    if settings.active_storage_backend == "local":
        path=Path(settings.local_upload_dir)/key
        if not path.is_file(): raise HTTPException(404, detail="Image unavailable.")
        return FileResponse(path, headers={"Cache-Control":"public, max-age=3600", "X-Content-Type-Options":"nosniff"})
    if not settings.s3_public_bucket: raise HTTPException(503, detail="Product storage unavailable.")
    return RedirectResponse(s3_client().generate_presigned_url("get_object", Params={"Bucket":settings.s3_public_bucket,"Key":key}, ExpiresIn=3600))
