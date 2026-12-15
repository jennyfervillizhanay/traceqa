from datetime import datetime
from io import BytesIO
from math import ceil
from pathlib import Path
from xml.sax.saxutils import escape
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Depends, HTTPException, Response
from openpyxl import Workbook
from openpyxl.chart import BarChart, Reference
from openpyxl.drawing.image import Image as ExcelImage
from openpyxl.formatting.rule import ColorScaleRule
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter
from openpyxl.workbook.properties import CalcProperties
from reportlab.graphics.charts.barcharts import VerticalBarChart
from reportlab.graphics.shapes import Drawing
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import Image, PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
from sqlalchemy import select
from sqlalchemy.orm import Session

from . import models as m
from .auth import current
from .db import get_db
from .quality import snapshot
from .resources import commit, project_access, record

router = APIRouter(prefix="/api/v1/reports", tags=["Informes"])
TITLES = {
    "executive": "Informe ejecutivo de calidad",
    "coverage": "Cobertura de requisitos",
    "execution": "Ejecución de pruebas",
    "defects": "Informe de defectos",
    "traceability": "Matriz de trazabilidad",
    "gates": "Evaluación de Quality Gates",
    "readiness": "Preparación de release",
    "audit": "Registro de auditoría",
}
BRAND = Path(__file__).resolve().parents[1] / "assets" / "branding" / "traceqa-light.png"
ENTITY_LABELS = {
    "projects": "Proyectos",
    "requirements": "Requisitos",
    "tests": "Casos de prueba",
    "executions": "Ejecuciones",
    "defects": "Defectos",
    "releases": "Releases",
    "activities": "Actividades",
    "imports": "Importaciones",
    "reports": "Informes",
    "suites": "Suites",
    "cycles": "Ciclos",
    "users": "Usuarios",
    "auth": "Autenticación",
    "security": "Seguridad",
    "profile": "Perfil",
}
LABELS = {
    "requirements": "Requisitos totales",
    "covered": "Requisitos cubiertos",
    "planned": "Casos planificados",
    "executed": "Casos ejecutados",
    "passed": "Aprobados",
    "failed": "Fallidos",
    "pending": "Pendientes",
    "open_defects": "Defectos abiertos",
    "critical": "Críticos abiertos",
    "coverage": "Cobertura (%)",
    "approval": "Aprobación sobre veredictos (%)",
    "progress": "Ejecución sobre planificadas (%)",
    "traceability": "Trazabilidad (%)",
    "mandatory": "Obligatorias aprobadas (%)",
}


DISTRIBUTION_STATES = ("Aprobada", "Fallida", "Pendiente", "En ejecución", "Bloqueada", "Omitida")


def distribution(snap):
    fallback = {
        "Aprobada": snap["metrics"]["passed"],
        "Fallida": snap["metrics"]["failed"],
        "Pendiente": snap["metrics"]["pending"],
    }
    return {key: snap.get("distribution", fallback).get(key, 0) for key in DISTRIBUTION_STATES}


def safe(value):
    if isinstance(value, str) and value.lstrip().startswith(("=", "+", "-", "@", "\t", "\r")):
        return "'" + value
    return value


def datasets(db, project_id, release_id, report, snap, q, status, area):
    rows = [
        r
        for r in snap["matrix"]
        if (not q or q.casefold() in f"{r['reference']} {r['title']}".casefold())
        and (not status or r["status"] == status)
        and (not area or r["area"] == area)
    ]
    result = {}
    if report in ("coverage", "traceability", "executive", "readiness"):
        result["Trazabilidad"] = [
            ["Requisito", "Descripción", "Área", "Cobertura", "Casos", "Ejecutadas", "Aprobadas", "Release"],
            *[
                [
                    r["reference"],
                    r["title"],
                    r["area"],
                    "Cubierto" if r["covered"] else "Sin cobertura",
                    r["test_count"],
                    r["execution_count"],
                    r["passed"],
                    r["release_id"],
                ]
                for r in rows
            ],
        ]
    if report in ("gates", "executive", "readiness"):
        result["Quality Gates"] = [
            ["Criterio", "Esperado", "Obtenido", "Resultado", "Evidencia"],
            *[
                [
                    g["label"],
                    f"{g['operator']} {g['expected']}{g['unit']}",
                    g["actual"],
                    "Cumple" if g["passed"] else "No cumple",
                    g["evidence"],
                ]
                for g in snap["gates"]
            ],
        ]
    cls = {"execution": m.Execution, "defects": m.Defect, "audit": m.Audit}.get(report)
    if cls:
        stmt = select(cls).where(cls.project_id == project_id)
        if cls != m.Audit:
            stmt = stmt.where(cls.archived.is_(False))
            if release_id:
                stmt = stmt.where(cls.release_id == release_id)
        objects = list(db.scalars(stmt.order_by(cls.id)))
        if q:
            objects = [r for r in objects if q.casefold() in (getattr(r, "title", "") + str(r.id)).casefold()]
        if status and hasattr(cls, "status"):
            objects = [r for r in objects if r.status == status]
        if report == "audit":
            result["Auditoría"] = [
                ["ID", "Fecha", "Usuario", "Entidad", "Acción", "Resultado"],
                *[
                    [
                        r.id,
                        r.timestamp.astimezone(ZoneInfo("Europe/Madrid")).replace(tzinfo=None),
                        r.user_id,
                        ENTITY_LABELS.get(r.entity, r.entity),
                        r.action,
                        r.result,
                    ]
                    for r in objects
                ],
            ]
        elif report == "execution":
            result["Ejecuciones"] = [
                ["ID", "Caso", "Descripción", "Estado", "Entorno", "Duración (s)", "Responsable"],
                *[
                    [r.id, r.test_case_id, r.title, r.status, r.environment, r.duration, r.owner]
                    for r in objects
                ],
            ]
        else:
            result["Defectos"] = [
                ["ID", "Descripción", "Severidad", "Prioridad", "Estado", "Responsable", "Requisito", "Caso"],
                *[
                    [
                        r.id,
                        r.title,
                        r.severity,
                        r.priority,
                        r.status,
                        r.owner,
                        r.requirement_id,
                        r.test_case_id,
                    ]
                    for r in objects
                ],
            ]
    return result


def make_excel(title, context, snap, tables):
    workbook = Workbook()
    workbook.remove(workbook.active)
    workbook.calculation = CalcProperties(
        calcMode="autoNoTable", iterate=True, iterateCount=100, iterateDelta=0.001
    )
    all_tables = {
        "Resumen": [["Indicador", "Valor"], *[[LABELS[k], v] for k, v in snap["metrics"].items()]],
        "Distribución": [
            ["Estado", "Casos", "Sobre planificadas (%)"],
            *[
                [
                    key,
                    value,
                    round(value / snap["metrics"]["planned"] * 100, 1) if snap["metrics"]["planned"] else 0,
                ]
                for key, value in distribution(snap).items()
            ],
        ],
        **tables,
    }
    for name, data in all_tables.items():
        sheet = workbook.create_sheet(name)
        sheet.sheet_view.showGridLines = False
        sheet.column_dimensions["A"].width = 2
        sheet["B2"], sheet["B3"], sheet["B4"] = title, name, safe(context)
        sheet["B2"].font = Font(name="Inter", size=14, bold=True, color="0B1935")
        for row_idx, values in enumerate(data, 6):
            for col_idx, value in enumerate(values, 2):
                cell = sheet.cell(row_idx, col_idx, safe(value))
                cell.font = Font(name="Inter", size=10, color="0B1935", bold=row_idx == 6)
                cell.alignment = Alignment(vertical="center", wrap_text=True)
                if row_idx == 6:
                    cell.fill = PatternFill("solid", fgColor="0B1935")
                    cell.font = Font(name="Inter", size=10, bold=True, color="FFFFFF")
                elif row_idx % 2:
                    cell.fill = PatternFill("solid", fgColor="F5F7FA")
                if isinstance(value, datetime):
                    cell.number_format = "dd/mm/yyyy hh:mm"
                elif isinstance(value, float):
                    cell.number_format = "0.0"
            sheet.row_dimensions[row_idx].height = 42 if name != "Resumen" else 24
        for column in range(2, len(data[0]) + 2):
            sheet.column_dimensions[get_column_letter(column)].width = (
                44 if column == 3 and name != "Resumen" else 25
            )
        last_column = get_column_letter(len(data[0]) + 1)
        sheet.merge_cells(f"B2:{last_column}2")
        sheet.merge_cells(f"B4:{last_column}4")
        sheet["B4"].alignment = Alignment(wrap_text=True, vertical="center")
        sheet["B4"].font = Font(name="Inter", size=10, color="52647E")
        sheet.row_dimensions[4].height = 48
        for row_idx in range(7, sheet.max_row + 1):
            lines = max(
                sum(
                    max(1, ceil(len(line) / max(10, sheet.column_dimensions[cell.column_letter].width - 2)))
                    for line in str(cell.value or "").split("\n")
                )
                for cell in sheet[row_idx][1 : len(data[0]) + 1]
            )
            sheet.row_dimensions[row_idx].height = max(24, lines * 14 + 8)
        sheet.freeze_panes = "C7"
        sheet.auto_filter.ref = f"B6:{get_column_letter(len(data[0]) + 1)}{sheet.max_row}"
        sheet.print_title_rows = "1:6"
        sheet.print_options.horizontalCentered = True
        sheet.sheet_properties.pageSetUpPr.fitToPage = True
        sheet.page_setup.orientation = "landscape" if len(data[0]) > 4 else "portrait"
        sheet.page_setup.paperSize = sheet.PAPERSIZE_A4
        sheet.page_setup.fitToWidth, sheet.page_setup.fitToHeight = 1, 0
        sheet.print_area = f"B2:{get_column_letter(len(data[0]) + 1)}{sheet.max_row}"
        sheet.oddFooter.center.text = "TraceQA | Página &P de &N"
    summary = workbook["Resumen"]
    if BRAND.exists():
        logo = ExcelImage(str(BRAND))
        logo.width, logo.height = 220, 49.5
        summary.add_image(logo, "E2")
    # Formula for a useful independent reconciliation, with source references.
    summary["B23"] = "Comprobación de planificación"
    summary["C23"] = "=C9-C10-C13-'Distribución'!C10"
    summary["B24"] = "Cero indica: planificadas = finalizadas + pendientes + en ejecución."
    summary.column_dimensions["B"].width = 50
    summary.merge_cells("B24:L24")
    summary["B24"].alignment = Alignment(wrap_text=True, vertical="center")
    summary["B24"].font = Font(name="Inter", size=10, color="52647E")
    summary.row_dimensions[24].height = 32
    summary.print_area = "B2:L25"
    summary.conditional_formatting.add(
        "C7:C20", ColorScaleRule(start_type="min", start_color="EEF4FF", end_type="max", end_color="B7D1FF")
    )
    chart = BarChart()
    chart.title = "Distribución de casos"
    chart.y_axis.scaling.min = 0
    chart.add_data(
        Reference(workbook["Distribución"], min_col=3, min_row=6, max_row=12), titles_from_data=True
    )
    chart.set_categories(Reference(workbook["Distribución"], min_col=2, min_row=7, max_row=12))
    chart.width, chart.height = 15, 8
    summary.add_chart(chart, "E6")
    buffer = BytesIO()
    workbook.save(buffer)
    return buffer.getvalue()


def make_pdf(title, context, snap, tables):
    buffer = BytesIO()
    styles = getSampleStyleSheet()
    styles["Normal"].fontName = "Helvetica"
    styles["Normal"].fontSize = 9
    styles["Normal"].leading = 13
    styles["Title"].textColor = colors.HexColor("#0B1935")
    story = []
    if BRAND.exists():
        story += [Image(str(BRAND), width=8 * cm, height=1.81 * cm, kind="proportional")]
    story += [
        Paragraph(escape(title), styles["Title"]),
        Paragraph(escape(context), styles["Normal"]),
        Spacer(1, 16),
    ]
    conclusion = (
        "Cumple todos los criterios de salida."
        if snap["ready"]
        else f"Entrega bloqueada: {sum(not g['passed'] for g in snap['gates'])} criterios de salida pendientes."
    )
    story += [Paragraph(conclusion, styles["Heading2"])]
    data = [["Indicador", "Valor"], *[[LABELS[k], str(v)] for k, v in snap["metrics"].items()]]
    table = Table(data, colWidths=[12 * cm, 4 * cm], repeatRows=1)
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0B1935")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F5F7FA")]),
                ("FONTSIZE", (0, 0), (-1, -1), 9),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
            ]
        )
    )
    story += [table, Spacer(1, 16)]
    drawing = Drawing(450, 120)
    chart = VerticalBarChart()
    chart.x, chart.y, chart.width, chart.height = 40, 20, 380, 85
    values = distribution(snap)
    chart.data = [list(values.values())]
    chart.categoryAxis.categoryNames = list(values)
    chart.bars[0].fillColor = colors.HexColor("#075BE7")
    chart.valueAxis.valueMin = 0
    chart.valueAxis.valueMax = max(5, ceil(max(values.values()) / 5) * 5)
    chart.valueAxis.valueStep = chart.valueAxis.valueMax / 4
    drawing.add(chart)
    story.append(drawing)
    for name, rows in tables.items():
        story += [PageBreak(), Paragraph(name, styles["Heading1"])]
        layout = {
            "Trazabilidad": [2, 5, 1.8, 1.8, 1.2, 1.4, 1.4, 1.4],
            "Quality Gates": [3.7, 2.2, 2, 2.1, 6],
            "Defectos": [1, 5, 1.6, 1.6, 1.9, 2, 1.5, 1.4],
            "Ejecuciones": [1, 1, 5, 2, 2, 2, 3],
            "Auditoría": [1, 3.3, 1.7, 2.1, 5.4, 2.5],
        }
        widths = [value * cm for value in layout.get(name, [16 / len(rows[0])] * len(rows[0]))]
        # Paragraph wrapping handles long user strings and repeats header each page.
        cells = [
            [
                Paragraph(
                    escape(
                        value.strftime("%d/%m/%Y %H:%M")
                        if isinstance(value, datetime)
                        else str(value if value is not None else "—")
                    ),
                    styles["Normal"],
                )
                for value in row
            ]
            for row in rows
        ]
        t = Table(cells, colWidths=widths, repeatRows=1, hAlign="LEFT")
        t.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#DDE9FF")),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F5F7FA")]),
                    ("LINEBELOW", (0, 0), (-1, -1), 0.3, colors.HexColor("#D8E0EB")),
                    ("TOPPADDING", (0, 0), (-1, -1), 7),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
                ]
            )
        )
        story.append(t)

    def footer(canvas, doc):
        canvas.saveState()
        canvas.setFont("Helvetica", 8)
        canvas.drawString(
            1.7 * cm,
            1 * cm,
            "TraceQA | " + datetime.now(ZoneInfo("Europe/Madrid")).strftime("%d/%m/%Y %H:%M"),
        )
        canvas.drawRightString(19 * cm, 1 * cm, f"Página {doc.page}")
        canvas.restoreState()

    SimpleDocTemplate(
        buffer,
        pagesize=(21 * cm, 29.7 * cm),
        leftMargin=1.7 * cm,
        rightMargin=1.7 * cm,
        topMargin=1.5 * cm,
        bottomMargin=1.8 * cm,
    ).build(story, onFirstPage=footer, onLaterPages=footer)
    return buffer.getvalue()


@router.get("/{report}.{format}")
def export(
    report: str,
    format: str,
    project_id: int,
    release_id: int | None = None,
    q: str = "",
    status: str = "",
    area: str = "",
    user: m.User = Depends(current),
    db: Session = Depends(get_db),
):
    if report not in TITLES or format not in ("pdf", "xlsx"):
        raise HTTPException(404, "Informe o formato no disponible.")
    project = project_access(db, user, project_id)
    release = db.get(m.Release, release_id) if release_id else None
    if release_id and (not release or release.project_id != project_id):
        raise HTTPException(404, "Release no encontrada.")
    snap = snapshot(db, project_id, release_id)
    context = f"{project.title} | {release.version if release else 'Todas las releases'} | {'Datos de demostración' if project.demo else 'Datos del proyecto'} | {datetime.now(ZoneInfo('Europe/Madrid')).strftime('%d/%m/%Y %H:%M')}"
    if q or status or area:
        context += f" | Filtros de detalle: búsqueda={q or 'Todas'}, estado={status or 'Todos'}, área={area or 'Todas'}. Indicadores: alcance completo de proyecto y release."
    context += " | Bases: ejecución = finalizadas / planificadas; aprobación = aprobadas / (aprobadas + fallidas). La distribución usa casos planificados."
    tables = datasets(db, project_id, release_id, report, snap, q, status, area)
    content = (
        make_pdf(TITLES[report], context, snap, tables)
        if format == "pdf"
        else make_excel(TITLES[report], context, snap, tables)
    )
    record(
        db,
        user,
        project_id,
        "reports",
        release_id,
        "Exportar " + report,
        {"format": format, "q": q, "status": status, "area": area},
    )
    commit(db)
    mime = (
        "application/pdf"
        if format == "pdf"
        else "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )
    return Response(
        content,
        media_type=mime,
        headers={"Content-Disposition": f'attachment; filename="traceqa-{report}.{format}"'},
    )
