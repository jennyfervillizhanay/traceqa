"""Freeze installed distributions reachable from requested roots, excluding unused tooling."""

from importlib.metadata import distribution
from pathlib import Path

from packaging.requirements import Requirement
from packaging.utils import canonicalize_name

root = Path(__file__).resolve().parents[1] / "backend"


def lock(filename, roots):
    seen = {}

    def visit(spec):
        requirement = Requirement(spec)
        name = canonicalize_name(requirement.name)
        current = seen.get(name, set())
        extras = requirement.extras | {""}
        if name in seen and extras <= current:
            return
        seen[name] = current | extras
        dist = distribution(name)
        for dep in dist.requires or []:
            child = Requirement(dep)
            if child.marker is None or any(
                child.marker.evaluate({"extra": extra}) for extra in extras
            ):
                visit(str(child))

    for spec in roots:
        visit(spec)
    (root / filename).write_text(
        "\n".join(f"{name}=={distribution(name).version}" for name in sorted(seen))
        + "\n"
    )


roots = [
    line
    for line in (root / "requirements.in").read_text().splitlines()
    if line and not line.startswith("#")
]
lock("requirements.txt", roots)
lock("requirements-dev.txt", roots + ["pytest", "httpx", "ruff", "pip-audit", "pypdf"])
