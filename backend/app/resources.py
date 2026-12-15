from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import ValidationError
from sqlalchemy import delete, inspect, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from . import models as m
from . import schemas as s
from .auth import admin, current, editor, hasher, user_json
from .db import get_db
from .quality import effective_limits, snapshot, weakens

router = APIRouter(prefix="/api/v1", tags=["Proyectos y calidad"])
RESOURCES = {
    "projects": (m.Project, s.ProjectInput),
    "releases": (m.Release, s.ReleaseInput),
    "requirements": (m.Requirement, s.RequirementInput),
    "tests": (m.TestCase, s.TestInput),
    "suites": (m.Suite, s.SuiteInput),
    "cycles": (m.Cycle, s.CycleInput),
    "executions": (m.Execution, s.ExecutionInput),
    "defects": (m.Defect, s.DefectInput),
    "activities": (m.Activity, s.ActivityInput),
}
PREFIX = {
    "requirements": "REQ",
    "tests": "TC",
    "defects": "DEF",
    "executions": "EXE",
    "releases": "REL",
    "projects": "PRJ",
    "suites": "SU",
    "cycles": "CYC",
    "activities": "ACT",
}
TRANSITIONS = {
    "Abierto": {"En análisis", "En progreso"},
    "En análisis": {"En progreso", "Resuelto"},
    "En progreso": {"Resuelto", "En análisis"},
    "Resuelto": {"Cerrado", "Reabierto"},
    "Cerrado": {"Reabierto"},
    "Reabierto": {"En análisis", "En progreso"},
}


def project_access(db: Session, user: m.User, project_id: int):
    project = db.get(m.Project, project_id)
    member = db.scalar(
        select(m.Membership).where(m.Membership.project_id == project_id, m.Membership.user_id == user.id)
    )
    if not project or (user.role != "admin" and not member):
        raise HTTPException(404, "Proyecto no encontrado o sin acceso.")
    return project


def resource(kind: str):
    if kind not in RESOURCES:
        raise HTTPException(404, "Módulo no encontrado.")
    return RESOURCES[kind]


def serialize(obj, db: Session | None = None) -> dict:
    data = {col.key: getattr(obj, col.key) for col in inspect(obj).mapper.column_attrs}
    if isinstance(obj, m.TestCase) and db:
        data["requirement_ids"] = list(
            db.scalars(
                select(m.RequirementTest.requirement_id).where(m.RequirementTest.test_case_id == obj.id)
            )
        )
    return data


def record(db, user, project_id, entity, entity_id, action, changes=None, result="Correcto"):
    entry = m.Audit(
        project_id=project_id,
        user_id=user.id,
        entity=entity,
        entity_id=entity_id,
        action=action,
        changes=changes or {},
        result=result,
    )
    db.add(entry)
    db.flush()
    if project_id:
        member_ids = set(
            db.scalars(select(m.Membership.user_id).where(m.Membership.project_id == project_id))
        )
        member_ids.update(db.scalars(select(m.User.id).where(m.User.role == "admin")))
        for uid in member_ids:
            person = db.get(m.User, uid)
            if person.preferences.get("notifications", True):
                db.add(m.Notification(user_id=uid, audit_id=entry.id))


def commit(db):
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "El registro entra en conflicto con datos existentes.") from None


def review_approvals(db: Session, user: m.User, project_id: int) -> None:
    """An approval is current only while its quality evidence still satisfies the gates."""
    db.flush()
    releases = list(
        db.scalars(
            select(m.Release).where(
                m.Release.project_id == project_id,
                m.Release.status == "Aprobada",
                m.Release.archived.is_(False),
            )
        )
    )
    for release in releases:
        result = snapshot(db, project_id, release.id)
        if not result["ready"]:
            release.status = "En calidad"
            record(
                db,
                user,
                project_id,
                "releases",
                release.id,
                "Revocar aprobación por cambio de calidad",
                {"gates": result["gates"]},
            )


def check_relations(db, kind, data, project_id, obj=None):
    for field, cls in [
        ("release_id", m.Release),
        ("suite_id", m.Suite),
        ("test_case_id", m.TestCase),
        ("cycle_id", m.Cycle),
        ("requirement_id", m.Requirement),
        ("dependency_id", m.Activity),
    ]:
        value = data.get(field)
        if value is not None:
            linked = db.get(cls, value)
            if not linked or linked.project_id != project_id or linked.archived:
                raise HTTPException(422, f"Relación no válida: {field}.")
            if (
                field in ("cycle_id", "requirement_id", "dependency_id")
                and data.get("release_id")
                and getattr(linked, "release_id", None) != data["release_id"]
            ):
                raise HTTPException(422, "Las relaciones deben pertenecer a la misma release.")
    if kind == "defects" and data.get("test_case_id") and data.get("requirement_id"):
        if not db.get(m.RequirementTest, (data["requirement_id"], data["test_case_id"])):
            raise HTTPException(422, "El caso debe estar vinculado al requisito indicado.")
    if kind == "activities":
        if data["target_date"] and str(data["start_date"]) > data["target_date"]:
            raise HTTPException(422, "La fecha final debe ser posterior al inicio.")
        seen = {obj.id} if obj else set()
        dep = data.get("dependency_id")
        while dep:
            if dep in seen:
                raise HTTPException(422, "La dependencia crea un ciclo.")
            seen.add(dep)
            dep = db.get(m.Activity, dep).dependency_id
    for rid in data.get("requirement_ids", []):
        requirement = db.get(m.Requirement, rid)
        if not requirement or requirement.project_id != project_id or requirement.archived:
            raise HTTPException(422, "Requisito vinculado no válido.")
    if kind == "defects":
        if obj and obj.status != data["status"] and data["status"] not in TRANSITIONS[obj.status]:
            raise HTTPException(409, f"Transición no permitida: {obj.status} → {data['status']}.")
        if not obj and data["status"] != "Abierto":
            raise HTTPException(422, "Los defectos nuevos deben comenzar en Abierto.")
    if kind == "releases" and "gates" in data:
        baseline = db.get(m.Project, project_id).gates
        if any(
            value > baseline[key] if key == "critical" else value < baseline[key]
            for key, value in data["gates"].items()
        ):
            raise HTTPException(
                409,
                "Los criterios de release no pueden rebajar los del proyecto. No hay un procedimiento de excepción habilitado.",
            )
        if obj and weakens(effective_limits(baseline, obj.gates), effective_limits(baseline, data["gates"])):
            raise HTTPException(
                409,
                "No se pueden rebajar criterios vigentes de la release sin un procedimiento de excepción autorizado; no hay excepciones habilitadas.",
            )
        if data["status"] in ("Aprobada", "Entregada") and (
            not obj or effective_limits(baseline, data["gates"]) != effective_limits(baseline, obj.gates)
        ):
            raise HTTPException(
                409, "Configura y audita los criterios antes de solicitar la aprobación de la entrega."
            )
    if kind == "releases" and data["status"] in ("Aprobada", "Entregada"):
        if not obj:
            raise HTTPException(409, "Primero crea la release y registra sus evidencias.")
        result = snapshot(db, project_id, obj.id, limits_override=data.get("gates", obj.gates))
        if (
            not result["ready"]
            or not result["metrics"]["planned"]
            or not result["metrics"]["requirements"]
            or not data["evidence"].strip()
        ):
            raise HTTPException(
                409, "La entrega requiere cumplir todos los criterios y aportar evidencia de validación."
            )


@router.get("/projects")
def projects(user: m.User = Depends(current), db: Session = Depends(get_db)):
    stmt = select(m.Project).where(m.Project.archived.is_(False))
    if user.role != "admin":
        stmt = stmt.where(
            m.Project.id.in_(select(m.Membership.project_id).where(m.Membership.user_id == user.id))
        )
    return [serialize(p) for p in db.scalars(stmt.order_by(m.Project.id))]


@router.get("/dashboard")
def dashboard(
    project_id: int,
    release_id: int | None = None,
    user: m.User = Depends(current),
    db: Session = Depends(get_db),
):
    project_access(db, user, project_id)
    if release_id:
        release = db.get(m.Release, release_id)
        if not release or release.project_id != project_id or release.archived:
            raise HTTPException(404, "Release no encontrada.")
    return snapshot(db, project_id, release_id)


@router.get("/audit")
def audit(
    project_id: int,
    entity: str = "",
    entity_id: int | None = None,
    page: int = 1,
    user: m.User = Depends(current),
    db: Session = Depends(get_db),
):
    project_access(db, user, project_id)
    stmt = select(m.Audit).where(m.Audit.project_id == project_id)
    if entity:
        stmt = stmt.where(m.Audit.entity == entity)
    if entity_id:
        stmt = stmt.where(m.Audit.entity_id == entity_id)
    rows = list(db.scalars(stmt.order_by(m.Audit.id.desc())))
    start = max(page - 1, 0) * 50
    return {
        "items": [
            serialize(row) | {"user": db.get(m.User, row.user_id).name if row.user_id else "Sistema"}
            for row in rows[start : start + 50]
        ],
        "total": len(rows),
    }


@router.get("/notifications")
def notifications(user: m.User = Depends(current), db: Session = Depends(get_db)):
    rows = db.scalars(
        select(m.Notification)
        .where(m.Notification.user_id == user.id)
        .order_by(m.Notification.id.desc())
        .limit(50)
    )
    return [serialize(row) | {"activity": serialize(db.get(m.Audit, row.audit_id))} for row in rows]


@router.post("/notifications/{notification_id}/read")
def read_notification(notification_id: int, user: m.User = Depends(current), db: Session = Depends(get_db)):
    row = db.get(m.Notification, notification_id)
    if not row or row.user_id != user.id:
        raise HTTPException(404, "Aviso no encontrado.")
    row.read = True
    commit(db)
    return {"ok": True}


@router.get("/users")
def users(user: m.User = Depends(admin), db: Session = Depends(get_db)):
    return [user_json(u) for u in db.scalars(select(m.User))]


@router.post("/users", status_code=201)
def create_user(body: s.UserCreate, user: m.User = Depends(admin), db: Session = Depends(get_db)):
    for pid in body.project_ids:
        project_access(db, user, pid)
    obj = m.User(
        email=str(body.email).lower(),
        name=body.name,
        password_hash=hasher.hash(body.password),
        role=body.role,
    )
    db.add(obj)
    try:
        db.flush()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "El correo ya está registrado.") from None
    for pid in set(body.project_ids):
        db.add(m.Membership(project_id=pid, user_id=obj.id))
    record(db, user, None, "users", obj.id, "Crear usuario")
    commit(db)
    return user_json(obj)


@router.post("/releases/{release_id}/evaluate")
def evaluate(release_id: int, user: m.User = Depends(editor), db: Session = Depends(get_db)):
    obj = db.get(m.Release, release_id)
    if not obj:
        raise HTTPException(404, "Release no encontrada.")
    project_access(db, user, obj.project_id)
    result = snapshot(db, obj.project_id, obj.id)
    record(
        db,
        user,
        obj.project_id,
        "releases",
        obj.id,
        "Evaluar Quality Gates",
        {"gates": result["gates"], "ready": result["ready"]},
    )
    commit(db)
    return result


@router.post("/requirements/{requirement_id}/links")
def link(
    requirement_id: int, body: s.LinkInput, user: m.User = Depends(editor), db: Session = Depends(get_db)
):
    req = db.get(m.Requirement, requirement_id)
    if not req:
        raise HTTPException(404, "Requisito no encontrado.")
    project_access(db, user, req.project_id)
    check_relations(
        db, "tests", {"requirement_ids": [req.id], "test_case_id": body.test_case_id}, req.project_id
    )
    if not db.get(m.RequirementTest, (req.id, body.test_case_id)):
        db.add(m.RequirementTest(requirement_id=req.id, test_case_id=body.test_case_id))
        record(
            db,
            user,
            req.project_id,
            "requirements",
            req.id,
            "Vincular caso",
            {"test_case_id": body.test_case_id},
        )
        review_approvals(db, user, req.project_id)
        commit(db)
    return {"ok": True}


@router.get("/{kind}")
def listing(
    kind: str,
    project_id: int,
    release_id: int | None = None,
    q: str = "",
    status: str = "",
    area: str = "",
    page: int = 1,
    size: int = 25,
    sort: str = "id",
    direction: str = "asc",
    archived: bool = False,
    user: m.User = Depends(current),
    db: Session = Depends(get_db),
):
    cls, _ = resource(kind)
    project_access(db, user, project_id)
    stmt = select(cls).where(
        (cls.id if kind == "projects" else cls.project_id) == project_id, cls.archived == archived
    )
    if release_id and hasattr(cls, "release_id"):
        stmt = stmt.where(cls.release_id == release_id)
    rows = list(db.scalars(stmt))
    if q:
        rows = [
            r
            for r in rows
            if q.casefold() in f"{PREFIX[kind]}-{r.id:03} {r.title} {r.description}".casefold()
        ]
    if status:
        rows = [r for r in rows if getattr(r, "status", "") == status]
    if area:
        rows = [r for r in rows if getattr(r, "area", "") == area]
    if sort not in inspect(cls).columns:
        raise HTTPException(422, "Ordenación no válida.")
    rows.sort(key=lambda r: getattr(r, sort) or "", reverse=direction == "desc")
    size = min(max(size, 1), 200)
    start = max(page - 1, 0) * size
    return {
        "items": [
            serialize(r, db) | {"reference": f"{PREFIX[kind]}-{r.id:03}"} for r in rows[start : start + size]
        ],
        "total": len(rows),
        "page": page,
        "size": size,
    }


@router.get("/{kind}/{item_id}")
def detail(kind: str, item_id: int, user: m.User = Depends(current), db: Session = Depends(get_db)):
    cls, _ = resource(kind)
    obj = db.get(cls, item_id)
    if not obj:
        raise HTTPException(404, "Registro no encontrado.")
    project_access(db, user, obj.id if kind == "projects" else obj.project_id)
    return serialize(obj, db) | {"reference": f"{PREFIX[kind]}-{obj.id:03}"}


async def parse_body(request: Request, schema):
    try:
        model = schema.model_validate(await request.json())
        data = model.model_dump(mode="json", exclude_none=True)
        if schema is s.ReleaseInput and model.gates is not None:
            data["gates"] = model.gates.model_dump(exclude_unset=True)
        return data
    except (ValidationError, ValueError):
        raise HTTPException(
            422, "Revisa los campos obligatorios, valores y formatos del formulario."
        ) from None


async def write(kind, request, project_id, user, db, obj=None):
    cls, schema = resource(kind)
    data = await parse_body(request, schema)
    if kind == "projects":
        if user.role != "admin":
            raise HTTPException(403, "Solo administración puede gestionar proyectos.")
        if obj and weakens(effective_limits(obj.gates), effective_limits(data["gates"])):
            raise HTTPException(
                409,
                "No se pueden rebajar criterios vigentes del proyecto sin un procedimiento de excepción autorizado; no hay excepciones habilitadas.",
            )
    else:
        project = project_access(db, user, project_id)
        if project.archived:
            raise HTTPException(409, "El proyecto está archivado.")
        check_relations(db, kind, data, project_id, obj)
    links = data.pop("requirement_ids", None)
    before = serialize(obj, db) if obj else {}
    if obj:
        for key, value in data.items():
            setattr(obj, key, value)
    else:
        obj = cls(**data, **({"project_id": project_id} if kind != "projects" else {}))
        db.add(obj)
    try:
        db.flush()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "El identificador ya existe en este proyecto.") from None
    if kind == "projects":
        project_id = obj.id
        if not db.scalar(
            select(m.Membership).where(m.Membership.project_id == obj.id, m.Membership.user_id == user.id)
        ):
            db.add(m.Membership(project_id=obj.id, user_id=user.id))
    if links is not None:
        db.execute(delete(m.RequirementTest).where(m.RequirementTest.test_case_id == obj.id))
        for rid in set(links):
            db.add(m.RequirementTest(requirement_id=rid, test_case_id=obj.id))
    after = serialize(obj, db)
    changes = {
        key: {"before": str(before.get(key, "")), "after": str(value)}
        for key, value in after.items()
        if str(before.get(key, "")) != str(value)
    }
    record(db, user, project_id, kind, obj.id, "Modificar" if before else "Crear", changes)
    review_approvals(db, user, project_id)
    commit(db)
    return after


@router.post("/{kind}", status_code=201)
async def create(
    kind: str,
    request: Request,
    project_id: int = 0,
    user: m.User = Depends(editor),
    db: Session = Depends(get_db),
):
    return await write(kind, request, project_id, user, db)


@router.put("/{kind}/{item_id}")
async def update(
    kind: str, item_id: int, request: Request, user: m.User = Depends(editor), db: Session = Depends(get_db)
):
    cls, _ = resource(kind)
    obj = db.get(cls, item_id)
    if not obj:
        raise HTTPException(404, "Registro no encontrado.")
    pid = obj.id if kind == "projects" else obj.project_id
    project_access(db, user, pid)
    return await write(kind, request, pid, user, db, obj)


@router.post("/{kind}/{item_id}/archive")
def archive(kind: str, item_id: int, user: m.User = Depends(editor), db: Session = Depends(get_db)):
    cls, _ = resource(kind)
    obj = db.get(cls, item_id)
    if not obj:
        raise HTTPException(404, "Registro no encontrado.")
    pid = obj.id if kind == "projects" else obj.project_id
    project_access(db, user, pid)
    if kind == "projects" and user.role != "admin":
        raise HTTPException(403, "Se requiere administración.")
    obj.archived = True
    record(db, user, pid, kind, item_id, "Archivar")
    review_approvals(db, user, pid)
    commit(db)
    return {"ok": True}
