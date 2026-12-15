"""Idempotent local synthetic dataset. Never modifies existing projects."""

import os
from datetime import datetime, timedelta, timezone

from sqlalchemy import select

from . import models as m
from .auth import hasher
from .db import SessionLocal
from .demo_requirements import acceptance


def seed():
    with SessionLocal() as db:
        if db.scalar(select(m.User.id).limit(1)):
            print("Datos existentes conservados. No se repite la carga.")
            return
        password = os.environ.get("TRACEQA_ADMIN_PASSWORD", "")
        if len(password) < 16:
            raise RuntimeError(
                "Define TRACEQA_ADMIN_PASSWORD con al menos 16 caracteres antes de inicializar."
            )
        user = m.User(
            email="admin@example.com",
            name="Equipo",
            surname="QA",
            password_hash=hasher.hash(password),
            role="admin",
            preferences={
                "theme": "system",
                "language": "es-ES",
                "timezone": "Europe/Madrid",
                "date_format": "DD/MM/YYYY",
                "notifications": True,
            },
        )
        db.add(user)
        db.flush()
        for pnum, title in enumerate(["Portal de Clientes", "Aplicación de Operaciones"]):
            project = m.Project(
                title=title,
                description="Proyecto ficticio para demostrar la trazabilidad y el control de calidad.",
                owner="Laura Martín",
                demo=True,
                target_date="2026-12-24",
            )
            db.add(project)
            db.flush()
            db.add(m.Membership(project_id=project.id, user_id=user.id))
            release = m.Release(
                project_id=project.id,
                title="Release " + ("2.4.0" if pnum == 0 else "1.0.0"),
                version="2.4.0" if pnum == 0 else "1.0.0",
                owner="Laura Martín",
                target_date="2026-12-24",
                description="Acceso, catálogo, solicitudes y notificaciones del portal.",
                status="En calidad",
            )
            db.add(release)
            db.flush()
            suites = [
                m.Suite(project_id=project.id, title=s, description="Suite de demostración")
                for s in ("Regresión funcional", "Integración API", "Accesibilidad", "Seguridad")
            ]
            db.add_all(suites)
            db.flush()
            cycle = m.Cycle(
                project_id=project.id,
                release_id=release.id,
                title="Ciclo de validación",
                environment="QA local",
                status="En ejecución",
            )
            db.add(cycle)
            db.flush()
            titles = [
                "Registro de nuevos clientes",
                "Inicio de sesión y recuperación",
                "Gestión de perfil del cliente",
                "Consulta de productos y servicios",
                "Solicitud y seguimiento de servicios",
            ]
            reqs = []
            total_req = 120 if pnum == 0 else 12
            covered = 108 if pnum == 0 else 10
            for i in range(total_req):
                area = (
                    ["Cuentas", "Cuentas", "Cuentas", "Catálogo", "Servicios"][i]
                    if i < 5
                    else ["Cuentas", "Catálogo", "Servicios", "Notificaciones"][i % 4]
                )
                req = m.Requirement(
                    project_id=project.id,
                    release_id=release.id,
                    title=titles[i] if i < 5 else f"{area}: validación del flujo {i + 1:03}",
                    description="Permitir al cliente solicitar un servicio, consultar el estado de la solicitud y recibir actualizaciones en el portal."
                    if i == 4
                    else f"Validar el comportamiento del flujo {i + 1} según los criterios definidos.",
                    acceptance=acceptance(
                        titles[i] if i < 5 else f"{area}: validación del flujo {i + 1:03}", area
                    ),
                    area=area,
                    priority="Alta" if i < 5 else "Media",
                    status="Aprobado",
                    owner="Marta López",
                )
                db.add(req)
                reqs.append(req)
            db.flush()
            tests = []
            num_tests = 240 if pnum == 0 else 24
            allocation = [0] * 6 + [1] * 8 + [2] * 5 + [3] * 12 + [4] * 10
            allocation += list(range(5, covered))
            while len(allocation) < num_tests:
                allocation += list(range(5, covered))
            for i in range(num_tests):
                req = reqs[allocation[i] % covered]
                test = m.TestCase(
                    project_id=project.id,
                    suite_id=suites[i % 4].id,
                    title=f"{req.title} / escenario {i + 1}",
                    kind="Automatizada" if i % 3 == 0 else "Manual",
                    priority="Alta" if i < 40 else "Media",
                    mandatory=i < 40,
                    owner="Equipo QA",
                    preconditions="Usuario de prueba habilitado y entorno local disponible.",
                    steps="1. Acceder al portal.\n2. Completar la operación.\n3. Verificar el resultado.",
                    expected="La operación se completa y queda registrada.",
                )
                db.add(test)
                db.flush()
                tests.append(test)
                db.add(m.RequirementTest(requirement_id=req.id, test_case_id=test.id))
                status = (
                    "Aprobada"
                    if i < (198 if pnum == 0 else 18)
                    else ("Fallida" if i < (216 if pnum == 0 else 21) else "Pendiente")
                )
                db.add(
                    m.Execution(
                        project_id=project.id,
                        release_id=release.id,
                        cycle_id=cycle.id,
                        test_case_id=test.id,
                        title=test.title,
                        status=status,
                        owner="Equipo QA",
                        environment="QA local",
                        expected=test.expected,
                        actual="Resultado ficticio reproducible para demostración."
                        if status != "Pendiente"
                        else "",
                        evidence="Registro sintético: no ejecutado contra un sistema externo."
                        if status != "Pendiente"
                        else "",
                        duration=12 + i % 30 if status != "Pendiente" else 0,
                        executed_at=datetime(2026, 12, 10, 9, tzinfo=timezone.utc) + timedelta(minutes=i),
                    )
                )
            for i in range(18 if pnum == 0 else 3):
                test_idx = (198 + i) if pnum == 0 else 18 + i
                db.add(
                    m.Defect(
                        project_id=project.id,
                        release_id=release.id,
                        test_case_id=tests[test_idx].id,
                        requirement_id=reqs[allocation[test_idx] % covered].id,
                        title=[
                            "Error al actualizar el estado de la solicitud",
                            "Validación incorrecta de documentos",
                            "Fallo en la notificación de avance",
                        ][i % 3],
                        severity="Crítica" if i < 2 else "Alta" if i < 6 else "Media",
                        priority="Alta" if i < 6 else "Media",
                        status=["Abierto", "En análisis", "En progreso"][i % 3],
                        description="Incidencia sintética del portal de demostración.",
                        steps="1. Abrir la solicitud.\n2. Cambiar su estado.\n3. Consultar el resultado.",
                        expected="El estado se actualiza.",
                        actual="El estado permanece sin cambios.",
                        owner="Diego Ruiz",
                    )
                )
            dep = None
            for i, stage in enumerate(["Desarrollo", "Pruebas", "Calidad", "Producción"]):
                activity = m.Activity(
                    project_id=project.id,
                    release_id=release.id,
                    title=stage,
                    start_date=f"2026-12-{1 + i * 5:02}",
                    target_date=f"2026-12-{5 + i * 5:02}",
                    progress=100 if i < 2 else 55 if i == 2 else 0,
                    dependency_id=dep,
                    owner="Laura Martín",
                )
                db.add(activity)
                db.flush()
                dep = activity.id
            db.add(
                m.Audit(
                    project_id=project.id,
                    user_id=user.id,
                    entity="projects",
                    entity_id=project.id,
                    action="Cargar datos de demostración",
                    changes={"synthetic": True, "requirements": total_req, "tests": num_tests},
                )
            )
        db.commit()
        print("Datos ficticios cargados. Usuario: admin@example.com. Contraseña: definida mediante entorno.")


if __name__ == "__main__":
    seed()
