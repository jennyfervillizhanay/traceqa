"""Prescriptive acceptance criteria for labelled synthetic requirements, not test results."""

import re

from sqlalchemy import select

from . import models as m

LEGACY = "Validar los datos de entrada.\nMostrar el resultado esperado.\nRegistrar la operación."
SERVICE_LEGACY = (
    "Crear solicitud de servicio.\nConsultar estado en tiempo real.\nRecibir notificaciones de avance."
)
TITLES = [
    "Registro de nuevos clientes",
    "Inicio de sesión y recuperación",
    "Gestión de perfil del cliente",
    "Consulta de productos y servicios",
    "Solicitud y seguimiento de servicios",
]


def acceptance(title: str, area: str) -> str:
    specific = {
        TITLES[0]: [
            "Con los datos obligatorios válidos y un correo no registrado, al confirmar se crea una sola cuenta y se comunica el resultado.",
            "Si faltan datos o el correo ya existe, se informa del campo que requiere corrección sin crear registros duplicados.",
            "La confirmación no muestra contraseñas ni datos privados de otras cuentas.",
        ],
        TITLES[1]: [
            "Con credenciales válidas de una cuenta activa, el acceso crea una sesión y permite consultar únicamente los recursos autorizados.",
            "Con credenciales incorrectas o cuenta inactiva, se rechaza el acceso con un mensaje genérico, sin distinguir la existencia de la cuenta.",
            "Al cerrar o caducar la sesión, las consultas protegidas exigen autenticarse de nuevo. La recuperación no confirma si un correo está registrado.",
        ],
        TITLES[2]: [
            "Una persona autenticada puede consultar y actualizar exclusivamente los campos editables de su perfil.",
            "Si un dato no cumple su formato o el correo pertenece a otra cuenta, se mantiene el perfil anterior y se informa de la validación.",
            "Tras guardar correctamente, los cambios se conservan al recargar; la operación no modifica perfiles ajenos ni permisos.",
        ],
        TITLES[3]: [
            "El catálogo muestra únicamente productos y servicios publicados para el contexto seleccionado.",
            "La búsqueda y los filtros se aplican conjuntamente y la paginación conserva esos filtros sin duplicar registros.",
            "Un elemento sin disponibilidad se identifica claramente y no permite completar una solicitud no válida.",
        ],
        TITLES[4]: [
            "Una persona autenticada puede registrar una solicitud con los datos obligatorios y obtiene una referencia única.",
            "La consulta por referencia muestra el estado persistido de una solicitud propia; una referencia ajena no revela información.",
            "Un cambio de estado autorizado conserva el historial y genera el aviso previsto; repetir la confirmación no duplica la solicitud.",
        ],
    }
    if title in specific:
        return "\n".join(specific[title])
    areas = {
        "Cuentas": [
            "Con una cuenta activa y permisos suficientes, la operación del flujo valida los datos obligatorios antes de guardar.",
            "Una cuenta sin permisos o una sesión caducada no puede consultar ni modificar datos protegidos.",
            "Un error de validación conserva los datos persistidos anteriores y no expone credenciales.",
        ],
        "Catálogo": [
            "La consulta del flujo respeta el contexto y solo devuelve elementos publicados y accesibles.",
            "Los filtros y la paginación conservan sus criterios, y un conjunto vacío se comunica sin presentar datos de otro contexto.",
            "Una referencia inexistente o archivada se rechaza sin modificar el catálogo.",
        ],
        "Servicios": [
            "La solicitud del flujo exige los datos obligatorios y pertenece a la persona y al contexto autorizados.",
            "Cada cambio de estado sigue una transición permitida y conserva su historial de modificaciones.",
            "Una solicitud ajena o una transición no permitida se rechaza sin alterar su estado ni crear duplicados.",
        ],
        "Notificaciones": [
            "El aviso del flujo se asocia a su destinatario y a la operación que lo origina, sin incluir secretos.",
            "Solo el destinatario puede consultar o marcar como leído el aviso; el cambio persiste al recargar.",
            "Si la preferencia de recepción está desactivada, no se genera un aviso nuevo y se conserva la operación de origen.",
        ],
    }
    return "\n".join(areas[area])


def enrich(db, actor):
    """Idempotent: update only unchanged seed criteria in explicitly demo projects."""
    from .resources import record

    changed = []
    rows = db.scalars(select(m.Requirement).join(m.Project).where(m.Project.demo.is_(True)))
    for row in rows:
        generated = re.fullmatch(
            r"(Cuentas|Catálogo|Servicios|Notificaciones): validación del flujo \d+", row.title
        )
        if row.title not in TITLES and not generated:
            continue
        if row.acceptance not in (LEGACY, SERVICE_LEGACY) or row.area not in (
            "Cuentas",
            "Catálogo",
            "Servicios",
            "Notificaciones",
        ):
            continue
        old = row.acceptance
        row.acceptance = acceptance(row.title, row.area)
        record(
            db,
            actor,
            row.project_id,
            "requirements",
            row.id,
            "Enriquecer criterios sintéticos",
            {"acceptance": {"before": old, "after": row.acceptance}},
        )
        changed.append(row.id)
    return changed
