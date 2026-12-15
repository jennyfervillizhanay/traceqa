from datetime import date
from typing import Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

Priority = Literal["Baja", "Media", "Alta", "Crítica"]
ExecutionStatus = Literal["Pendiente", "En ejecución", "Aprobada", "Fallida", "Bloqueada", "Omitida"]


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class Login(StrictModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class PasswordChange(StrictModel):
    current_password: str = Field(max_length=128)
    password: str = Field(min_length=12, max_length=128)


class Preferences(StrictModel):
    theme: Literal["light", "dark", "system"] = "system"
    language: Literal["es-ES"] = "es-ES"
    timezone: Literal["Europe/Madrid", "UTC", "America/Guayaquil"] = "Europe/Madrid"
    date_format: Literal["DD/MM/YYYY", "YYYY-MM-DD"] = "DD/MM/YYYY"
    notifications: bool = True


class Profile(StrictModel):
    name: str = Field(min_length=1, max_length=100)
    surname: str = Field(max_length=100)
    email: EmailStr
    preferences: Preferences


class UserCreate(StrictModel):
    email: EmailStr
    name: str = Field(min_length=1, max_length=100)
    password: str = Field(min_length=12, max_length=128)
    role: Literal["admin", "analyst", "viewer"] = "viewer"
    project_ids: list[int] = Field(default_factory=list, max_length=100)


class Gates(StrictModel):
    coverage: float = Field(default=90, ge=0, le=100)
    approval: float = Field(default=95, ge=0, le=100)
    critical: int = Field(default=0, ge=0, le=1000)
    traceability: float = Field(default=95, ge=0, le=100)
    mandatory: float = Field(default=100, ge=100, le=100)


class Common(StrictModel):
    title: str = Field(min_length=3, max_length=200)
    description: str = Field(default="", max_length=10000)
    owner: str = Field(default="", max_length=100)
    archived: bool = False


class Dated(StrictModel):
    target_date: str = ""

    @field_validator("target_date")
    @classmethod
    def valid_date(cls, value):
        if value:
            date.fromisoformat(value)
        return value


class ProjectInput(Common, Dated):
    status: Literal["Activo", "En pausa", "Completado"] = "Activo"
    gates: Gates = Field(default_factory=Gates)


class ReleaseInput(Common, Dated):
    version: str = Field(min_length=1, max_length=50)
    status: Literal["En preparación", "En pruebas", "En calidad", "Aprobada", "Entregada"] = "En preparación"
    gates: Gates | None = None
    evidence: str = Field(default="", max_length=10000)


class RequirementInput(Common):
    release_id: int
    area: str = Field(default="General", min_length=1, max_length=100)
    kind: Literal["Funcional", "No funcional"] = "Funcional"
    priority: Priority = "Media"
    status: Literal["Borrador", "En revisión", "Aprobado", "Rechazado"] = "Borrador"
    acceptance: str = Field(default="", max_length=10000)


class SuiteInput(Common):
    pass


class TestInput(Common):
    suite_id: int | None = None
    kind: Literal["Manual", "Automatizada"] = "Manual"
    priority: Priority = "Media"
    preconditions: str = Field(default="", max_length=10000)
    steps: str = Field(default="", max_length=10000)
    expected: str = Field(default="", max_length=10000)
    mandatory: bool = False
    requirement_ids: list[int] = Field(default_factory=list, max_length=200)


class CycleInput(Common):
    release_id: int
    environment: str = Field(default="QA local", max_length=100)
    status: ExecutionStatus = "Pendiente"


class ExecutionInput(Common):
    release_id: int
    test_case_id: int
    cycle_id: int | None = None
    status: ExecutionStatus = "Pendiente"
    environment: str = Field(default="QA local", max_length=100)
    expected: str = Field(default="", max_length=10000)
    actual: str = Field(default="", max_length=10000)
    evidence: str = Field(default="", max_length=10000)
    duration: float = Field(default=0, ge=0, le=604800)


class DefectInput(Common):
    release_id: int
    test_case_id: int | None = None
    requirement_id: int | None = None
    severity: Priority = "Media"
    priority: Priority = "Media"
    status: Literal["Abierto", "En análisis", "En progreso", "Resuelto", "Cerrado", "Reabierto"] = "Abierto"
    steps: str = Field(default="", max_length=10000)
    expected: str = Field(default="", max_length=10000)
    actual: str = Field(default="", max_length=10000)
    evidence: str = Field(default="", max_length=10000)


class ActivityInput(Common, Dated):
    release_id: int
    start_date: date
    progress: int = Field(default=0, ge=0, le=100)
    dependency_id: int | None = None


class LinkInput(StrictModel):
    test_case_id: int


class ImportResult(StrictModel):
    test_case_id: int
    status: ExecutionStatus
    duration: float = Field(default=0, ge=0, le=604800)
    actual: str = Field(default="", max_length=10000)


class ImportBatch(StrictModel):
    release_id: int
    results: list[ImportResult] = Field(min_length=1, max_length=1000)
