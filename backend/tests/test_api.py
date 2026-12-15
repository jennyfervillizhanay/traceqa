from datetime import datetime, timedelta, timezone
from io import BytesIO

import pytest
from fastapi.testclient import TestClient
from openpyxl import load_workbook
from pypdf import PdfReader
from sqlalchemy import func, select

from app import models as m
from app.auth import digest
from app.main import app
from app.quality import pct, snapshot
from app.reports import safe
from app.resources import TRANSITIONS


def params(c):
    return {"project_id": c["projects"][0].id, "release_id": c["releases"][0].id}


def test_authentication_required(context):
    client = TestClient(app)
    assert client.get("/api/v1/projects").status_code == 401


def test_login_logout(context):
    client = TestClient(app)
    response = client.post(
        "/api/v1/auth/login", json={"email": "admin@example.com", "password": context["password"]}
    )
    assert response.status_code == 200
    assert (
        "HttpOnly" in response.headers["set-cookie"] and "SameSite=strict" in response.headers["set-cookie"]
    )
    client.headers["X-CSRF-Token"] = response.json()["csrf"]
    assert client.get("/api/v1/auth/me").status_code == 200
    assert client.post("/api/v1/auth/logout").status_code == 200
    assert client.get("/api/v1/auth/me").status_code == 401


def test_csrf_rejected(context):
    client = context["client"]()
    client.headers["X-CSRF-Token"] = "incorrect"
    assert client.post("/api/v1/requirements", params=params(context), json={}).status_code == 403


def test_bad_origin_rejected(context):
    client = context["client"]()
    assert client.post("/api/v1/auth/logout", headers={"Origin": "https://other.invalid"}).status_code == 403


def test_expired_session(context):
    client = context["client"]()
    token = client.cookies.get("traceqa_session")
    context["db"].get(m.LoginSession, digest(token)).expires_at = datetime.now(timezone.utc) - timedelta(
        seconds=1
    )
    context["db"].commit()
    assert client.get("/api/v1/auth/me").status_code == 401


def test_login_limit(context):
    client = TestClient(app)
    for _ in range(10):
        assert (
            client.post(
                "/api/v1/auth/login", json={"email": "admin@example.com", "password": "wrong"}
            ).status_code
            == 401
        )
    assert (
        client.post(
            "/api/v1/auth/login", json={"email": "admin@example.com", "password": "wrong"}
        ).status_code
        == 429
    )


@pytest.mark.parametrize(
    "resource",
    ["requirements", "tests", "defects", "releases", "executions", "suites", "cycles", "activities"],
)
def test_viewer_cannot_write(context, resource):
    assert (
        context["client"]("viewer").post("/api/v1/" + resource, params=params(context), json={}).status_code
        == 403
    )


def test_project_isolation(context):
    client = context["client"]("outsider")
    assert client.get("/api/v1/projects").json() == []
    assert client.get("/api/v1/dashboard", params=params(context)).status_code == 404
    req = context["requirements"][0]
    assert client.get(f"/api/v1/requirements/{req.id}").status_code == 404


def test_requirement_crud_audit(context):
    client = context["client"]()
    body = {
        "title": "Nuevo requisito",
        "release_id": context["releases"][0].id,
        "acceptance": "Debe validarse",
        "area": "Servicios",
    }
    response = client.post("/api/v1/requirements", params=params(context), json=body)
    assert response.status_code == 201, response.text
    rid = response.json()["id"]
    body["title"] = "Requisito actualizado"
    assert client.put(f"/api/v1/requirements/{rid}", json=body).status_code == 200
    listing = client.get(
        "/api/v1/requirements", params={**params(context), "q": "actualizado", "sort": "title"}
    ).json()
    assert listing["total"] == 1
    audit = client.get(
        "/api/v1/audit", params={**params(context), "entity": "requirements", "entity_id": rid}
    ).json()
    assert len(audit["items"]) == 2
    assert client.post(f"/api/v1/requirements/{rid}/archive").status_code == 200
    assert (
        client.get("/api/v1/requirements", params={**params(context), "q": "actualizado"}).json()["total"]
        == 0
    )


def test_cross_project_relation(context):
    response = context["client"]().post(
        "/api/v1/requirements",
        params=params(context),
        json={"title": "Ajeno", "release_id": context["releases"][1].id},
    )
    assert response.status_code == 422


def test_case_links_and_metrics(context):
    client = context["client"]()
    body = {
        "title": "Caso vinculado",
        "requirement_ids": [r.id for r in context["requirements"]],
        "mandatory": True,
    }
    response = client.post("/api/v1/tests", params=params(context), json=body)
    assert response.status_code == 201
    assert len(response.json()["requirement_ids"]) == 2
    metrics = client.get("/api/v1/dashboard", params=params(context)).json()["metrics"]
    assert metrics["planned"] == 3 and metrics["pending"] == 1


def test_metric_denominators(context):
    result = snapshot(context["db"], context["projects"][0].id, context["releases"][0].id)
    metrics = result["metrics"]
    assert metrics["requirements"] == metrics["covered"] == metrics["planned"] == metrics["executed"] == 2
    assert metrics["approval"] == 50 and metrics["coverage"] == 100
    assert metrics["critical"] == 1 and not result["ready"]
    assert metrics["mandatory"] == 100
    assert sum(result["distribution"].values()) == metrics["planned"]
    assert pct(0, 0) == 0


def test_latest_result_only(context):
    db = context["db"]
    db.add(
        m.Execution(
            project_id=context["projects"][0].id,
            release_id=context["releases"][0].id,
            test_case_id=context["tests"][1].id,
            title="Nueva ejecución",
            status="Aprobada",
        )
    )
    db.commit()
    result = snapshot(db, context["projects"][0].id, context["releases"][0].id)
    assert result["metrics"]["approval"] == 100 and result["metrics"]["executed"] == 2


def test_release_blocked(context):
    release = context["releases"][0]
    response = context["client"]().put(
        f"/api/v1/releases/{release.id}",
        json={
            "title": release.title,
            "version": release.version,
            "status": "Aprobada",
            "evidence": "Revisión realizada",
        },
    )
    assert response.status_code == 409


def test_release_can_be_approved(context):
    db = context["db"]
    context["defect"].status = "Cerrado"
    failed = db.scalar(select(m.Execution).where(m.Execution.test_case_id == context["tests"][1].id))
    failed.status = "Aprobada"
    db.commit()
    release = context["releases"][0]
    response = context["client"]().put(
        f"/api/v1/releases/{release.id}",
        json={
            "title": release.title,
            "version": release.version,
            "status": "Aprobada",
            "evidence": "Revisión realizada",
        },
    )
    assert response.status_code == 200, response.text


def test_evaluation_audited(context):
    response = context["client"]().post(f"/api/v1/releases/{context['releases'][0].id}/evaluate")
    assert response.status_code == 200
    assert (
        context["db"].scalar(
            select(func.count()).select_from(m.Audit).where(m.Audit.action == "Evaluar Quality Gates")
        )
        == 1
    )


@pytest.mark.parametrize("status,expected", [("Cerrado", 409), ("En análisis", 200), ("Resuelto", 409)])
def test_defect_transitions(context, status, expected):
    defect = context["defect"]
    body = {"title": defect.title, "release_id": defect.release_id, "status": status}
    assert context["client"]().put(f"/api/v1/defects/{defect.id}", json=body).status_code == expected


def test_transition_rules_cover_all_states():
    assert set(TRANSITIONS) == {"Abierto", "En análisis", "En progreso", "Resuelto", "Cerrado", "Reabierto"}


def test_import_json_atomic(context):
    client = context["client"]()
    count = context["db"].scalar(select(func.count()).select_from(m.Execution))
    body = {
        "release_id": context["releases"][0].id,
        "results": [
            {"test_case_id": context["tests"][0].id, "status": "Aprobada"},
            {"test_case_id": 999999, "status": "Aprobada"},
        ],
    }
    assert (
        client.post(
            "/api/v1/imports/results", params={"release_id": body["release_id"]}, json=body
        ).status_code
        == 422
    )
    assert context["db"].scalar(select(func.count()).select_from(m.Execution)) == count
    body["results"].pop()
    assert (
        client.post("/api/v1/imports/results", params={"release_id": body["release_id"]}, json=body).json()[
            "imported"
        ]
        == 1
    )


def test_junit_failure_and_xxe(context):
    client = context["client"]()
    url = f"/api/v1/imports/results?release_id={context['releases'][0].id}"
    body = f'<testsuite><testcase name="TC-{context["tests"][0].id}" time="1.2"><failure message="fallo"/></testcase></testsuite>'
    assert client.post(url, content=body, headers={"Content-Type": "application/xml"}).status_code == 200
    assert (
        snapshot(context["db"], context["projects"][0].id, context["releases"][0].id)["metrics"]["failed"]
        == 2
    )
    xxe = '<!DOCTYPE foo [<!ENTITY xxe SYSTEM "file:///etc/passwd">]><testsuite><testcase name="TC-1">&xxe;</testcase></testsuite>'
    assert client.post(url, content=xxe, headers={"Content-Type": "application/xml"}).status_code == 422


def test_oversized_import(context):
    response = context["client"]().post(
        f"/api/v1/imports/results?release_id={context['releases'][0].id}",
        content=b"x" * 2_000_001,
        headers={"Content-Type": "application/xml"},
    )
    assert response.status_code == 413, response.text


@pytest.mark.parametrize(
    "report", ["executive", "coverage", "execution", "defects", "traceability", "gates", "readiness", "audit"]
)
def test_reports(context, report):
    client = context["client"]()
    pdf = client.get(f"/api/v1/reports/{report}.pdf", params=params(context))
    assert pdf.status_code == 200, pdf.text[:100] if pdf.status_code != 200 else ""
    reader = PdfReader(BytesIO(pdf.content))
    assert len(reader.pages) >= 1 and "TraceQA" in reader.pages[0].extract_text()
    assert len(reader.pages[0].images) >= 1
    excel = client.get(f"/api/v1/reports/{report}.xlsx", params=params(context))
    assert excel.status_code == 200
    workbook = load_workbook(BytesIO(excel.content))
    assert workbook["Resumen"]["C9"].value == 2
    assert workbook["Resumen"].freeze_panes == "C7"
    assert workbook["Resumen"]["C23"].value.startswith("=")


@pytest.mark.parametrize("value", ['=HYPERLINK("bad")', "+cmd", "-cmd", "@SUM(A1)", "  =1+1", "\t=1"])
def test_formula_injection(value):
    assert safe(value).startswith("'")


def test_profile_preferences(context):
    client = context["client"]()
    profile = {
        "name": "Ana",
        "surname": "Pérez",
        "email": "ana@example.com",
        "preferences": {
            "theme": "dark",
            "timezone": "UTC",
            "date_format": "YYYY-MM-DD",
            "notifications": False,
        },
    }
    assert client.put("/api/v1/auth/profile", json=profile).status_code == 200
    user = client.get("/api/v1/auth/me").json()["user"]
    assert user["preferences"]["theme"] == "dark" and user["name"] == "Ana"
    assert "password_hash" not in user


def test_change_password_revokes_other_sessions(context):
    first, second = context["client"](), context["client"]()
    response = first.post(
        "/api/v1/auth/password",
        json={"current_password": context["password"], "password": context["password"] + "-changed"},
    )
    assert response.status_code == 200
    assert first.get("/api/v1/auth/me").status_code == 200
    assert second.get("/api/v1/auth/me").status_code == 401


def test_user_creation_admin_only(context):
    body = {
        "email": "new@example.com",
        "name": "Nuevo usuario",
        "password": context["password"],
        "role": "viewer",
        "project_ids": [context["projects"][0].id],
    }
    assert context["client"]("analyst").post("/api/v1/users", json=body).status_code == 403
    response = context["client"]().post("/api/v1/users", json=body)
    assert response.status_code == 201 and response.json()["role"] == "viewer"


def test_audit_cannot_be_modified(context):
    client = context["client"]()
    assert client.put("/api/v1/audit/1", json={"action": "overwrite"}).status_code == 404


def test_schema_rejects_unknown_fields(context):
    response = context["client"]().post(
        "/api/v1/requirements",
        params=params(context),
        json={"title": "No válido", "release_id": context["releases"][0].id, "owner_id": 123},
    )
    assert response.status_code == 422


def test_filters_and_pagination(context):
    client = context["client"]()
    response = client.get(
        "/api/v1/requirements", params={**params(context), "size": 1, "page": 2, "area": "Cuentas"}
    )
    assert response.json()["total"] == 2 and len(response.json()["items"]) == 1
    assert (
        client.get("/api/v1/requirements", params={**params(context), "sort": "password_hash"}).status_code
        == 422
    )


def test_security_headers(context):
    response = context["client"]().get("/api/v1/projects")
    assert response.headers["x-content-type-options"] == "nosniff"
    assert response.headers["x-frame-options"] == "DENY"
    assert response.headers["cache-control"] == "no-store"


def test_empty_release_not_ready(context):
    result = snapshot(context["db"], context["projects"][1].id, context["releases"][1].id)
    assert not result["ready"] and result["metrics"]["planned"] == 0


def test_approval_is_revoked_when_results_change(context):
    db = context["db"]
    context["defect"].status = "Cerrado"
    failed = db.scalar(select(m.Execution).where(m.Execution.test_case_id == context["tests"][1].id))
    failed.status = "Aprobada"
    release = context["releases"][0]
    release.status = "Aprobada"
    db.commit()
    client = context["client"]()
    response = client.post(
        "/api/v1/executions",
        params=params(context),
        json={
            "title": "Regresión detectada",
            "release_id": release.id,
            "test_case_id": context["tests"][1].id,
            "status": "Fallida",
        },
    )
    assert response.status_code == 201
    assert db.get(m.Release, release.id).status == "En calidad"
    assert (
        db.scalar(
            select(func.count())
            .select_from(m.Audit)
            .where(m.Audit.action == "Revocar aprobación por cambio de calidad")
        )
        == 1
    )


def test_api_docs_are_local_with_nonce(context):
    response = context["client"]().get("/api/docs")
    assert response.status_code == 200 and "/api/docs-assets/swagger-ui-bundle.js" in response.text
    assert "nonce=" in response.text and "'nonce-" in response.headers["content-security-policy"]
    assert context["client"]().get("/api/docs-assets/swagger-ui.css").status_code == 200


def test_session_expiry_metadata_and_no_cache(context):
    cli = context["client"]()
    response = cli.get("/api/v1/auth/me")
    assert response.status_code == 200
    assert response.headers["cache-control"] == "no-store"
    from datetime import datetime

    assert datetime.fromisoformat(response.json()["expires_at"]).tzinfo is not None
    response = cli.post(
        "/api/v1/auth/login", json={"email": "admin@example.com", "password": context["password"]}
    )
    assert response.status_code == 200
    assert datetime.fromisoformat(response.json()["expires_at"]).tzinfo is not None


@pytest.mark.parametrize(
    "numerator,denominator,threshold,expected",
    [(1999, 2000, 100, False), (1899, 2000, 95, False), (1900, 2000, 95, True), (0, 0, 0, False)],
)
def test_gate_comparison_does_not_round(numerator, denominator, threshold, expected):
    from app.quality import percentage_meets

    assert percentage_meets(numerator, denominator, threshold) is expected


def test_cannot_weaken_release_policy_or_mandatory_cases(context):
    client = context["client"]()
    release = context["releases"][0]
    body = {"title": release.title, "version": release.version, "gates": {"coverage": 0}}
    assert client.put(f"/api/v1/releases/{release.id}", json=body).status_code == 409
    body["gates"] = {"mandatory": 0}
    assert client.put(f"/api/v1/releases/{release.id}", json=body).status_code == 422
    project = context["projects"][0]
    project.gates = {**project.gates, "mandatory": 0}
    context["db"].commit()
    context["tests"][0].mandatory = True
    execution = context["db"].scalar(
        select(m.Execution).where(m.Execution.test_case_id == context["tests"][0].id)
    )
    execution.status = "Bloqueada"
    context["db"].commit()
    result = snapshot(context["db"], project.id, release.id)
    gate = next(g for g in result["gates"] if g["key"] == "mandatory")
    assert gate["expected"] == 100 and not gate["passed"] and not result["ready"]


def test_demo_criteria_enrichment_preserves_results_and_user_edits(context):
    from app.demo_requirements import LEGACY, enrich

    db = context["db"]
    row = context["requirements"][0]
    row.title = "Cuentas: validación del flujo 006"
    row.acceptance = LEGACY
    untouched = context["requirements"][1]
    untouched.title = "Gestión de perfil del cliente"
    untouched.acceptance = "Criterios personalizados por el equipo"
    db.commit()
    before = [(e.id, e.status, e.executed_at) for e in db.scalars(select(m.Execution))]
    assert enrich(db, context["users"][0]) == [row.id]
    db.commit()
    assert enrich(db, context["users"][0]) == []
    assert "sesión caducada" in row.acceptance
    assert untouched.acceptance == "Criterios personalizados por el equipo"
    assert [(e.id, e.status, e.executed_at) for e in db.scalars(select(m.Execution))] == before


def test_unchanged_empty_release_gates_do_not_become_a_policy_change(context):
    db = context["db"]
    context["defect"].status = "Cerrado"
    failed = db.scalar(select(m.Execution).where(m.Execution.test_case_id == context["tests"][1].id))
    failed.status = "Aprobada"
    db.commit()
    release = context["releases"][0]
    response = context["client"]().put(
        f"/api/v1/releases/{release.id}",
        json={
            "title": release.title,
            "version": release.version,
            "gates": {},
            "status": "Aprobada",
            "evidence": "Revisión registrada de los resultados persistidos",
        },
    )
    assert response.status_code == 200 and response.json()["gates"] == {}
    normalized = {
        "title": release.title,
        "version": release.version,
        "gates": context["projects"][0].gates,
        "status": "Aprobada",
        "evidence": "Revisión registrada de los resultados persistidos",
    }
    assert context["client"]().put(f"/api/v1/releases/{release.id}", json=normalized).status_code == 200


def test_existing_project_and_release_limits_cannot_be_waived(context):
    client = context["client"]()
    project = context["projects"][0]
    assert (
        client.put(
            f"/api/v1/projects/{project.id}", json={"title": project.title, "gates": {"coverage": 80}}
        ).status_code
        == 409
    )
    release = context["releases"][0]
    url = f"/api/v1/releases/{release.id}"
    body = {"title": release.title, "version": release.version, "gates": {"coverage": 95}}
    assert client.put(url, json=body).status_code == 200
    body["gates"] = {}
    assert client.put(url, json=body).status_code == 409
    assert context["db"].get(m.Release, release.id).gates["coverage"] == 95
