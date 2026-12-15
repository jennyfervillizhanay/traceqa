"""Rotate only TraceQA's local bootstrap account; secrets never enter arguments or output."""

import json
import os
import secrets
import subprocess
import tempfile
from pathlib import Path

import httpx

root = Path(__file__).resolve().parents[1]
env_path = root / ".env"
credentials_path = root / ".local-credentials"
original_env = env_path.read_text()
values = dict(
    line.split("=", 1)
    for line in original_env.splitlines()
    if "=" in line and not line.startswith("#")
)
old_password = values["TRACEQA_ADMIN_PASSWORD"]
new_password = secrets.token_urlsafe(36)
email = "admin@example.com"
program = """
import json, sys
from sqlalchemy import select, delete
from app.db import SessionLocal
from app.auth import hasher
from app.models import User, LoginSession, Audit
payload=json.load(sys.stdin)
with SessionLocal() as db:
    user=db.scalar(select(User).where(User.email==payload['email']))
    if not user: raise RuntimeError('No local bootstrap user found')
    user.password_hash=hasher.hash(payload['password'])
    db.execute(delete(LoginSession).where(LoginSession.user_id==user.id))
    db.add(Audit(user_id=user.id,entity='security',action='Rotar contraseña local y revocar sesiones'))
    db.commit()
print('Rotación y revocación completadas.')
"""
result = subprocess.run(
    ["docker", "compose", "exec", "-T", "api", "python", "-c", program],
    cwd=root,
    input=json.dumps({"email": email, "password": new_password}),
    text=True,
    capture_output=True,
    check=False,
)
if result.returncode:
    raise SystemExit(
        "No se pudo completar la rotación. Los archivos privados se conservan."
    )


def private_replace(path: Path, content: str) -> None:
    with tempfile.NamedTemporaryFile(
        mode="w", dir=root, prefix=".traceqa-secret-", delete=False
    ) as handle:
        temporary = Path(handle.name)
        os.fchmod(handle.fileno(), 0o600)
        handle.write(content)
    os.replace(temporary, path)


updated_env = (
    "\n".join(
        "TRACEQA_ADMIN_PASSWORD=" + new_password
        if line.startswith("TRACEQA_ADMIN_PASSWORD=")
        else line
        for line in original_env.splitlines()
    )
    + "\n"
)
private_replace(env_path, updated_env)
private_replace(
    credentials_path,
    f"URL: http://localhost:5194\nCorreo: {email}\nContraseña: {new_password}\n",
)
# Verify the rotation without disclosing either credential.

with httpx.Client(base_url="http://localhost:8094") as client:
    previous = client.post(
        "/api/v1/auth/login", json={"email": email, "password": old_password}
    )
    current = client.post(
        "/api/v1/auth/login", json={"email": email, "password": new_password}
    )
    assert previous.status_code == 401 and current.status_code == 200
    client.headers["X-CSRF-Token"] = current.json()["csrf"]
    client.post("/api/v1/auth/logout").raise_for_status()
(root / "docs/verification/refinement/password-rotation.json").write_text(
    json.dumps(
        {
            "rotated": True,
            "previous_password_status": previous.status_code,
            "new_password_status": current.status_code,
            "existing_sessions_revoked": True,
            "secret_printed": False,
        },
        indent=2,
    )
    + "\n"
)
print(
    "Contraseña local rotada y sesiones revocadas. Archivos privados actualizados con permisos 600. Sin mostrar secretos."
)
