"""Check shareable project artifacts for local secret values without printing them."""

import base64
import io
import json
import re
import subprocess
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def audit(additional_secrets: list[str] | None = None) -> dict:
    values = dict(
        line.split("=", 1)
        for line in (ROOT / ".env").read_text().splitlines()
        if "=" in line and not line.startswith("#")
    )
    secrets = [
        value.encode()
        for key, value in values.items()
        if re.search("PASSWORD|TOKEN|SECRET", key) and len(value) >= 12
    ]
    secrets.extend(
        value.encode() for value in (additional_secrets or []) if len(value) >= 12
    )
    files = (
        subprocess.check_output(
            ["git", "ls-files", "--cached", "--others", "--exclude-standard", "-z"],
            cwd=ROOT,
        )
        .decode()
        .split("\0")
    )
    files = [ROOT / file for file in files if file]
    for folder in ["frontend/playwright-report", "frontend/test-results"]:
        directory = ROOT / folder
        if directory.exists():
            files.extend(file for file in directory.rglob("*") if file.is_file())
    failures = []
    for file in files:
        if not file.is_file():
            continue
        content = file.read_bytes()
        hit = any(secret in content for secret in secrets)
        if file.suffix == ".html":
            for match in re.finditer(
                rb"data:application/zip;base64,([A-Za-z0-9+/=]+)", content
            ):
                archive = zipfile.ZipFile(io.BytesIO(base64.b64decode(match[1])))
                hit = hit or any(
                    secret in archive.read(name)
                    for name in archive.namelist()
                    for secret in secrets
                )
        if hit:
            failures.append(str(file.relative_to(ROOT)))
    ignored = subprocess.run(
        ["git", "check-ignore", ".env", ".local-credentials"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=True,
    ).stdout.splitlines()
    result = {
        "checked_files": len(files),
        "secret_matches": failures,
        "private_paths_ignored": set(ignored) == {".env", ".local-credentials"},
        "private_permissions_600": all(
            (ROOT / name).stat().st_mode & 0o777 == 0o600
            for name in [".env", ".local-credentials"]
        ),
    }
    (ROOT / "docs/verification/refinement/private-artifacts.json").write_text(
        json.dumps(result, indent=2) + "\n"
    )
    assert (
        not failures
        and result["private_paths_ignored"]
        and result["private_permissions_600"]
    ), "Revisar el informe local de higiene de secretos; no se muestran valores."
    return result


if __name__ == "__main__":
    result = audit()
    print(
        f"{result['checked_files']} archivos revisados, sin secretos locales en los artefactos compartibles."
    )
