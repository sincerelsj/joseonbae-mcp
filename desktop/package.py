"""Build a deterministic, allowlisted extension. Do not include project or user files."""
from pathlib import Path
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

root = Path(__file__).resolve().parents[1]
out = root / "build"
files = {"manifest.json": root / "desktop" / "manifest.json",
         "server.cjs": out / "desktop-server.cjs",
         "personal.html": out / "personal.html", "THIRD-PARTY-NOTICES.txt": out / "desktop-notices.txt"}
with ZipFile(out / "joseonbae.mcpb", "w") as archive:
    for name, path in files.items():
        archive.writestr(ZipInfo(name), path.read_bytes(), compress_type=ZIP_DEFLATED)
with ZipFile(out / "joseonbae-personal.zip", "w") as archive:
    for name, path in (("시작하기.md", root / "builder/knowledge/personal.md"),
                       ("joseonbae-offline.html", out / "joseonbae-offline.html"),
                       ("joseonbae.mcpb", out / "joseonbae.mcpb")):
        data = path.read_bytes()
        if name == "시작하기.md":
            data = (root / "desktop/quickstart.md").read_bytes() + b"\n\n" + data
        archive.writestr(ZipInfo(name), data, compress_type=ZIP_DEFLATED)
print(out / "joseonbae-personal.zip")
