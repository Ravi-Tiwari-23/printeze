import io
from decimal import Decimal
from pathlib import Path

from PIL import Image, ImageColor, ImageDraw, ImageFont, UnidentifiedImageError

from app.core.config import settings
from app.core.storage import s3_client
from app.models import ArtworkAsset, PrintJob, ProductionAsset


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


def source_artwork(db, asset_id: str) -> Image.Image | None:
    asset = db.get(ArtworkAsset, asset_id) if hasattr(db, "get") else None
    if asset is None:
        return None
    try:
        if settings.active_storage_backend == "local":
            return Image.open(Path(settings.local_upload_dir) / asset.storage_key).convert("RGBA")
        body = s3_client().get_object(Bucket=settings.s3_private_bucket, Key=asset.storage_key)["Body"].read()
        return Image.open(io.BytesIO(body)).convert("RGBA")
    except (FileNotFoundError, UnidentifiedImageError, OSError):
        return None


def render_canvas(db, job: PrintJob, area, width: int, height: int) -> Image.Image:
    output = Image.new("RGBA", (width, height), (255, 255, 255, 0))
    canvases = (getattr(job, "design_snapshot", None) or {}).get("canvases", [])
    canvas = next((item for item in canvases if item.get("view") == area.view), None)
    if not canvas:
        return output
    bounds = getattr(area, "position", None) or {"left": 0, "top": 0, "width": 1, "height": 1}
    for layer in canvas.get("layers", []):
        if layer.get("print_area_id") and layer["print_area_id"] != getattr(area, "id", None):
            continue
        rel_x = (float(layer.get("x", 0)) - bounds["left"]) / bounds["width"]
        rel_y = (float(layer.get("y", 0)) - bounds["top"]) / bounds["height"]
        rel_w = float(layer.get("width", 0)) / bounds["width"]
        rel_h = float(layer.get("height", 0)) / bounds["height"]
        box_w, box_h = max(1, round(rel_w * width)), max(1, round(rel_h * height))
        layer_image = Image.new("RGBA", (box_w, box_h), (255, 255, 255, 0))
        if layer.get("kind") == "text" and layer.get("text"):
            style = layer.get("style") or {}
            try:
                fill = ImageColor.getrgb(style.get("fill", "#000000")) + (255,)
            except ValueError:
                fill = (0, 0, 0, 255)
            font = ImageFont.load_default(size=max(10, round(box_h * .65)))
            ImageDraw.Draw(layer_image).text((0, 0), str(layer["text"]), fill=fill, font=font)
        elif layer.get("kind") == "image" and layer.get("asset_id"):
            artwork = source_artwork(db, layer["asset_id"])
            if artwork is not None:
                artwork.thumbnail((box_w, box_h), Image.Resampling.LANCZOS)
                layer_image.alpha_composite(artwork, ((box_w - artwork.width) // 2, (box_h - artwork.height) // 2))
        rotation = float(layer.get("rotation", 0))
        if rotation:
            layer_image = layer_image.rotate(-rotation, expand=True, resample=Image.Resampling.BICUBIC)
        output.alpha_composite(layer_image, (round(rel_x * width), round(rel_y * height)))
    return output


def export_production_assets(db, job: PrintJob, print_areas) -> list[ProductionAsset]:
    assets = []
    for area in print_areas:
        width, height = pixels(area.physical_width, area.unit, area.target_dpi), pixels(area.physical_height, area.unit, area.target_dpi)
        image = render_canvas(db, job, area, width, height)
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
