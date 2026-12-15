from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from .models import Defect, Execution, Project, Release, Requirement, RequirementTest, TestCase


def pct(n: int, d: int) -> float:
    return round(n / d * 100, 1) if d else 0.0


def percentage_meets(numerator: int, denominator: int, threshold: float) -> bool:
    return bool(denominator) and Decimal(numerator * 100) >= Decimal(str(threshold)) * denominator


def effective_limits(project_limits: dict, release_limits: dict | None = None) -> dict:
    limits = dict(project_limits)
    for key, value in (release_limits or {}).items():
        limits[key] = min(limits[key], value) if key == "critical" else max(limits[key], value)
    limits["mandatory"] = 100
    return limits


def weakens(before: dict, after: dict) -> bool:
    return any(
        after[key] > value if key == "critical" else after[key] < value for key, value in before.items()
    )


def snapshot(
    db: Session, project_id: int, release_id: int | None = None, *, limits_override: dict | None = None
) -> dict:
    requirements = list(
        db.scalars(
            select(Requirement).where(Requirement.project_id == project_id, Requirement.archived.is_(False))
        )
    )
    if release_id is not None:
        requirements = [r for r in requirements if r.release_id == release_id]
    all_tests = {
        t.id: t
        for t in db.scalars(
            select(TestCase).where(TestCase.project_id == project_id, TestCase.archived.is_(False))
        )
    }
    requirement_ids = {r.id for r in requirements}
    links = [
        link
        for link in db.scalars(select(RequirementTest))
        if link.requirement_id in requirement_ids and link.test_case_id in all_tests
    ]
    executions = list(
        db.scalars(
            select(Execution)
            .where(Execution.project_id == project_id, Execution.archived.is_(False))
            .order_by(Execution.executed_at, Execution.id)
        )
    )
    if release_id is not None:
        executions = [e for e in executions if e.release_id == release_id]
    executions = [e for e in executions if e.test_case_id in all_tests]
    test_ids = {link.test_case_id for link in links} | {e.test_case_id for e in executions}
    if release_id is None:
        test_ids = set(all_tests)
    tests = {i: all_tests[i] for i in test_ids}
    latest = {e.test_case_id: e for e in executions}
    distribution = {
        s: 0 for s in ("Pendiente", "En ejecución", "Aprobada", "Fallida", "Bloqueada", "Omitida")
    }
    for test_id in tests:
        distribution[latest[test_id].status if test_id in latest else "Pendiente"] += 1
    defects = list(
        db.scalars(select(Defect).where(Defect.project_id == project_id, Defect.archived.is_(False)))
    )
    if release_id is not None:
        defects = [d for d in defects if d.release_id == release_id]
    open_defects = [d for d in defects if d.status != "Cerrado"]
    terminal = {"Aprobada", "Fallida", "Bloqueada", "Omitida"}
    rows = []
    for req in requirements:
        ids = {link.test_case_id for link in links if link.requirement_id == req.id}
        done = [latest[i] for i in ids if i in latest and latest[i].status in terminal]
        passed = sum(e.status == "Aprobada" for e in done)
        rows.append(
            {
                "id": req.id,
                "reference": f"REQ-{req.id:03}",
                "title": req.title,
                "area": req.area,
                "status": req.status,
                "priority": req.priority,
                "covered": bool(ids),
                "test_count": len(ids),
                "execution_count": len(done),
                "passed": passed,
                "approval": pct(passed, len(done)),
                "test_ids": sorted(ids),
                "execution_ids": [e.id for e in done],
                "defect_ids": [d.id for d in defects if d.requirement_id == req.id or d.test_case_id in ids],
                "release_id": req.release_id,
            }
        )
    executed = sum(distribution[s] for s in terminal)
    # Approval is over verdicts. Skipped and blocked have no pass/fail verdict.
    verdicts = distribution["Aprobada"] + distribution["Fallida"]
    mandatory_ids = {i for i, t in tests.items() if t.mandatory}
    metrics = {
        "requirements": len(requirements),
        "covered": sum(r["covered"] for r in rows),
        "planned": len(tests),
        "executed": executed,
        "passed": distribution["Aprobada"],
        "failed": distribution["Fallida"],
        "pending": distribution["Pendiente"],
        "open_defects": len(open_defects),
        "critical": sum(d.severity == "Crítica" for d in open_defects),
        "coverage": pct(sum(r["covered"] for r in rows), len(rows)),
        "approval": pct(distribution["Aprobada"], verdicts),
        "progress": pct(executed, len(tests)),
        "traceability": pct(sum(r["covered"] and r["execution_count"] > 0 for r in rows), len(rows)),
        "mandatory": pct(
            sum(i in latest and latest[i].status == "Aprobada" for i in mandatory_ids), len(mandatory_ids)
        )
        if mandatory_ids
        else 100.0,
    }
    project = db.get(Project, project_id)
    release = db.get(Release, release_id) if release_id else None
    overrides = limits_override if limits_override is not None else (release.gates if release else {})
    # Release policy may tighten the project baseline, never silently weaken it.
    limits = effective_limits(project.gates, overrides)
    ratios = {
        "coverage": (metrics["covered"], metrics["requirements"]),
        "approval": (metrics["passed"], verdicts),
        "traceability": (sum(r["covered"] and r["execution_count"] > 0 for r in rows), len(rows)),
        "mandatory": (
            sum(i in latest and latest[i].status == "Aprobada" for i in mandatory_ids),
            len(mandatory_ids),
        )
        if mandatory_ids
        else (1, 1),
    }

    def meets(key):
        if key == "critical":
            return metrics[key] <= limits[key]
        numerator, denominator = ratios[key]
        return bool(tests and rows and denominator) and percentage_meets(numerator, denominator, limits[key])

    labels = {
        "coverage": "Cobertura de requisitos",
        "approval": "Aprobación sobre veredictos",
        "critical": "Defectos críticos abiertos",
        "traceability": "Trazabilidad completa",
        "mandatory": "Pruebas obligatorias aprobadas",
    }
    gates = [
        {
            "key": key,
            "label": label,
            "expected": limits[key],
            "actual": metrics[key]
            if key == "critical"
            else round(ratios[key][0] / ratios[key][1] * 100, 6)
            if ratios[key][1]
            else 0.0,
            "passed": meets(key),
            "operator": "≤" if key == "critical" else "≥",
            "unit": "" if key == "critical" else "%",
            "evidence": "Último resultado por caso activo. Evaluación sin redondear; aprobación sobre aprobadas + fallidas; pruebas obligatorias al 100 %.",
        }
        for key, label in labels.items()
    ]
    priority = {"Crítica": 0, "Alta": 1, "Media": 2, "Baja": 3}
    suites = []
    for suite_id in sorted({t.suite_id or 0 for t in tests.values()}):
        ids = [i for i, t in tests.items() if (t.suite_id or 0) == suite_id]
        suites.append(
            {
                "suite_id": suite_id,
                "planned": len(ids),
                "passed": sum(i in latest and latest[i].status == "Aprobada" for i in ids),
                "failed": sum(i in latest and latest[i].status == "Fallida" for i in ids),
            }
        )
    return {
        "metrics": metrics,
        "distribution": distribution,
        "matrix": rows,
        "gates": gates,
        "ready": all(g["passed"] for g in gates),
        "priorities": [
            {"id": d.id, "title": d.title, "severity": d.severity, "priority": d.priority, "status": d.status}
            for d in sorted(open_defects, key=lambda d: (priority[d.severity], d.id))
        ],
        "suites": suites,
        "trend": [
            {
                "id": e.id,
                "date": e.executed_at.isoformat(),
                "status": e.status,
                "test_case_id": e.test_case_id,
            }
            for e in executions[-60:]
        ],
        "orphan_tests": [i for i in tests if not any(link.test_case_id == i for link in links)],
    }
