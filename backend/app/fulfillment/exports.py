import io
from decimal import Decimal
from pathlib import Path

from PIL import Image, ImageDraw

from app.core.config import settings
from app.core.storage import s3_client
from app.models import PrintJob, ProductionAsset


def pixels(size: Decimal, unit: str, dpi: int) -> int:
    inches = float(size) / (25.4 if unit == "mm" else 2.54 if unit == "cm" else 1)
    return max(1, round(inches * dpi))


def store_private_asset(key: str, content: bytes, media_type: str) -> None:
    if settings.active_storage_backend == "local":
        path = Path(settings.local_upload_dir) / key
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content)
        return
    if not settings.s3_private_bucket:
        raise RuntimeError("S3_PRIVATE_BUCKET is required for production assets")
    s3_client().put_object(
        Bucket=settings.s3_private_bucket,
        Key=key,
        Body=content,
        ContentType=media_type,
        ServerSideEncryption="AES256",
    )


def export_production_assets(db, job: PrintJob, print_areas) -> list[ProductionAsset]:
    assets = []
    for area in print_areas:
        width, height = pixels(area.physical_width, area.unit, area.target_dpi), pixels(area.physical_height, area.unit, area.target_dpi)
        image = Image.new("RGBA", (width, height), (255, 255, 255, 0))
        key = f"production/{job.id}/{area.view.lower().replace(' ', '-')}-{area.code}.png"
        image_buffer = io.BytesIO()
        image.save(image_buffer, format="PNG", dpi=(area.target_dpi, area.target_dpi))
        store_private_asset(key, image_buffer.getvalue(), "image/png")
        asset = ProductionAsset(print_job_id=job.id, view=area.view, kind="PRINT_PNG", storage_key=key,
                                width_px=width, height_px=height, dpi=area.target_dpi)
        db.add(asset); assets.append(asset)
    spec = Image.new("RGB", (1240, 1754), "white")
    draw = ImageDraw.Draw(spec)
    draw.multiline_text((80, 80), f"Printezy.shop production specification\nJob: {job.id}\nProduct: {job.product_id}\nQuantity: {job.quantity}\nViews: {', '.join(area.view for area in print_areas) or 'None'}", fill="black", spacing=16)
    buffer = io.BytesIO(); spec.save(buffer, format="PDF", resolution=150)
    spec_key = f"production/{job.id}/specification.pdf"
    store_private_asset(spec_key, buffer.getvalue(), "application/pdf")
    asset = ProductionAsset(print_job_id=job.id, view="ALL", kind="SPECIFICATION_PDF", storage_key=spec_key)
    db.add(asset); assets.append(asset)
    return assets
