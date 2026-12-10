"""The identical public starter ships via HTTP and in the personal download."""
from io import BytesIO
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

ASSETS = Path(__file__).resolve().parents[1] / "miniapp"
FILES = ("index.html", "app.js", "client.js", "style.css", "openapi.json", "README.md")


def starter_zip():
    buffer = BytesIO()
    with ZipFile(buffer, "w") as archive:
        for name in FILES:
            archive.writestr(ZipInfo(name), (ASSETS / name).read_bytes(), compress_type=ZIP_DEFLATED)
    return buffer.getvalue()
