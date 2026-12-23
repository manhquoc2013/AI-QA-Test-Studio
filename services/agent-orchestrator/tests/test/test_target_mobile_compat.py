"""M-021 / F-122 acceptance oracles — compatibility & no-touch (AC-32).

Wave 1, test-first from ``ba/00-lean-spec.md`` + ``design/00-design-plan.md``
(D-3): schema stays v10, existing M-021 surfaces stay intact, and the new
modules import no forbidden subsystem (no vision/Appium, no generator coupling,
no schema/spec file dependency). Static checks never require the new modules to
exist as a hard collection error — the importability is asserted explicitly.
"""
from __future__ import annotations

import ast
import importlib
from pathlib import Path

import pytest

APP_ROOT = Path(__file__).resolve().parents[2] / "app"
NEW_MODULES = ("app/targets/scan.py", "app/targets/mobile_suite.py")
FORBIDDEN_PREFIXES = (
    "app.generator",
    "app.schemas.test_artifact",
    "app.vision",
    "appium",
    "selenium",
    "playwright",
    "requests",
    "httpx",
    "urllib",
)


def _need(module_name: str):
    try:
        return importlib.import_module(module_name)
    except ImportError as exc:
        pytest.fail(f"module {module_name!r} is not importable yet: {exc}")


def _imports_of(path: Path) -> set[str]:
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    found: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                found.add(alias.name)
        elif isinstance(node, ast.ImportFrom):
            if node.level and node.level > 0:
                found.add("." * node.level + (node.module or ""))
            elif node.module:
                found.add(node.module)
    return found


# --------------------------------------------------------------------- AC-32
def test_ac32_schema_stays_v10_and_new_modules_import_no_forbidden_subsystem():
    migrations = _need("app.storage.migrations")
    assert migrations.SCHEMA_VERSION == 10, "AC-32 freezes SCHEMA_VERSION at 10"
    assert sorted(migrations._LADDER) == list(range(1, 11)), (
        "AC-32 forbids adding a migration step"
    )
    assert migrations._LADDER[10].__name__ == "_v10_test_suites"

    for relative in NEW_MODULES:
        path = APP_ROOT / "targets" / Path(relative).name
        assert path.is_file(), f"expected new module {path} to ship with F-122"
        imports = _imports_of(path)
        offending = sorted(
            imp
            for imp in imports
            if any(imp == prefix or imp.startswith(prefix + ".") for prefix in FORBIDDEN_PREFIXES)
        )
        assert offending == [], f"{relative} imports forbidden subsystem(s): {offending}"

        # Layer invariant: every absolute import resolves to the app package.
        non_app = sorted(
            imp
            for imp in imports
            if not imp.startswith(".") and imp.split(".")[0] not in {"app"} | _STDLIB
        )
        assert non_app == [], f"{relative} has non-app, non-stdlib imports: {non_app}"


def test_ac32_existing_m021_surface_and_machine_check_kinds_unchanged():
    targets_router = _need("app.api.targets_router")
    paths_methods: set[tuple[str, str]] = set()
    for route in targets_router.router.routes:
        path = str(getattr(route, "path", ""))
        if not path.startswith("/targets"):
            path = f"/targets{path}"
        for method in getattr(route, "methods", None) or set():
            paths_methods.add((method.upper(), path))
    for required in (
        ("GET", "/targets/profiles"),
        ("POST", "/targets/profiles"),
        ("POST", "/targets/snapshot"),
        ("POST", "/targets/act"),
    ):
        assert required in paths_methods, f"existing route {required} disappeared"

    android = _need("app.targets.android")
    adapter_cls = android.AndroidTargetAdapter
    assert callable(getattr(adapter_cls, "snapshot", None))
    assert callable(getattr(adapter_cls, "act", None))
    assert android.parse_uiautomator_xml is not None

    evidence = _need("app.targets.mobile_evidence")
    assert tuple(evidence.MACHINE_CHECK_KINDS) == (
        "ui_contains",
        "ui_not_contains",
        "role_state",
        "app_running",
    )

    explorer = _need("app.explorer.store")
    assert explorer.SITE_MODEL_SCHEMA_VERSION == 2

    # The F-075 adapter is still the source of scan input: the new modules exist
    # and import cleanly once F-122 ships (fail clearly if they do not).
    for module_name in ("app.targets.scan", "app.targets.mobile_suite"):
        _need(module_name)


_STDLIB: set[str] = {
    "abc",
    "ast",
    "asyncio",
    "base64",
    "collections",
    "contextlib",
    "dataclasses",
    "datetime",
    "enum",
    "functools",
    "hashlib",
    "heapq",
    "hmac",
    "html",
    "io",
    "itertools",
    "json",
    "logging",
    "math",
    "os",
    "pathlib",
    "queue",
    "re",
    "secrets",
    "shutil",
    "sqlite3",
    "subprocess",
    "sys",
    "threading",
    "time",
    "typing",
    "unicodedata",
    "urllib",
    "uuid",
    "xml",
}
