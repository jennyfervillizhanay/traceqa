"""Download real exports and validate PDF layout/workbook data without exposing credentials."""

import argparse
import hashlib
import json
from io import BytesIO
from math import ceil
from pathlib import Path

import httpx
import pymupdf
from openpyxl import load_workbook
from PIL import Image, ImageDraw

root = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser()
parser.add_argument("--url", default="http://localhost:8094")
args = parser.parse_args()
private = dict(
    line.split(": ", 1)
    for line in (root / ".local-credentials").read_text().splitlines()
    if ": " in line
)
out = root / ".local-review/exports"
out.mkdir(parents=True, exist_ok=True)
previews = root / ".local-review/tmp/pdfs"
previews.mkdir(parents=True, exist_ok=True)
results = []
with httpx.Client(base_url=args.url, timeout=60) as client:
    response = client.post(
        "/api/v1/auth/login",
        json={"email": private["Correo"], "password": private["Contraseña"]},
    )
    if response.status_code != 200:
        raise RuntimeError("No se pudo autenticar la revisión de exportaciones.")
    client.headers["X-CSRF-Token"] = response.json()["csrf"]
    try:
        project = client.get("/api/v1/projects").json()[0]
        release = client.get(
            "/api/v1/releases", params={"project_id": project["id"]}
        ).json()["items"][0]
        params = {"project_id": project["id"], "release_id": release["id"]}
        metrics = client.get("/api/v1/dashboard", params=params).json()["metrics"]
        for report in [
            "executive",
            "coverage",
            "execution",
            "defects",
            "traceability",
            "gates",
            "readiness",
            "audit",
        ]:
            record = {"report": report}
            for format in ["pdf", "xlsx"]:
                response = client.get(
                    f"/api/v1/reports/{report}.{format}", params=params
                )
                response.raise_for_status()
                content = response.content
                (out / f"{report}.{format}").write_bytes(content)
                record[format + "_bytes"] = len(content)
                record[format + "_sha256"] = hashlib.sha256(content).hexdigest()
                if format == "pdf":
                    doc = pymupdf.open(stream=content, filetype="pdf")
                    images = []
                    for page in doc:
                        assert page.get_text().strip(), "Empty PDF page"
                        for b in page.get_text("blocks"):
                            assert (
                                b[0] >= 0
                                and b[1] >= 0
                                and b[2] <= page.rect.width + 1
                                and b[3] <= page.rect.height + 1
                            ), "Text outside PDF page"
                        pix = page.get_pixmap(matrix=pymupdf.Matrix(0.7, 0.7))
                        images.append(
                            Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
                        )
                    assert doc[0].get_images(), "Missing logo"
                    record["pdf_pages"] = len(doc)
                    record["pdf_page_issues"] = []
                    w, h = images[0].size
                    sheet = Image.new(
                        "RGB", (w * 3, (h + 20) * ceil(len(images) / 3)), "#dde3ed"
                    )
                    draw = ImageDraw.Draw(sheet)
                    for index, image in enumerate(images):
                        x, y = index % 3 * w, index // 3 * (h + 20)
                        sheet.paste(image, (x, y))
                        draw.text(
                            (x + 5, y + h + 2), f"{report} - {index + 1}", fill="black"
                        )
                    sheet.save(previews / f"{report}-pages.png")
                    if report == "executive":
                        doc[0].get_pixmap(matrix=pymupdf.Matrix(1.4, 1.4)).save(
                            previews / "executive-first.png"
                        )
                else:
                    book = load_workbook(BytesIO(content))
                    summary = book["Resumen"]
                    assert (
                        summary["C9"].value == metrics["planned"]
                        and summary["C10"].value == metrics["executed"]
                    )
                    assert (
                        summary["C11"].value == metrics["passed"]
                        and summary["C12"].value == metrics["failed"]
                    )
                    assert len(summary._images) == 1
                    dist = dict(
                        book["Distribución"].iter_rows(
                            min_row=7,
                            max_row=12,
                            min_col=2,
                            max_col=3,
                            values_only=True,
                        )
                    )
                    assert sum(dist.values()) == metrics["planned"]
                    reconciliation = (
                        summary["C9"].value
                        - summary["C10"].value
                        - summary["C13"].value
                        - book["Distribución"]["C10"].value
                    )
                    assert reconciliation == 0
                    assert summary["C23"].value == "=C9-C10-C13-'Distribución'!C10"
                    record["xlsx_sheets"] = book.sheetnames
                    record["reconciliation"] = reconciliation
            results.append(record)
        filtered = client.get(
            "/api/v1/reports/traceability.xlsx", params={**params, "q": "REQ-005"}
        )
        filtered.raise_for_status()
        book = load_workbook(BytesIO(filtered.content))
        assert (
            book["Trazabilidad"].max_row == 7
            and book["Trazabilidad"]["B7"].value == "REQ-005"
        )
        assert book["Resumen"]["C9"].value == metrics["planned"]
        (root / "docs/verification/prepublication/exports.json").write_text(
            json.dumps(
                {
                    "metrics": metrics,
                    "reports": results,
                    "filtered_detail_rows": 1,
                    "filtered_summary_preserves_scope": True,
                    "native_office_recalculation": False,
                    "previews_temporary": True,
                },
                indent=2,
            )
            + "\n"
        )
    finally:
        client.post("/api/v1/auth/logout").raise_for_status()
print(
    "16 exportaciones reales y filtro de detalle comprobados; previsualizaciones internas temporales preparadas."
)
