"""pyproject.toml and requirements.txt must declare the same dependencies.

Both exist, and each is the only one some tool reads. ``npm run setup``
installs requirements.txt with pip; Vercel resolves the serverless function's
dependencies from ``[project].dependencies`` with uv and never looks at the
requirements file. A version bumped in one and not the other would mean the
deployment running something the project does not test, which is how the
first deploy failed: the table was absent, uv installed nothing, and the
function could not import FastAPI.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

if sys.version_info >= (3, 11):
    import tomllib
else:  # pragma: no cover - the project requires 3.11 or later
    import tomli as tomllib

BACKEND = Path(__file__).resolve().parents[1]
PYPROJECT = BACKEND / "pyproject.toml"
REQUIREMENTS = BACKEND / "requirements.txt"

_REQUIREMENT = re.compile(r"^(?P<name>[A-Za-z0-9._-]+)(?P<extras>\[[^\]]*\])?(?P<spec>.*)$")


def _normalise(requirement: str) -> tuple[str, str]:
    """Split a requirement into its lower-cased name and the rest of it."""
    match = _REQUIREMENT.match(requirement.strip())
    assert match, f"could not parse requirement {requirement!r}"
    rest = (match.group("extras") or "") + match.group("spec")
    return match.group("name").lower(), rest.replace(" ", "")


def _from_requirements() -> dict[str, str]:
    found: dict[str, str] = {}
    for raw in REQUIREMENTS.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or line.startswith("-"):
            continue
        name, spec = _normalise(line)
        found[name] = spec
    return found


def _from_pyproject() -> dict[str, str]:
    document = tomllib.loads(PYPROJECT.read_text(encoding="utf-8"))
    declared = document["project"].get("dependencies", [])
    return dict(_normalise(item) for item in declared)


def test_the_two_dependency_lists_agree() -> None:
    pyproject = _from_pyproject()
    requirements = _from_requirements()

    assert pyproject, (
        "pyproject.toml declares no [project].dependencies. Vercel installs the "
        "function from that table, so an empty one deploys an API that cannot "
        "import its own framework."
    )

    only_in_pyproject = sorted(set(pyproject) - set(requirements))
    only_in_requirements = sorted(set(requirements) - set(pyproject))
    assert not only_in_pyproject and not only_in_requirements, (
        f"pyproject.toml alone has {only_in_pyproject}; "
        f"requirements.txt alone has {only_in_requirements}."
    )

    drifted = {
        name: (spec, requirements[name])
        for name, spec in pyproject.items()
        if spec != requirements[name]
    }
    assert not drifted, f"the two files disagree on a version: {drifted!r}"


def test_every_package_the_app_imports_is_declared() -> None:
    """Catch a new third-party import that the deployment would not install."""
    import ast

    # Import name -> distribution name, where the two differ.
    DISTRIBUTION = {"pydantic_settings": "pydantic-settings"}

    imported: set[str] = set()
    for source in (BACKEND / "app").rglob("*.py"):
        tree = ast.parse(source.read_text(encoding="utf-8"), filename=str(source))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                imported |= {alias.name.split(".")[0] for alias in node.names}
            elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
                imported.add(node.module.split(".")[0])

    declared = set(_from_pyproject())
    stdlib = set(sys.stdlib_module_names)
    third_party = {
        DISTRIBUTION.get(name, name).lower()
        for name in imported
        if name not in stdlib and name != "app" and not name.startswith("__")
    }

    missing = sorted(third_party - declared)
    assert not missing, (
        f"app/ imports {missing}, which pyproject.toml does not declare. "
        "The deployed function would fail at import time."
    )
