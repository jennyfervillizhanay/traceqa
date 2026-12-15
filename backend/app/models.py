from datetime import datetime, timezone

from sqlalchemy import (
    JSON,
    Boolean,
    CheckConstraint,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column

from .db import Base


def now() -> datetime:
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(254), unique=True)
    name: Mapped[str] = mapped_column(String(100))
    surname: Mapped[str] = mapped_column(String(100), default="")
    password_hash: Mapped[str] = mapped_column(Text)
    role: Mapped[str] = mapped_column(String(20), default="analyst")
    preferences: Mapped[dict] = mapped_column(JSON, default=dict)
    active: Mapped[bool] = mapped_column(Boolean, default=True)
    __table_args__ = (CheckConstraint("role IN ('admin','analyst','viewer')"),)


class LoginSession(Base):
    __tablename__ = "sessions"
    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    csrf: Mapped[str] = mapped_column(String(64))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class LoginAttempt(Base):
    __tablename__ = "login_attempts"
    id: Mapped[int] = mapped_column(primary_key=True)
    fingerprint: Mapped[str] = mapped_column(String(64), index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now, index=True)


class Project(Base):
    __tablename__ = "projects"
    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String(200))
    description: Mapped[str] = mapped_column(Text, default="")
    owner: Mapped[str] = mapped_column(String(100), default="")
    status: Mapped[str] = mapped_column(String(30), default="Activo")
    target_date: Mapped[str] = mapped_column(String(10), default="")
    demo: Mapped[bool] = mapped_column(Boolean, default=False)
    archived: Mapped[bool] = mapped_column(Boolean, default=False)
    gates: Mapped[dict] = mapped_column(
        JSON,
        default=lambda: {"coverage": 90, "approval": 95, "critical": 0, "traceability": 95, "mandatory": 100},
    )


class Membership(Base):
    __tablename__ = "memberships"
    id: Mapped[int] = mapped_column(primary_key=True)
    project_id: Mapped[int] = mapped_column(ForeignKey("projects.id"), index=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    __table_args__ = (UniqueConstraint("project_id", "user_id"),)


class Scoped:
    id: Mapped[int] = mapped_column(primary_key=True)
    project_id: Mapped[int] = mapped_column(ForeignKey("projects.id"), index=True)
    title: Mapped[str] = mapped_column(String(200))
    description: Mapped[str] = mapped_column(Text, default="")
    owner: Mapped[str] = mapped_column(String(100), default="")
    archived: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


class Release(Scoped, Base):
    __tablename__ = "releases"
    version: Mapped[str] = mapped_column(String(50))
    status: Mapped[str] = mapped_column(String(30), default="En preparación")
    target_date: Mapped[str] = mapped_column(String(10), default="")
    gates: Mapped[dict] = mapped_column(JSON, default=dict)
    evidence: Mapped[str] = mapped_column(Text, default="")
    __table_args__ = (UniqueConstraint("project_id", "version"),)


class Requirement(Scoped, Base):
    __tablename__ = "requirements"
    release_id: Mapped[int] = mapped_column(ForeignKey("releases.id"), index=True)
    area: Mapped[str] = mapped_column(String(100), default="General")
    kind: Mapped[str] = mapped_column(String(30), default="Funcional")
    priority: Mapped[str] = mapped_column(String(20), default="Media")
    status: Mapped[str] = mapped_column(String(30), default="Borrador")
    acceptance: Mapped[str] = mapped_column(Text, default="")


class Suite(Scoped, Base):
    __tablename__ = "suites"


class TestCase(Scoped, Base):
    __tablename__ = "test_cases"
    suite_id: Mapped[int | None] = mapped_column(ForeignKey("suites.id"), nullable=True, index=True)
    kind: Mapped[str] = mapped_column(String(30), default="Manual")
    priority: Mapped[str] = mapped_column(String(20), default="Media")
    preconditions: Mapped[str] = mapped_column(Text, default="")
    steps: Mapped[str] = mapped_column(Text, default="")
    expected: Mapped[str] = mapped_column(Text, default="")
    mandatory: Mapped[bool] = mapped_column(Boolean, default=False)


class RequirementTest(Base):
    __tablename__ = "requirement_tests"
    requirement_id: Mapped[int] = mapped_column(ForeignKey("requirements.id"), primary_key=True)
    test_case_id: Mapped[int] = mapped_column(ForeignKey("test_cases.id"), primary_key=True)


class Cycle(Scoped, Base):
    __tablename__ = "cycles"
    release_id: Mapped[int] = mapped_column(ForeignKey("releases.id"), index=True)
    environment: Mapped[str] = mapped_column(String(100), default="QA local")
    status: Mapped[str] = mapped_column(String(30), default="Pendiente")


class Execution(Scoped, Base):
    __tablename__ = "executions"
    release_id: Mapped[int] = mapped_column(ForeignKey("releases.id"), index=True)
    test_case_id: Mapped[int] = mapped_column(ForeignKey("test_cases.id"), index=True)
    cycle_id: Mapped[int | None] = mapped_column(ForeignKey("cycles.id"), nullable=True, index=True)
    status: Mapped[str] = mapped_column(String(30), default="Pendiente")
    environment: Mapped[str] = mapped_column(String(100), default="QA local")
    expected: Mapped[str] = mapped_column(Text, default="")
    actual: Mapped[str] = mapped_column(Text, default="")
    evidence: Mapped[str] = mapped_column(Text, default="")
    executed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    duration: Mapped[float] = mapped_column(Float, default=0)
    __table_args__ = (
        CheckConstraint("duration >= 0"),
        CheckConstraint("status IN ('Pendiente','En ejecución','Aprobada','Fallida','Bloqueada','Omitida')"),
    )


class Defect(Scoped, Base):
    __tablename__ = "defects"
    release_id: Mapped[int] = mapped_column(ForeignKey("releases.id"), index=True)
    test_case_id: Mapped[int | None] = mapped_column(ForeignKey("test_cases.id"), nullable=True, index=True)
    requirement_id: Mapped[int | None] = mapped_column(
        ForeignKey("requirements.id"), nullable=True, index=True
    )
    severity: Mapped[str] = mapped_column(String(20), default="Media")
    priority: Mapped[str] = mapped_column(String(20), default="Media")
    status: Mapped[str] = mapped_column(String(30), default="Abierto")
    steps: Mapped[str] = mapped_column(Text, default="")
    expected: Mapped[str] = mapped_column(Text, default="")
    actual: Mapped[str] = mapped_column(Text, default="")
    evidence: Mapped[str] = mapped_column(Text, default="")


class Activity(Scoped, Base):
    __tablename__ = "activities"
    release_id: Mapped[int] = mapped_column(ForeignKey("releases.id"), index=True)
    start_date: Mapped[str] = mapped_column(String(10))
    target_date: Mapped[str] = mapped_column(String(10))
    progress: Mapped[int] = mapped_column(Integer, default=0)
    dependency_id: Mapped[int | None] = mapped_column(ForeignKey("activities.id"), nullable=True)
    __table_args__ = (CheckConstraint("progress >= 0 AND progress <= 100"),)


class Audit(Base):
    __tablename__ = "audit"
    id: Mapped[int] = mapped_column(primary_key=True)
    project_id: Mapped[int | None] = mapped_column(ForeignKey("projects.id"), nullable=True, index=True)
    user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now, index=True)
    entity: Mapped[str] = mapped_column(String(100))
    entity_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    action: Mapped[str] = mapped_column(String(100))
    result: Mapped[str] = mapped_column(String(40), default="Correcto")
    changes: Mapped[dict] = mapped_column(JSON, default=dict)


class Notification(Base):
    __tablename__ = "notifications"
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    audit_id: Mapped[int] = mapped_column(ForeignKey("audit.id"))
    read: Mapped[bool] = mapped_column(Boolean, default=False)
    __table_args__ = (UniqueConstraint("user_id", "audit_id"),)
