import json

from defusedxml.ElementTree import fromstring
from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import ValidationError
from sqlalchemy.orm import Session

from .auth import editor
from .db import get_db
from .models import Execution, Release, TestCase, User
from .resources import commit, project_access, record, review_approvals
from .schemas import ImportBatch

router = APIRouter(prefix="/api/v1/imports", tags=["Integraciones"])


@router.post("/results")
async def import_results(
    request: Request, release_id: int, user: User = Depends(editor), db: Session = Depends(get_db)
):
    release = db.get(Release, release_id)
    if not release or release.archived:
        raise HTTPException(404, "Release no encontrada.")
    project_access(db, user, release.project_id)
    body = await request.body()
    try:
        if "xml" in request.headers.get("content-type", ""):
            root = fromstring(body)
            if root.tag not in ("testsuite", "testsuites"):
                raise ValueError("Raíz XML no válida")
            results = []
            for case in root.iter("testcase"):
                # Explicit stable mapping, never guess from test names.
                name = case.attrib.get("name", "")
                if not name.startswith("TC-"):
                    raise ValueError('Cada testcase requiere name="TC-<id>"')
                failure = case.find("failure")
                error = case.find("error")
                failed = failure is not None or error is not None
                status = (
                    "Omitida" if case.find("skipped") is not None else ("Fallida" if failed else "Aprobada")
                )
                node = failure if failure is not None else error
                results.append(
                    {
                        "test_case_id": int(name[3:]),
                        "status": status,
                        "duration": float(case.attrib.get("time", "0")),
                        "actual": ((node.text or node.attrib.get("message", "")) if node is not None else "")[
                            :10000
                        ],
                    }
                )
            payload = {"release_id": release_id, "results": results}
        else:
            payload = json.loads(body)
        batch = ImportBatch.model_validate(payload)
        if batch.release_id != release_id:
            raise ValueError("La release no coincide con el destino")
        ids = [row.test_case_id for row in batch.results]
        if len(set(ids)) != len(ids):
            raise ValueError("Hay casos duplicados en el lote")
        for row in batch.results:
            test = db.get(TestCase, row.test_case_id)
            if not test or test.project_id != release.project_id or test.archived:
                raise ValueError("Caso de prueba inexistente o de otro proyecto")
    except (ValueError, ValidationError, Exception) as exc:
        # Do not log raw imported content, which can include sensitive output.
        record(db, user, release.project_id, "imports", release_id, "Importar resultados", result="Rechazado")
        commit(db)
        raise HTTPException(
            422,
            "Archivo no válido. Usa JSON documentado o JUnit con identificadores TC-<id>, sin entidades XML y con casos del proyecto.",
        ) from exc
    for row in batch.results:
        test = db.get(TestCase, row.test_case_id)
        db.add(
            Execution(
                project_id=release.project_id,
                release_id=release_id,
                test_case_id=test.id,
                title=test.title,
                status=row.status,
                duration=row.duration,
                actual=row.actual,
                expected=test.expected,
                owner=user.name,
                environment="Importación CI",
                evidence="Resultado importado por usuario autenticado",
            )
        )
    record(
        db,
        user,
        release.project_id,
        "imports",
        release_id,
        "Importar resultados",
        {
            "count": len(batch.results),
            "format": "JUnit" if "xml" in request.headers.get("content-type", "") else "JSON",
        },
    )
    review_approvals(db, user, release.project_id)
    commit(db)
    return {
        "imported": len(batch.results),
        "source": "Archivo importado; no implica conexión con un proveedor CI.",
    }
