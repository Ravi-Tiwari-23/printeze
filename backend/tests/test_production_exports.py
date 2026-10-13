from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace

from PIL import Image
from sqlalchemy import select
from test_order_confirmation import checkout_order

from app.core.config import settings
from app.fulfillment.confirmation import VerifiedPaymentEvent, confirm_payment
from app.fulfillment.exports import export_production_assets
from app.models import PrintArea, ProductionAsset

pytest_plugins = ("test_saved_designs",)


def test_exports_have_physical_pixel_dimensions_dpi_and_separate_views(design_client) -> None:
    client, sessions, identities = design_client
    with sessions.begin() as db:
        db.add_all([
            PrintArea(product_id=identities["product_id"], name="Front", code="front", view="Front",
                      position={"left": 0, "top": 0, "width": 1, "height": 1}, physical_width=25.4,
                      physical_height=50.8, unit="mm", target_dpi=100),
            PrintArea(product_id=identities["product_id"], name="Back", code="back", view="Back",
                      position={"left": 0, "top": 0, "width": 1, "height": 1}, physical_width=50.8,
                      physical_height=25.4, unit="mm", target_dpi=100),
        ])
    order = checkout_order(client, sessions, identities, 1)
    previous = settings.local_upload_dir
    with TemporaryDirectory(dir=Path.cwd()) as directory:
        settings.local_upload_dir = Path(directory)
        with sessions() as db:
            result = confirm_payment(db, VerifiedPaymentEvent(event_id="export-event", payment_intent_id=order["payment_intent"]["id"], status="PAID", signature_verified=True))
        with sessions() as db:
            assets = list(db.scalars(select(ProductionAsset).where(ProductionAsset.print_job_id == result.print_job_ids[0])))
            pngs = [asset for asset in assets if asset.kind == "PRINT_PNG"]
            assert {(asset.view, asset.width_px, asset.height_px, asset.dpi) for asset in pngs} == {
                ("Front", 100, 200, 100), ("Back", 200, 100, 100)}
            for asset in pngs:
                with Image.open(Path(directory) / asset.storage_key) as image:
                    assert image.mode == "RGBA"
            pdf = next(asset for asset in assets if asset.kind == "SPECIFICATION_PDF")
            assert (Path(directory) / pdf.storage_key).read_bytes().startswith(b"%PDF")
        settings.local_upload_dir = previous


def test_exports_use_encrypted_private_s3_objects_in_production(monkeypatch) -> None:
    uploads = []

    class FakeS3:
        def put_object(self, **values):
            uploads.append(values)

    class Collector:
        def add(self, _value):
            pass

    previous_backend, previous_bucket = settings.storage_backend, settings.s3_private_bucket
    try:
        settings.storage_backend, settings.s3_private_bucket = "s3", "private-production"
        monkeypatch.setattr("app.fulfillment.exports.s3_client", lambda: FakeS3())
        area = SimpleNamespace(
            physical_width=25.4, physical_height=25.4, unit="mm", target_dpi=100,
            view="Front", code="front",
        )
        job = SimpleNamespace(id="job-s3", product_id="product-1", quantity=2)
        assets = export_production_assets(Collector(), job, [area])
    finally:
        settings.storage_backend, settings.s3_private_bucket = previous_backend, previous_bucket

    assert len(assets) == len(uploads) == 2
    assert {item["ContentType"] for item in uploads} == {"image/png", "application/pdf"}
    assert all(item["Bucket"] == "private-production" for item in uploads)
    assert all(item["ServerSideEncryption"] == "AES256" for item in uploads)


def test_exports_render_saved_text_layers_into_production_artwork() -> None:
    class Collector:
        def add(self, _value):
            pass

    area = SimpleNamespace(
        physical_width=25.4, physical_height=25.4, unit="mm", target_dpi=100,
        view="Front", code="front", position={"left": 0, "top": 0, "width": 1, "height": 1},
    )
    job = SimpleNamespace(
        id="job-render", product_id="product-1", quantity=1,
        design_snapshot={"canvases": [{"view": "Front", "layers": [{
            "id": "text-1", "kind": "text", "x": .1, "y": .1, "width": .8, "height": .3,
            "rotation": 0, "text": "PRINT ME", "style": {"fill": "#112233"},
        }]}]},
    )
    previous = settings.local_upload_dir
    with TemporaryDirectory(dir=Path.cwd()) as directory:
        settings.local_upload_dir = Path(directory)
        export_production_assets(Collector(), job, [area])
        with Image.open(Path(directory) / "production/job-render/front-front.png") as image:
            assert image.getchannel("A").getbbox() is not None
    settings.local_upload_dir = previous
