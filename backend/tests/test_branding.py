from io import BytesIO
from pathlib import Path

from openpyxl import load_workbook
from PIL import Image

from app.reports import BRAND, make_excel

ROOT = Path(__file__).resolve().parents[2]


def test_reports_use_transparent_branding():
    with Image.open(BRAND) as logo:
        assert logo.mode == "RGBA" and logo.width >= 3000
        assert logo.getextrema()[3] == (0, 255)


def test_excel_embeds_corporate_logo_without_changing_metrics():
    metrics = {
        "requirements": 120,
        "covered": 108,
        "planned": 240,
        "executed": 216,
        "passed": 198,
        "failed": 18,
        "pending": 24,
        "open_defects": 18,
        "critical": 2,
        "coverage": 90,
        "approval": 91.7,
        "progress": 90,
        "traceability": 90,
        "mandatory": 100,
    }
    book = load_workbook(BytesIO(make_excel("Calidad", "Datos de demostración", {"metrics": metrics}, {})))
    assert len(book["Resumen"]._images) == 1
    assert book["Resumen"]["C9"].value == 240
    assert book["Resumen"]["C23"].value == "=C9-C10-C13-'Distribución'!C10"


def test_export_distribution_includes_all_six_states():
    states = {"Aprobada": 1, "Fallida": 1, "Pendiente": 1, "En ejecución": 1, "Bloqueada": 1, "Omitida": 1}
    snap = {
        "metrics": {
            "requirements": 2,
            "covered": 2,
            "planned": 6,
            "executed": 4,
            "passed": 1,
            "failed": 1,
            "pending": 1,
        },
        "distribution": states,
    }
    book = load_workbook(BytesIO(make_excel("Calidad", "Datos sintéticos", snap, {})))
    rows = list(book["Distribución"].iter_rows(min_row=7, max_row=12, min_col=2, max_col=3, values_only=True))
    assert dict(rows) == states
    assert book["Distribución"]["C10"].value == 1
    assert book["Resumen"]["C23"].value == "=C9-C10-C13-'Distribución'!C10"
    summary = book["Resumen"]
    assert (
        summary["C9"].value - summary["C10"].value - summary["C13"].value - book["Distribución"]["C10"].value
        == 0
    )
