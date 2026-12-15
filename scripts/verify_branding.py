"""Validate the canonical vectors and transparent derived PNGs, without raster embeddings."""

import json
from pathlib import Path
from xml.etree import ElementTree as ET

from PIL import Image

root = Path(__file__).resolve().parents[1]
folder = root / "frontend/public/branding"
checked = []
for file in sorted(folder.glob("*.svg")):
    source = file.read_text()
    document = ET.fromstring(source)
    tags = {node.tag.split("}")[-1] for node in document.iter()}
    assert not tags.intersection(
        {"image", "feImage", "foreignObject", "script", "text"}
    ), file.name
    assert "base64" not in source.casefold() and "data:" not in source.casefold(), (
        file.name
    )
    assert "path" in tags and "viewBox" in document.attrib
    png = file.with_suffix(".png")
    with Image.open(png) as bitmap:
        assert bitmap.mode == "RGBA" and bitmap.getextrema()[3] == (0, 255), png.name
        if file.name.startswith("traceqa"):
            assert bitmap.width >= 3000
    checked.append(
        {
            "file": file.name,
            "svg_bytes": file.stat().st_size,
            "raster_embedded": False,
            "transparent_png": True,
        }
    )
(root / "docs/verification/refinement/branding.json").write_text(
    json.dumps({"vectors": checked, "all_passed": True}, indent=2) + "\n"
)
print(
    f"{len(checked)} SVG verificados: geometría real, sin raster ni Base64; PNG transparentes."
)
