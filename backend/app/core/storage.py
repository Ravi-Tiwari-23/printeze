import io
import re
import uuid
from pathlib import Path

from botocore.exceptions import BotoCoreError, ClientError
from fastapi import HTTPException, UploadFile
from PIL import Image, UnidentifiedImageError

from app.core.config import settings

ALLOWED_TYPES = {"image/png": ".png", "image/jpeg": ".jpg", "application/pdf": ".pdf"}
MAX_UPLOAD_BYTES = 20 * 1024 * 1024


def s3_client():
    import boto3
    return boto3.client("s3", region_name=settings.aws_region)


def media_url(key):
    return f"/api/v1/media/{key}"


def upload_exists(key):
    if ".." in key or key.startswith("/") or "\\" in key: return False
    if settings.active_storage_backend == "local": return (Path(settings.local_upload_dir) / key).is_file()
    try:
        s3_client().head_object(Bucket=settings.s3_private_bucket, Key=key)
        return True
    except (BotoCoreError, ClientError):
        return False


async def save_upload(upload: UploadFile, folder: str = "designs", public: bool = False) -> tuple[str, int]:
    if upload.content_type not in ALLOWED_TYPES: raise HTTPException(415, detail="Upload a PNG, JPG or PDF file.")
    content = await upload.read(MAX_UPLOAD_BYTES + 1)
    if len(content) > MAX_UPLOAD_BYTES: raise HTTPException(413, detail="Files must be 20 MB or smaller.")
    if not content: raise HTTPException(400, detail="The selected file is empty.")
    if upload.content_type.startswith("image/"):
        try:
            with Image.open(io.BytesIO(content)) as image:
                if image.format not in ["PNG", "JPEG"] or image.width*image.height > 40_000_000: raise ValueError()
                if (image.format == "PNG") != (upload.content_type == "image/png"): raise ValueError()
                image.verify()
        except (UnidentifiedImageError, OSError, ValueError, Image.DecompressionBombError):
            raise HTTPException(415, detail="The file is not a supported valid image.")
    elif not content.startswith(b"%PDF-"): raise HTTPException(415, detail="The file is not a valid PDF.")
    safe_folder = "/".join(re.sub(r"[^a-zA-Z0-9_-]", "", part) for part in folder.split("/") if part)
    filename = f"{uuid.uuid4().hex}{ALLOWED_TYPES[upload.content_type]}"
    key = f"{safe_folder}/{filename}"
    if settings.active_storage_backend == "local":
        destination = Path(settings.local_upload_dir) / safe_folder
        destination.mkdir(parents=True, exist_ok=True)
        (destination / filename).write_bytes(content)
    else:
        bucket = settings.s3_public_bucket if public else settings.s3_private_bucket
        if not bucket: raise HTTPException(503, detail="Object storage bucket is not configured.")
        try: s3_client().put_object(Bucket=bucket, Key=key, Body=content, ContentType=upload.content_type, ServerSideEncryption="AES256")
        except (BotoCoreError, ClientError) as exc:
            raise HTTPException(503, detail="Object storage upload failed. Please retry.") from exc
    return key, len(content)
