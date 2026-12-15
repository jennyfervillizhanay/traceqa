"""Run inside TraceQA's API container via stdin. Never prints user secrets or hashes."""

import argparse
import hashlib
import json
from collections import Counter

from app import models as m
from app.db import SessionLocal
from app.quality import snapshot
from sqlalchemy import func, select

parser = argparse.ArgumentParser()
parser.add_argument("--enrich", action="store_true")
args = parser.parse_args()


def digest_domain(db):
    result = {}
    for cls in [
        m.Project,
        m.Release,
        m.Requirement,
        m.RequirementTest,
        m.TestCase,
        m.Suite,
        m.Cycle,
        m.Execution,
        m.Defect,
        m.Activity,
    ]:
        rows = [
            {
                c.key: getattr(row, c.key)
                for c in cls.__table__.columns
                if not (cls is m.Requirement and c.key == "acceptance")
            }
            for row in db.scalars(select(cls))
        ]
        content = json.dumps(
            sorted(rows, key=lambda x: json.dumps(x, sort_keys=True, default=str)),
            sort_keys=True,
            default=str,
        )
        result[cls.__tablename__] = {
            "count": len(rows),
            "sha256_except_acceptance": hashlib.sha256(content.encode()).hexdigest(),
        }
    return result


def independent(db, pid, rid):
    reqs = list(
        db.scalars(
            select(m.Requirement).where(
                m.Requirement.project_id == pid, m.Requirement.archived.is_(False)
            )
        )
    )
    if rid:
        reqs = [r for r in reqs if r.release_id == rid]
    reqids = {r.id for r in reqs}
    tests = {
        t.id: t
        for t in db.scalars(
            select(m.TestCase).where(
                m.TestCase.project_id == pid, m.TestCase.archived.is_(False)
            )
        )
    }
    linked = [
        (l.requirement_id, l.test_case_id)
        for l in db.scalars(select(m.RequirementTest))
        if l.requirement_id in reqids and l.test_case_id in tests
    ]
    ranked = select(
        m.Execution.id.label("id"),
        func.row_number()
        .over(
            partition_by=m.Execution.test_case_id,
            order_by=(m.Execution.executed_at.desc(), m.Execution.id.desc()),
        )
        .label("rank"),
    ).where(m.Execution.project_id == pid, m.Execution.archived.is_(False))
    if rid:
        ranked = ranked.where(m.Execution.release_id == rid)
    ranked = ranked.subquery()
    latest = {
        e.test_case_id: e
        for e in db.scalars(
            select(m.Execution)
            .join(ranked, m.Execution.id == ranked.c.id)
            .where(ranked.c.rank == 1)
        )
        if e.test_case_id in tests
    }
    selected = set(tests) if rid is None else {t for _, t in linked} | set(latest)
    distribution = Counter(
        latest[t].status if t in latest else "Pendiente" for t in selected
    )
    defects = list(
        db.scalars(
            select(m.Defect).where(
                m.Defect.project_id == pid, m.Defect.archived.is_(False)
            )
        )
    )
    if rid:
        defects = [d for d in defects if d.release_id == rid]
    open_defects = [d for d in defects if d.status != "Cerrado"]
    terminal = {"Aprobada", "Fallida", "Bloqueada", "Omitida"}
    covered = {r for r, _ in linked}
    traced = {r for r, t in linked if t in latest and latest[t].status in terminal}
    executed = sum(distribution[s] for s in terminal)
    pct = lambda n, d: round(n * 100 / d, 1) if d else 0.0
    expected = {
        "requirements": len(reqs),
        "covered": len(covered),
        "planned": len(selected),
        "executed": executed,
        "passed": distribution["Aprobada"],
        "failed": distribution["Fallida"],
        "pending": distribution["Pendiente"],
        "open_defects": len(open_defects),
        "critical": sum(d.severity == "Crítica" for d in open_defects),
        "coverage": pct(len(covered), len(reqs)),
        "progress": pct(executed, len(selected)),
        "approval": pct(
            distribution["Aprobada"], distribution["Aprobada"] + distribution["Fallida"]
        ),
        "traceability": pct(len(traced), len(reqs)),
    }
    mandatory = {identifier for identifier in selected if tests[identifier].mandatory}
    expected["mandatory"] = (
        pct(
            sum(
                identifier in latest and latest[identifier].status == "Aprobada"
                for identifier in mandatory
            ),
            len(mandatory),
        )
        if mandatory
        else 100.0
    )
    actual = snapshot(db, pid, rid)
    assert all(actual["metrics"][k] == value for k, value in expected.items()), (
        "Independent metric mismatch"
    )
    assert all(
        actual["distribution"][key] == distribution[key]
        for key in actual["distribution"]
    )
    assert {row["id"] for row in actual["matrix"]} == reqids
    for row in actual["matrix"]:
        ids = {t for r, t in linked if r == row["id"]}
        done = {
            latest[t].id for t in ids if t in latest and latest[t].status in terminal
        }
        defect_ids = {
            d.id
            for d in defects
            if d.requirement_id == row["id"] or d.test_case_id in ids
        }
        assert set(row["test_ids"]) == ids and row["test_count"] == len(ids)
        assert set(row["execution_ids"]) == done and row["execution_count"] == len(done)
        assert set(row["defect_ids"]) == defect_ids
        assert row["passed"] == sum(
            latest[t].status == "Aprobada"
            for t in ids
            if t in latest and latest[t].status in terminal
        )
    return {
        "project_id": pid,
        "release_id": rid,
        "metrics": expected,
        "matrix_rows_verified": len(actual["matrix"]),
        "ready": actual["ready"],
    }


with SessionLocal() as db:
    before = digest_domain(db)
    changed = []
    if args.enrich:
        from app.demo_requirements import enrich

        actor = db.scalar(
            select(m.User)
            .where(m.User.role == "admin", m.User.active.is_(True))
            .order_by(m.User.id)
        )
        assert actor is not None
        changed = enrich(db, actor)
        db.commit()
    after = digest_domain(db)
    assert before == after, "A domain record changed beyond acceptance criteria"
    relationships = 0
    for link in db.scalars(select(m.RequirementTest)):
        assert (
            db.get(m.Requirement, link.requirement_id).project_id
            == db.get(m.TestCase, link.test_case_id).project_id
        )
        relationships += 1
    for cls in [m.Requirement, m.Execution, m.Defect, m.Cycle, m.Activity]:
        for row in db.scalars(select(cls)):
            assert db.get(m.Release, row.release_id).project_id == row.project_id
            if getattr(row, "test_case_id", None):
                assert db.get(m.TestCase, row.test_case_id).project_id == row.project_id
            if getattr(row, "requirement_id", None):
                requirement = db.get(m.Requirement, row.requirement_id)
                assert (
                    requirement.project_id == row.project_id
                    and requirement.release_id == row.release_id
                )
                if row.test_case_id:
                    assert (
                        db.get(
                            m.RequirementTest, (row.requirement_id, row.test_case_id)
                        )
                        is not None
                    )
            if getattr(row, "cycle_id", None):
                assert db.get(m.Cycle, row.cycle_id).release_id == row.release_id
            relationships += 1
    scopes = []
    for project in db.scalars(select(m.Project).where(m.Project.archived.is_(False))):
        scopes.append(independent(db, project.id, None))
        for release in db.scalars(
            select(m.Release).where(
                m.Release.project_id == project.id, m.Release.archived.is_(False)
            )
        ):
            scopes.append(independent(db, project.id, release.id))
    print(
        json.dumps(
            {
                "domain_fingerprints": after,
                "relationships_verified": relationships,
                "enriched_requirement_ids": changed,
                "scopes": scopes,
            },
            indent=2,
        )
    )
