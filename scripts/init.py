"""Generate private local credentials once. Never print secrets."""

import secrets
from pathlib import Path

root = Path(__file__).resolve().parents[1]
env = root / ".env"
if not env.exists():
    db_password = secrets.token_urlsafe(32)
    admin_password = secrets.token_urlsafe(24)
    env.write_text(
        f"POSTGRES_USER=traceqa\nPOSTGRES_PASSWORD={db_password}\nPOSTGRES_DB=traceqa\nDATABASE_URL=postgresql+psycopg://traceqa:{db_password}@db:5432/traceqa\nTRACEQA_ADMIN_PASSWORD={admin_password}\nALLOWED_ORIGIN=http://localhost:5194\nCOOKIE_SECURE=false\n"
    )
    env.chmod(0o600)
    credentials = root / ".local-credentials"
    credentials.write_text(
        f"URL: http://localhost:5194\nCorreo: admin@example.com\nContraseña: {admin_password}\n"
    )
    credentials.chmod(0o600)
    print(
        "Configuración y acceso creados en .env y .local-credentials (privados, excluidos de Git)."
    )
else:
    print("Configuración existente conservada.")
