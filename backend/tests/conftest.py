import os
import secrets
from datetime import datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app import models as m
from app.auth import digest, hasher
from app.db import Base, get_db
from app.main import app

PASSWORD = secrets.token_urlsafe(24)
HASH = hasher.hash(PASSWORD)


@pytest.fixture(scope="session")
def engine():
    url = os.environ.get("TEST_DATABASE_URL", "sqlite+pysqlite:///:memory:")
    if "postgresql" in url and not url.rsplit("/", 1)[-1].endswith("_test"):
        raise RuntimeError("Tests require a database ending in _test")
    if url.startswith("sqlite"):
        from sqlalchemy.pool import StaticPool

        instance = create_engine(
            url, connect_args={"check_same_thread": False, "autocommit": False}, poolclass=StaticPool
        )
        from sqlalchemy import event

        @event.listens_for(instance, "connect")
        def fk(conn, _):
            conn.execute("PRAGMA foreign_keys=ON")
    else:
        instance = create_engine(url)
    Base.metadata.create_all(instance)
    yield instance
    Base.metadata.drop_all(instance)
    instance.dispose()


@pytest.fixture
def context(engine):
    connection = engine.connect()
    transaction = connection.begin()
    db = Session(connection, join_transaction_mode="create_savepoint", expire_on_commit=False)
    users = [
        m.User(
            email=f"{role}@example.com",
            name=role,
            password_hash=HASH,
            role="analyst" if role == "outsider" else role,
        )
        for role in ["admin", "analyst", "viewer", "outsider"]
    ]
    db.add_all(users)
    db.flush()
    projects = [m.Project(title=f"Proyecto {i}", demo=True) for i in range(2)]
    db.add_all(projects)
    db.flush()
    for user in users[:3]:
        db.add(m.Membership(project_id=projects[0].id, user_id=user.id))
    releases = [
        m.Release(project_id=project.id, title="Release inicial", version="1.0.0") for project in projects
    ]
    db.add_all(releases)
    db.flush()
    reqs = [
        m.Requirement(
            project_id=projects[0].id, release_id=releases[0].id, title=f"Requisito {i}", area="Cuentas"
        )
        for i in range(2)
    ]
    tests = [m.TestCase(project_id=projects[0].id, title=f"Caso {i}", mandatory=i == 0) for i in range(2)]
    db.add_all(reqs + tests)
    db.flush()
    for req, case in zip(reqs, tests):
        db.add(m.RequirementTest(requirement_id=req.id, test_case_id=case.id))
    for i, test in enumerate(tests):
        db.add(
            m.Execution(
                project_id=projects[0].id,
                release_id=releases[0].id,
                test_case_id=test.id,
                title=test.title,
                status="Aprobada" if i == 0 else "Fallida",
            )
        )
    defect = m.Defect(
        project_id=projects[0].id,
        release_id=releases[0].id,
        title="Defecto crítico",
        severity="Crítica",
        requirement_id=reqs[1].id,
        test_case_id=tests[1].id,
    )
    db.add(defect)
    db.flush()
    db.commit()
    app.dependency_overrides[get_db] = lambda: db

    def client(role="admin"):
        index = ["admin", "analyst", "viewer", "outsider"].index(role)
        token, csrf = secrets.token_urlsafe(32), secrets.token_urlsafe(24)
        session = m.LoginSession(
            id=digest(token),
            user_id=users[index].id,
            csrf=csrf,
            expires_at=datetime.now(timezone.utc) + timedelta(hours=1),
        )
        db.add(session)
        db.commit()
        cli = TestClient(app, raise_server_exceptions=False)
        cli.cookies.set("traceqa_session", token, path="/api")
        cli.headers.update({"X-CSRF-Token": csrf})
        return cli

    yield {
        "db": db,
        "client": client,
        "users": users,
        "projects": projects,
        "releases": releases,
        "requirements": reqs,
        "tests": tests,
        "defect": defect,
        "password": PASSWORD,
    }
    app.dependency_overrides.clear()
    db.close()
    transaction.rollback()
    connection.close()
