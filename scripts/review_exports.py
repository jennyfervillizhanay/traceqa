"""Optional PDF rendering and workbook structure review; no native Office execution."""

import json
from math import ceil
from pathlib import Path

import pymupdf
from openpyxl import load_workbook
from PIL import Image, ImageDraw

root = Path(__file__).resolve().parents[1] / "docs/verification"
document = pymupdf.open(root / "e2e-executive.pdf")
issues = []
previews = []
for file in root.glob("pdf-review-*.png"):
    file.unlink()
for index, page in enumerate(document):
    if not page.get_text().strip():
        issues.append({"page": index + 1, "issue": "empty"})
    for block in page.get_text("blocks"):
        if (
            block[0] < 0
            or block[1] < 0
            or block[2] > page.rect.width + 1
            or block[3] > page.rect.height + 1
        ):
            issues.append({"page": index + 1, "issue": "outside_page"})
    pixels = page.get_pixmap(matrix=pymupdf.Matrix(0.7, 0.7))
    previews.append(
        Image.frombytes("RGB", [pixels.width, pixels.height], pixels.samples)
    )
    if index in (0, len(document) - 1):
        page.get_pixmap(matrix=pymupdf.Matrix(1.3, 1.3)).save(
            root / f"pdf-review-{index + 1}.png"
        )
width, height = previews[0].size
sheet = Image.new(
    "RGB", (3 * width, ceil(len(previews) / 3) * (height + 20)), "#dde3ed"
)
canvas = ImageDraw.Draw(sheet)
for index, preview in enumerate(previews):
    x, y = index % 3 * width, index // 3 * (height + 20)
    sheet.paste(preview, (x, y))
    canvas.text((x + 10, y + height + 3), f"Página {index + 1}", fill="black")
sheet.save(root / "pdf-pages-review.png")
workbook = load_workbook(root / "e2e-executive.xlsx")
summary = workbook["Resumen"]
result = {
    "pdf_pages": len(document),
    "logo_images_first_page": len(document[0].get_images()),
    "page_issues": issues,
    "excel_sheets": {
        tab.title: {
            "rows": tab.max_row,
            "filter": tab.auto_filter.ref,
            "frozen": tab.freeze_panes,
            "charts": len(tab._charts),
            "print_area": str(tab.print_area),
        }
        for tab in workbook
    },
    "planned": summary["C9"].value,
    "reconciliation_from_sources": summary["C9"].value
    - summary["C10"].value
    - summary["C13"].value,
    "formula": summary["C23"].value,
    "native_office_recalculation_verified": False,
}
(root / "exports-review.json").write_text(
    json.dumps(result, indent=2, ensure_ascii=False) + "\n"
)
assert not issues and result["logo_images_first_page"] >= 1
assert summary["C23"].value == "=C9-C10-C13"
print(json.dumps(result, ensure_ascii=False))
