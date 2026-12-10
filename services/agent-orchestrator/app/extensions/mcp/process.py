"""Child-process management for MCP servers (ADR-012 §Decision / §Spawn policy).

Two contracts live here and nowhere else:

* **env** — a child gets the minimal allowlist plus the declared ``env://`` refs
  resolved through ``security.secrets.resolve_secret``. ``dict(os.environ)`` is
  never used: the parent holds ``QA_ORCH_TOKEN`` and provider keys (T-07).
* **kill** — a child is started in its own process group/session and killed as a
  *tree*, so a server that spawns helpers leaves no orphan behind (AC-F050-4).
"""
from __future__ import annotations

import os
import re
import subprocess
import sys
from typing import Mapping, Sequence

from app.security.secrets import resolve_secret

#: ADR-012:45 — nothing else crosses into the child by inheritance.
ALLOWED_ENV: tuple[str, ...] = (
    "PATH",
    "SystemRoot",
    "SYSTEMROOT",
    "COMSPEC",
    "PATHEXT",
    "TEMP",
    "TMP",
    "HOME",
    "LANG",
    "LC_ALL",
)
#: ADR-012:46 — defence in depth for a hand-built spec that skipped validation.
MAX_RESTARTS_CEILING = 3
BACKOFF_FLOOR_MS = 500
BACKOFF_CEILING_MS = 30_000


def clamp_restarts(declared: object) -> int:
    try:
        value = int(declared)  # type: ignore[arg-type]
    except (TypeError, ValueError):
        return 0
    return max(0, min(value, MAX_RESTARTS_CEILING))


def clamp_backoff(declared: object) -> int:
    try:
        value = int(declared)  # type: ignore[arg-type]
    except (TypeError, ValueError):
        return BACKOFF_FLOOR_MS
    return max(BACKOFF_FLOOR_MS, min(value, BACKOFF_CEILING_MS))


#: The manifest's own ``env://<NAME>`` grammar (``app.extensions.manifest``):
#: the two validators must agree, or a manifest the loader accepted cannot spawn.
_CHILD_REF_RE = re.compile(r"^env://[A-Za-z0-9_]{1,64}$")
#: Never readable into a child even by a declared ref (zero-leak outbound).
_DENIED_SEGMENTS = (
    "TOKEN",
    "SECRET",
    "KEY",
    "PASSWORD",
    "PRIVATE",
    "CONN",
    "AWS",
    "OPENAI",
    "ANTHROPIC",
    "ORCH",
)


def resolve_child_ref(ref: object) -> str:
    """Resolve one declared child ref; anything outside the grammar fails closed."""
    if isinstance(ref, str) and _CHILD_REF_RE.match(ref):
        name = ref[len("env://"):]
        if not any(segment in name.upper() for segment in _DENIED_SEGMENTS):
            return os.environ[name]
    return resolve_secret(ref)


def child_env(refs: Mapping[str, str] | None) -> dict[str, str]:
    """Allowlist + resolved refs; an unresolvable ref raises (fail-closed)."""
    env = {name: os.environ[name] for name in ALLOWED_ENV if name in os.environ}
    for name, ref in (refs or {}).items():
        env[str(name)] = resolve_child_ref(ref)
    return env


def _taskkill() -> str:
    system_root = os.environ.get("SystemRoot") or os.environ.get("SYSTEMROOT") or r"C:\Windows"
    candidate = os.path.join(system_root, "System32", "taskkill.exe")
    return candidate if os.path.exists(candidate) else "taskkill"


def spawn(argv: Sequence[str], env: Mapping[str, str]) -> subprocess.Popen:
    """Start one stdio server in its own group, stdin/stdout piped as text."""
    common = {
        "stdin": subprocess.PIPE,
        "stdout": subprocess.PIPE,
        "stderr": subprocess.DEVNULL,
        "env": dict(env),
        "text": True,
        "encoding": "utf-8",
        "errors": "replace",
        "bufsize": 1,
    }
    if os.name == "nt":
        flags = getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)
        return subprocess.Popen(  # noqa: S603 - operator opt-in (T-05)
            list(argv), creationflags=flags, **common
        )
    return subprocess.Popen(list(argv), start_new_session=True, **common)  # noqa: S603


def kill_tree(pid: int | None, *, grace_s: float = 3.0) -> None:
    """Kill the whole tree; idempotent, and never raises for an already-dead pid."""
    if not pid:
        return
    if os.name == "nt":
        subprocess.run(
            [_taskkill(), "/PID", str(pid), "/T", "/F"],
            capture_output=True,
            check=False,
        )
        return
    import signal
    import time

    try:
        os.killpg(os.getpgid(pid), signal.SIGTERM)
    except (ProcessLookupError, PermissionError):
        return
    deadline = time.monotonic() + grace_s
    while time.monotonic() < deadline:
        try:
            os.kill(pid, 0)
        except (ProcessLookupError, PermissionError):
            return
        time.sleep(0.05)
    try:
        os.killpg(os.getpgid(pid), signal.SIGKILL)
    except (ProcessLookupError, PermissionError):
        pass


def python_command_ok(argv: Sequence[str]) -> bool:
    """A spec must at least name a program; the manifest already checked the shape."""
    return bool(argv) and all(isinstance(part, str) for part in argv)


def current_interpreter() -> str:
    return sys.executable or "python"
