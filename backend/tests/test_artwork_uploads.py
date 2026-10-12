import io
from pathlib import Path
from tempfile import TemporaryDirectory

from PIL import Image
from test_saved_designs import authenticate

from app.core.config import settings

pytest_plugins = ("test_saved_designs",)


def image_bytes(image_format: str, size: tuple[int, int] = (800, 800)) -> bytes:
    stream = io.BytesIO()
    Image.new("RGB", size, "red").save(stream, format=image_format)
    return stream.getvalue()


def test_png_jpeg_webp_signatures_private_storage_and_cross_owner_denial(design_client) -> None:
    client, _sessions, identities = design_client
    previous = settings.local_upload_dir
    with TemporaryDirectory(dir=Path.cwd()) as directory:
        settings.local_upload_dir = Path(directory)
        headers = authenticate(client, identities[1])
        created = []
        for image_format, media_type, extension in (("PNG", "image/png", "png"), ("JPEG", "image/jpeg", "jpg"), ("WEBP", "image/webp", "webp")):
            response = client.post("/api/v1/artwork", headers=headers,
                                   files={"file": (f"../../unsafe.{extension}", image_bytes(image_format), media_type)})
            assert response.status_code == 201
            created.append(response.json()["id"])
        assert len(list(Path(directory).rglob("*.*"))) == 3
        assert client.get(f"/api/v1/artwork/{created[0]}").status_code == 200
        authenticate(client, identities[2])
        assert client.get(f"/api/v1/artwork/{created[0]}").status_code == 404
        settings.local_upload_dir = previous


def test_deceptive_image_type_and_resolution_warning(design_client) -> None:
    client, _sessions, identities = design_client
    previous = settings.local_upload_dir
    with TemporaryDirectory(dir=Path.cwd()) as directory:
        settings.local_upload_dir = Path(directory)
        headers = authenticate(client, identities[1])
        deceptive = client.post("/api/v1/artwork", headers=headers,
                                files={"file": ("looks-like.png", image_bytes("JPEG"), "image/png")})
        assert deceptive.status_code == 415
        low_resolution = client.post("/api/v1/artwork", headers=headers,
                                     files={"file": ("tiny.png", image_bytes("PNG", (100, 100)), "image/png")})
        assert low_resolution.status_code == 201
        assert low_resolution.json()["resolution_warning"] is True
        settings.local_upload_dir = previous
