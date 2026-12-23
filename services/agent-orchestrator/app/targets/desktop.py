"""Desktop app adapter — agent-desktop CLI, opt-in gated (M-022 / F-078)."""
from __future__ import annotations

import json
import logging
import os
import re
import shutil
import sqlite3
import subprocess
import threading
import time
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from app.security.secret_masker import mask, mask_value
from app.targets.envelope import (
    DEFAULT_MAX_NODES,
    build_envelope,
    clean_scalar,
    make_ref,
    new_snapshot_id,
    parse_ref,
)
from app.targets.errors import ERROR_CODES, TargetError

MAX_TOOL_OUTPUT_BYTES = 1024 * 1024
_CMD_TIMEOUT_SECONDS = 15
_TOOL_NAME = "agent-desktop"
_APP_REF_RE = re.compile(r"^[A-Za-z][A-Za-z0-9_]*(\.[A-Za-z][A-Za-z0-9_]*)+$")
_KEY_RE = re.compile(r"^[A-Za-z0-9+_-]{1,32}$")
_SHELL_META = set(";|&$`()<>\"'\\\n\r\t\x00")
_ACTIONS = ("tap", "type", "key", "launch")
_CODE_SCAN_RE = re.compile(
    r"\b(" + "|".join(re.escape(code) for code in ERROR_CODES) + r")\b"
)
_LOG = logging.getLogger(__name__)


def _has_shell_meta(text: str) -> bool:
    return any(
        char in _SHELL_META or ord(char) < 0x20 or ord(char) == 0x7F for char in text
    )


def _usable_executable(path: Any) -> str | None:
    """Return a spawnable executable path, or None when it is missing/not runnable."""
    if not isinstance(path, str) or not path.strip():
        return None
    candidate = path.strip()
    if os.sep not in candidate and (os.altsep is None or os.altsep not in candidate):
        candidate = shutil.which(candidate) or ""
        if not candidate:
            return None
    if not os.path.isfile(candidate) or not os.access(candidate, os.X_OK):
        return None
    return candidate


def _number(value: Any) -> Any:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return 0
    if isinstance(value, float) and value.is_integer():
        return int(value)
    return value


def _frame_of(raw: dict[str, Any]) -> list[Any]:
    frame = raw.get("bounds_px")
    if frame is None:
        frame = raw.get("bounds")
    if frame is None:
        frame = raw.get("frame")
    if isinstance(frame, dict):
        return [_number(frame.get(key, 0)) for key in ("x", "y", "width", "height")]
    if isinstance(frame, list) and len(frame) == 4:
        return [_number(value) for value in frame]
    return [0, 0, 0, 0]


def _scalar_text(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, str):
        return value
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, (int, float)):
        return str(value)
    return ""


def _clean_candidates(raw: Any) -> list[str]:
    """Stable window/app ids, markup-stripped and masked, never raw trees."""
    if not isinstance(raw, list):
        return []
    out: list[str] = []
    for item in raw:
        value: Any = item
        if isinstance(item, dict):
            value = None
            for key in ("id", "window_id", "app_ref", "name", "title"):
                if item.get(key) is not None:
                    value = item.get(key)
                    break
        if value is None:
            continue
        cleaned = clean_scalar(_scalar_text(value))
        if isinstance(cleaned, str) and cleaned.strip():
            out.append(cleaned.strip())
        if len(out) >= 50:
            break
    return out


def _typed_message(code: str) -> str:
    if code == "AMBIGUOUS_TARGET":
        return "multiple windows match; select one explicitly"
    return f"agent-desktop reported {code}"


def _extract_typed_error(data: dict[str, Any]) -> TargetError | None:
    code: Any = None
    candidates_raw: Any = None
    err = data.get("error")
    if isinstance(err, dict):
        code = err.get("code")
        candidates_raw = err.get("candidates")
    elif isinstance(err, str) and err in ERROR_CODES:
        code = err
    if code is None:
        code = data.get("code")
    if not isinstance(code, str) or code not in ERROR_CODES:
        return None
    if candidates_raw is None:
        candidates_raw = data.get("candidates")
    if candidates_raw is None:
        candidates_raw = data.get("windows")
    details: dict[str, Any] = {}
    candidates = _clean_candidates(candidates_raw)
    if candidates:
        details["candidates"] = candidates
    return TargetError(code, _typed_message(code), details)


def _typed_error_from_stdout(text: Any) -> TargetError | None:
    if not isinstance(text, str) or not text.strip():
        return None
    try:
        data = json.loads(text)
    except ValueError:
        return None
    if isinstance(data, dict):
        return _extract_typed_error(data)
    return None


def _typed_error_from_stderr(text: Any) -> TargetError | None:
    if not isinstance(text, str) or not text.strip():
        return None
    try:
        data: Any = json.loads(text)
    except ValueError:
        data = None
    if isinstance(data, dict):
        typed = _extract_typed_error(data)
        if typed is not None:
            return typed
    match = _CODE_SCAN_RE.search(text)
    if match is None:
        return None
    code = match.group(1)
    details: dict[str, Any] = {}
    if isinstance(data, dict):
        candidates = _clean_candidates(data.get("candidates"))
        if candidates:
            details["candidates"] = candidates
    return TargetError(code, _typed_message(code), details)


def parse_desktop_snapshot(
    payload: Any, snapshot_id: str | None = None, *, max_nodes: int = DEFAULT_MAX_NODES
) -> dict[str, Any]:
    """Pure-Python agent-desktop reducer into ``target-snapshot/1``."""
    if isinstance(payload, str):
        try:
            payload = json.loads(payload)
        except ValueError:
            raise TargetError(
                "INVALID_ARGS", "desktop snapshot payload is not valid JSON"
            ) from None

    meta: dict[str, Any] = payload if isinstance(payload, dict) else {}
    node_source: Any = payload
    if isinstance(payload, dict) and "nodes" not in payload:
        window_raw: Any = None
        if isinstance(payload.get("windows"), list):
            window_raw = payload.get("windows")
        elif isinstance(payload.get("candidates"), list):
            window_raw = payload.get("candidates")
        if window_raw is not None:
            candidates = _clean_candidates(window_raw)
            if len(candidates) >= 2:
                raise TargetError(
                    "AMBIGUOUS_TARGET",
                    "multiple windows match; select one explicitly",
                    {"candidates": candidates},
                )
            if len(window_raw) == 1 and isinstance(window_raw[0], dict):
                node_source = window_raw[0]

    if isinstance(node_source, dict):
        if isinstance(node_source.get("nodes"), list):
            roots: list[Any] = node_source["nodes"]
        else:
            roots = [node_source]
    elif isinstance(node_source, list):
        roots = node_source
    else:
        raise TargetError("INVALID_ARGS", "desktop payload must be a list or object")

    def _meta(key: str) -> Any:
        if isinstance(meta, dict) and meta.get(key) is not None:
            return meta.get(key)
        if isinstance(node_source, dict) and node_source.get(key) is not None:
            return node_source.get(key)
        return None

    sid: str | None = None
    if isinstance(snapshot_id, str) and snapshot_id.strip():
        sid = snapshot_id.strip()
    if sid is None:
        fixture_sid = _meta("snapshot_id")
        if isinstance(fixture_sid, str) and fixture_sid.strip():
            sid = fixture_sid.strip()
    if sid is None:
        sid = new_snapshot_id()

    declared_truncated = False
    raw_truncated = _meta("truncated")
    raw_complete = _meta("complete")
    if isinstance(raw_truncated, bool) and raw_truncated:
        declared_truncated = True
    if isinstance(raw_complete, bool) and raw_complete is False:
        declared_truncated = True

    nodes: list[dict[str, Any]] = []
    state = {"cut": False}
    old_refs: dict[str, str] = {}
    pending_parents: list[tuple[dict[str, Any], str]] = []

    def walk(raw: Any, depth: int, parent_ref: str | None) -> None:
        if state["cut"] or not isinstance(raw, dict):
            return
        if len(nodes) >= max_nodes:
            state["cut"] = True
            return
        index = len(nodes) + 1
        ref = make_ref(sid, index)
        raw_ref = raw.get("ref")
        if isinstance(raw_ref, str) and raw_ref and raw_ref not in old_refs:
            old_refs[raw_ref] = ref

        role_raw = raw.get("role")
        if role_raw is None:
            role_raw = raw.get("type")
        if role_raw is None:
            role_raw = raw.get("class")
        role_clean = clean_scalar(_scalar_text(role_raw)) if role_raw is not None else ""
        role = role_clean if isinstance(role_clean, str) and role_clean.strip() else "node"

        name_raw = raw.get("name")
        if name_raw is None:
            name_raw = raw.get("title")
        if name_raw is None:
            name_raw = raw.get("label")
        value_raw = raw.get("value")
        if value_raw is None:
            value_raw = raw.get("text")

        raw_depth = raw.get("depth")
        node_depth = depth
        if isinstance(raw_depth, int) and not isinstance(raw_depth, bool) and raw_depth >= 0:
            node_depth = raw_depth

        node: dict[str, Any] = {
            "ref": ref,
            "role": role.strip(),
            "name": _scalar_text(name_raw),
            "value": _scalar_text(value_raw),
            "depth": node_depth,
            "parent_ref": parent_ref,
            "enabled": raw.get("enabled") is not False,
            "clickable": raw.get("clickable") is True,
            "bounds_px": _frame_of(raw),
        }
        nodes.append(node)
        raw_parent = raw.get("parent_ref")
        if parent_ref is None and isinstance(raw_parent, str) and raw_parent:
            pending_parents.append((node, raw_parent))
        for key in ("children", "nodes"):
            kids = raw.get(key)
            if isinstance(kids, list):
                for child in kids:
                    if isinstance(child, dict):
                        walk(child, node_depth + 1, ref)
                break

    for root in roots:
        if state["cut"]:
            break
        walk(root, 0, None)

    for node, raw_parent in pending_parents:
        mapped = old_refs.get(raw_parent)
        if mapped is not None and mapped != node["ref"]:
            node["parent_ref"] = mapped

    truncated = True if state["cut"] else declared_truncated
    return build_envelope(
        nodes,
        snapshot_id=sid,
        target_kind="desktop",
        truncated=truncated,
        app_ref=_meta("app_ref"),
        device_ref=_meta("device_ref"),
    )


class _StreamCollector:
    """Bounded read state for one child pipe."""

    def __init__(self) -> None:
        self.chunks: list[bytes] = []
        self.total = 0
        self.exceeded = False
        self.error: Exception | None = None


def _drain_stream(stream: Any, cap: int, collector: _StreamCollector, stop: Any) -> None:
    try:
        while not stop.is_set():
            chunk = stream.read(65536)
            if not chunk:
                break
            if isinstance(chunk, str):
                chunk = chunk.encode("utf-8")
            collector.total += len(chunk)
            if collector.total > cap:
                collector.exceeded = True
                break
            collector.chunks.append(chunk)
    except Exception as exc:  # pragma: no cover - stream double failure
        collector.error = exc


def _kill_child(proc: Any) -> None:
    try:
        proc.terminate()
    except Exception:
        pass
    try:
        proc.kill()
    except Exception:
        pass
    try:
        proc.wait(timeout=1)
    except Exception:
        pass


def _run_allowlisted(argv: list[str]) -> str:
    """Run one allowlisted argv once, draining both pipes under one deadline."""
    if not isinstance(argv, list) or not argv or not all(isinstance(p, str) for p in argv):
        raise TargetError("INVALID_ARGS", "command must be an argv string list")
    try:
        proc = subprocess.Popen(
            argv,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            shell=False,
        )
    except subprocess.TimeoutExpired:
        raise TargetError("TARGET_ERROR", "agent-desktop command timed out") from None
    except (FileNotFoundError, PermissionError, NotADirectoryError) as exc:
        raise TargetError("TOOL_UNAVAILABLE", mask(str(exc))) from None
    except (OSError, subprocess.SubprocessError) as exc:
        raise TargetError("TARGET_ERROR", mask(str(exc))) from None
    deadline = time.monotonic() + _CMD_TIMEOUT_SECONDS
    out = _StreamCollector()
    err = _StreamCollector()
    stop = threading.Event()
    readers = [
        threading.Thread(
            target=_drain_stream,
            args=(proc.stdout, MAX_TOOL_OUTPUT_BYTES, out, stop),
            daemon=True,
        ),
        threading.Thread(
            target=_drain_stream,
            args=(proc.stderr, MAX_TOOL_OUTPUT_BYTES, err, stop),
            daemon=True,
        ),
    ]
    for reader in readers:
        reader.start()
    timed_out = False
    while True:
        if out.exceeded or err.exceeded:
            break
        if not any(reader.is_alive() for reader in readers):
            break
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            timed_out = True
            break
        readers[0].join(timeout=min(0.02, remaining))
    stop.set()
    if out.exceeded or err.exceeded:
        _kill_child(proc)
        raise TargetError(
            "TARGET_ERROR", "agent-desktop output exceeded the pre-parse size cap"
        ) from None
    if timed_out:
        _kill_child(proc)
        raise TargetError("TARGET_ERROR", "agent-desktop command timed out") from None
    for reader in readers:
        reader.join(timeout=0.2)
    if out.error is not None or err.error is not None:
        _kill_child(proc)
        raise TargetError("TARGET_ERROR", "agent-desktop stream read failed") from None
    remaining = max(0.0, deadline - time.monotonic())
    try:
        returncode = proc.wait(timeout=remaining)
    except subprocess.TimeoutExpired:
        _kill_child(proc)
        raise TargetError("TARGET_ERROR", "agent-desktop command timed out") from None
    if returncode is not None and returncode != 0:
        raw_err = b"".join(err.chunks).decode("utf-8", "replace").strip()
        typed = _typed_error_from_stderr(raw_err)
        if typed is not None:
            raise typed
        masked = mask(raw_err)[:500]
        raise TargetError(
            "TARGET_ERROR",
            f"agent-desktop exited {returncode}: {masked}",
            {"stderr": masked},
        )
    return b"".join(out.chunks).decode("utf-8", "replace")


class DesktopTargetAdapter:
    """Snapshot/act adapter over one desktop app, opt-in gated."""

    target_kind = "desktop"

    def __init__(self, *, max_nodes: int = DEFAULT_MAX_NODES) -> None:
        self._max_nodes = max_nodes
        self._snapshots: dict[str, dict[str, Any]] = {}

    @staticmethod
    def _resolve_tool(tool_probe: Any, *, fixture: bool) -> str | None:
        if tool_probe is not None:
            found = tool_probe(_TOOL_NAME)
            resolved = _usable_executable(found)
            if resolved is None:
                raise TargetError("TOOL_UNAVAILABLE", f"{_TOOL_NAME} is not installed")
            return resolved
        if fixture:
            return None
        found = shutil.which(_TOOL_NAME)
        resolved = _usable_executable(found)
        if resolved is None:
            raise TargetError("TOOL_UNAVAILABLE", f"{_TOOL_NAME} is not installed")
        return resolved

    def snapshot(
        self,
        profile: dict[str, Any],
        *,
        fixture_json: Any = None,
        enabled: Any = None,
        tool_probe: Any = None,
    ) -> dict[str, Any]:
        if enabled is not True:
            _LOG.warning("desktop snapshot rejected code=TARGET_DISABLED")
            raise TargetError("TARGET_DISABLED", "desktop target requires explicit opt-in")
        config = profile.get("config") if isinstance(profile, dict) else None
        if not isinstance(config, dict):
            config = {}
        fixture = fixture_json is not None
        try:
            tool_path = self._resolve_tool(tool_probe, fixture=fixture)
            if fixture:
                envelope = parse_desktop_snapshot(
                    fixture_json, max_nodes=self._max_nodes
                )
            else:
                tool = tool_path or _usable_executable(shutil.which(_TOOL_NAME))
                if not tool:
                    raise TargetError("TOOL_UNAVAILABLE", f"{_TOOL_NAME} is not installed")
                snapshot_id = new_snapshot_id()
                stdout = _run_allowlisted([tool, "snapshot"])
                typed = _typed_error_from_stdout(stdout)
                if typed is not None:
                    raise typed
                envelope = parse_desktop_snapshot(
                    stdout, snapshot_id=snapshot_id, max_nodes=self._max_nodes
                )
        except TargetError as exc:
            _LOG.warning("desktop snapshot failed code=%s", exc.code)
            raise
        for key in ("app_ref", "device_ref"):
            value = config.get(key)
            if isinstance(value, str) and value.strip():
                envelope[key] = clean_scalar(value)
        snapshot_id = envelope["snapshot_id"]
        self._snapshots[snapshot_id] = {
            "env": envelope,
            "enabled": True,
            "tool_path": tool_path,
            "app_ref": envelope.get("app_ref"),
            "device_ref": envelope.get("device_ref"),
        }
        _LOG.info(
            "desktop snapshot snapshot_id=%s node_count=%d truncated=%s complete=%s",
            snapshot_id,
            len(envelope.get("nodes", [])),
            envelope.get("truncated"),
            envelope.get("complete"),
        )
        return envelope

    def act(self, snapshot_id: Any, ref: Any, action: Any) -> dict[str, Any]:
        try:
            return self._act(snapshot_id, ref, action)
        except TargetError as exc:
            _LOG.warning(
                "desktop act failed snapshot_id=%s code=%s",
                snapshot_id if isinstance(snapshot_id, str) else None,
                exc.code,
            )
            raise

    def _act(self, snapshot_id: Any, ref: Any, action: Any) -> dict[str, Any]:
        ref_sid: str | None = None
        if ref is not None:
            ref_sid, _index = parse_ref(ref)
        if not isinstance(action, dict):
            raise TargetError("INVALID_ARGS", "action must be an object")
        action_type = action.get("type")
        if action_type not in _ACTIONS:
            raise TargetError("INVALID_ARGS", f"unsupported action type {action_type!r}")
        if not isinstance(snapshot_id, str):
            raise TargetError("STALE_REF", "snapshot_id must be a string")
        entry = self._snapshots.get(snapshot_id)
        if entry is None:
            raise TargetError("STALE_REF", "snapshot is unknown or has been replaced")
        if ref_sid is not None and ref_sid != snapshot_id:
            raise TargetError("STALE_REF", "ref belongs to another snapshot")
        if action_type in ("tap", "type") and ref is None:
            raise TargetError("INVALID_ARGS", f"{action_type} requires a ref")
        if entry.get("enabled") is not True:
            raise TargetError("TARGET_DISABLED", "desktop target is not enabled")

        if ref is not None:
            node = next(
                (n for n in entry["env"].get("nodes", []) if n.get("ref") == ref), None
            )
            if node is None:
                raise TargetError("STALE_REF", f"ref {ref!r} is not in this snapshot")
        else:
            node = None

        argv_tail: list[str]
        if action_type == "tap":
            argv_tail = ["tap", "--snapshot", snapshot_id, "--ref", str(ref)]
        elif action_type == "type":
            text = action.get("text")
            if not isinstance(text, str) or _has_shell_meta(text):
                raise TargetError("INVALID_ARGS", "text contains shell metacharacters")
            argv_tail = [
                "type",
                "--snapshot",
                snapshot_id,
                "--ref",
                str(ref),
                "--text",
                text,
            ]
        elif action_type == "key":
            key = action.get("key")
            if not isinstance(key, str) or not _KEY_RE.match(key):
                raise TargetError("INVALID_ARGS", "invalid key")
            argv_tail = ["key", "--snapshot", snapshot_id, "--key", key]
            if ref is not None:
                argv_tail.extend(["--ref", str(ref)])
        else:  # launch
            app_ref = action.get("app_ref")
            if not isinstance(app_ref, str) or not _APP_REF_RE.match(app_ref):
                raise TargetError("INVALID_ARGS", "invalid app_ref")
            argv_tail = ["launch", "--app", app_ref]

        tool = _usable_executable(entry.get("tool_path") or shutil.which(_TOOL_NAME))
        if tool is None:
            raise TargetError("TOOL_UNAVAILABLE", f"{_TOOL_NAME} is not installed")
        argv = [tool, *argv_tail]

        stdout = _run_allowlisted(argv)
        typed = _typed_error_from_stdout(stdout)
        if typed is not None:
            raise typed
        result = mask_value(
            {
                "ok": True,
                "action": action_type,
                "ref": ref if ref is not None else None,
                "snapshot_id": snapshot_id,
            }
        )
        _LOG.info("desktop act snapshot_id=%s action=%s", snapshot_id, action_type)
        return result


# -- M-022 / F-123: accessibility scan -> SiteModel -> TestSuite ---------------

DEFAULT_MAX_STATES = 15
DEFAULT_MAX_DEPTH = 2
DEFAULT_MAX_ERRORS = 3
SUITE_NAME_PREFIX = "desktop-scan:"
TAP_ROLES = frozenset({"button", "link", "checkbox", "radio"})
_ROLE_ALIASES = {
    "text_field": "textbox",
    "textfield": "textbox",
    "text_area": "textbox",
    "textarea": "textbox",
    "check_box": "checkbox",
    "radio_button": "radio",
}
_TRUNCATION = frozenset(
    {
        "max_states",
        "max_depth",
        "tree_truncated",
        "no_app_ref",
        "max_errors",
        "navigation_error",
    }
)


@dataclass(frozen=True)
class DesktopScanResult:
    """Summary of one desktop accessibility scan."""

    site_hash: str
    page_count: int
    element_count: int
    flow_count: int
    edge_count: int
    case_count: int
    suite_id: str | None
    truncated_reason: str | None
    error_count: int
    error_code: str | None = None
    vision_assist: dict[str, Any] | None = None


def _norm_role(role: Any) -> str:
    text = str(role or "").strip().lower()
    return _ROLE_ALIASES.get(text, text)


def _scan_content_hash(nodes: list[dict[str, Any]]) -> str:
    """sha256 over the ref/snapshot-free a11y content of one state."""
    from app.generator.canonical import canonical_json, sha256_hex

    position_by_ref = {node.get("ref"): pos for pos, node in enumerate(nodes)}
    rows = [
        [
            str(node.get("role") or ""),
            str(node.get("name") or ""),
            str(node.get("value") or ""),
            int(node.get("depth") or 0),
            bool(node.get("enabled") is True),
            bool(node.get("clickable") is True),
            position_by_ref.get(node.get("parent_ref")),
        ]
        for node in nodes
    ]
    return sha256_hex(canonical_json(rows))


def _scan_page_title(nodes: list[dict[str, Any]], app_ref: str | None) -> str:
    for node in nodes:
        if str(node.get("role") or "").strip().lower() != "window":
            continue
        name = str(node.get("name") or "").strip()
        if name:
            return name
    return app_ref or "desktop"


def _scan_tap_candidates(nodes: list[dict[str, Any]]) -> list[dict[str, str]]:
    """Enabled, named nodes whose normalised role is safe to tap (never inputs)."""
    out: list[dict[str, str]] = []
    for node in nodes:
        if node.get("enabled") is not True:
            continue
        role = _norm_role(node.get("role"))
        name = str(node.get("name") or "").strip()
        if role not in TAP_ROLES or not name:
            continue
        out.append({"ref": str(node.get("ref") or ""), "role": role, "name": name})
    return out


def _scan_element_nodes(nodes: list[dict[str, Any]]) -> list[dict[str, Any]]:
    from app.explorer.element_model import INTERACTIVE_ROLES

    out: list[dict[str, Any]] = []
    for node in nodes:
        if node.get("enabled") is not True:
            continue
        role = _norm_role(node.get("role"))
        name = str(node.get("name") or "").strip()
        if role not in INTERACTIVE_ROLES or not name:
            continue
        out.append(
            {"ref": node.get("ref"), "role": role, "name": name, "enabled": True}
        )
    return out


def _resolve_scan_app_ref(config: dict[str, Any], env: dict[str, Any]) -> str | None:
    raw = config.get("app_ref")
    if not (isinstance(raw, str) and raw.strip()):
        raw = env.get("app_ref")
    if not isinstance(raw, str) or not raw.strip():
        return None
    candidate = raw.strip()
    return candidate if _APP_REF_RE.match(candidate) else None


def _scan_mask_env(env: Any) -> Any:
    """Snapshot copy with node text masked before it enters the SiteModel.

    The adapter sanitizes real envelopes, but the scan seam also accepts any
    ``TargetCore`` snapshot; masking node ``name``/``value`` here keeps raw
    secrets/PII out of persisted pages, elements, flows, suites and artifacts.
    """
    from app.vision.redact import mask_vision_text

    if not isinstance(env, dict):
        return env
    nodes = env.get("nodes")
    if not isinstance(nodes, list):
        return env
    masked_nodes: list[Any] = []
    for node in nodes:
        if not isinstance(node, dict):
            masked_nodes.append(node)
            continue
        copy = dict(node)
        if "name" in copy:
            copy["name"] = mask_vision_text(str(copy.get("name") or ""))
        if "value" in copy:
            copy["value"] = mask_vision_text(str(copy.get("value") or ""))
        masked_nodes.append(copy)
    return {**env, "nodes": masked_nodes}


def scan_desktop_app(
    conn: sqlite3.Connection | None = None,
    project_id: str = "",
    profile_id: str = "",
    *,
    core: Any = None,
    repository: Any = None,
    settings: Any = None,
    enabled_reader: Callable[[str], bool] | None = None,
    artifact_root: Any = None,
    max_states: int = DEFAULT_MAX_STATES,
    max_depth: int = DEFAULT_MAX_DEPTH,
    max_errors: int = DEFAULT_MAX_ERRORS,
    vision_assist: Any = None,
) -> DesktopScanResult:
    """Crawl a desktop app via its a11y tree into SiteModel + TestSuite.

    The opt-in gate is re-read at call time (fail-closed) before any profile
    read, snapshot, spawn or DB write. The crawl is a bounded BFS over states
    keyed by ref-free content hash, tapping only action roles through the
    project-scoped ``TargetCore`` seam.

    ``vision_assist`` (F-124) is the optional scan-assist seam: an object with
    ``.assist(request)`` or a callable. It is called once per state that has
    an unnamed interactive node and its accepted elements are appended after
    that page's a11y elements; a disabled/failing assist leaves the a11y scan
    and its SiteModel unchanged.
    """
    from app.targets.core import is_targets_enabled

    if enabled_reader is not None:
        enabled = bool(enabled_reader(project_id))
    else:
        enabled = is_targets_enabled(settings, project_id)
    if not enabled:
        _LOG.warning("desktop scan disabled profile_id=%s", profile_id)
        raise TargetError(
            "TARGET_DISABLED",
            "targets.enabled is false for this project (opt-in required)",
        )

    for label, value, minimum in (
        ("max_states", max_states, 1),
        ("max_depth", max_depth, 0),
        ("max_errors", max_errors, 0),
    ):
        if isinstance(value, bool) or not isinstance(value, int) or value < minimum:
            raise TargetError("INVALID_ARGS", f"{label} must be an integer >= {minimum}")
    if not isinstance(project_id, str) or not project_id.strip():
        raise TargetError("INVALID_ARGS", "project_id is required")
    if not isinstance(profile_id, str) or not profile_id.strip():
        raise TargetError("INVALID_ARGS", "profile_id is required")

    repo_owned = False
    repo = repository
    if conn is None and repo is not None:
        conn = getattr(repo, "connection", None)
    if conn is None:
        raise TargetError("INVALID_ARGS", "a database connection or repository is required")
    if repo is None:
        from app.repository.repository import Repository

        repo = Repository(conn)
        repo_owned = True
    try:
        return _scan_desktop_app(
            conn,
            repo,
            project_id,
            profile_id,
            core=core,
            settings=settings,
            enabled_reader=enabled_reader,
            artifact_root=artifact_root,
            max_states=max_states,
            max_depth=max_depth,
            max_errors=max_errors,
            vision_assist=vision_assist,
        )
    finally:
        if repo_owned:
            try:
                repo.close()
            except Exception:  # pragma: no cover - queue close is best effort
                pass


def _scan_desktop_app(
    conn: sqlite3.Connection,
    repo: Any,
    project_id: str,
    profile_id: str,
    *,
    core: Any,
    settings: Any,
    enabled_reader: Callable[[str], bool] | None,
    artifact_root: Any,
    max_states: int,
    max_depth: int,
    max_errors: int,
    vision_assist: Any = None,
) -> DesktopScanResult:
    from app.explorer.element_model import build_element_model
    from app.explorer.flow_graph import build_flow_graph
    from app.explorer.store import SiteModelStore
    from app.generator import generate_all, persist_case_set
    from app.generator.canonical import artifact_root as canonical_artifact_root
    from app.generator.canonical import canonical_json, sha256_hex
    from app.targets import store as target_store
    from app.targets.core import TargetCore

    profile = target_store.get_profile(conn, project_id, profile_id)
    if profile is None:
        raise TargetError("NOT_FOUND", f"unknown profile {profile_id!r}")
    if profile.get("kind") != "desktop":
        raise TargetError("INVALID_ARGS", f"profile {profile_id!r} is not a desktop target")
    raw_config = profile.get("config")
    config: dict[str, Any] = raw_config if isinstance(raw_config, dict) else {}

    core_obj = core or TargetCore(
        conn, settings=settings, enabled_reader=enabled_reader
    )

    try:
        entry_env = _scan_mask_env(core_obj.snapshot(project_id, profile_id=profile_id))
    except TargetError as exc:
        _LOG.warning("desktop scan entry snapshot failed code=%s", exc.code)
        raise

    app_ref = _resolve_scan_app_ref(config, entry_env)
    entry_hash = _scan_content_hash(entry_env.get("nodes") or [])
    entry_url = f"desktop://{profile_id}/{entry_hash}"
    entry_page: dict[str, Any] = {
        "url": entry_url,
        "canonical_url": entry_url,
        "title": _scan_page_title(entry_env.get("nodes") or [], app_ref),
        "depth": 0,
        "state": "ok",
        "content_hash": entry_hash,
        "duplicate_of": None,
        "parent_url": None,
        "truncated_reason": "tree_truncated" if entry_env.get("truncated") else None,
    }
    pages: list[dict[str, Any]] = [{"page": entry_page, "env": entry_env, "hops": ()}]
    by_hash: dict[str, dict[str, Any]] = {entry_hash: entry_page}
    transitions: list[dict[str, Any]] = []
    seen_edges: set[tuple[str, str, str, str]] = set()

    stop_reason: str | None = None
    error_count = 0
    error_code: str | None = None
    fatal_code: str | None = None
    current_url: str | None = entry_url
    current_env = entry_env

    def _snapshot() -> dict[str, Any]:
        return _scan_mask_env(core_obj.snapshot(project_id, profile_id=profile_id))

    def _locate_ref(env: dict[str, Any], role: str, name: str) -> str | None:
        for node in env.get("nodes") or []:
            if node.get("enabled") is not True:
                continue
            if _norm_role(node.get("role")) != role:
                continue
            if str(node.get("name") or "").strip() != name:
                continue
            return str(node.get("ref") or "") or None
        return None

    def _relocate(
        hops: tuple[tuple[str, str], ...], target_hash: str
    ) -> dict[str, Any] | None:
        nonlocal fatal_code, error_code, stop_expansion
        nodes = current_env.get("nodes") or []
        if not nodes:
            return None
        core_obj.act(
            current_env["snapshot_id"],
            nodes[0]["ref"],
            {"type": "launch", "app_ref": app_ref},
            project_id=project_id,
        )
        # A snapshot loss during relocation is a tool/state failure, not a
        # budgeted act error: stop the crawl and return the partial summary
        # unsaved, same classification as the main-loop snapshot catch.
        try:
            env = _snapshot()
        except TargetError as exc:
            if exc.code == "TARGET_DISABLED":
                raise
            fatal_code = exc.code
            error_code = exc.code
            stop_expansion = True
            return None
        if _scan_content_hash(env.get("nodes") or []) != entry_hash:
            return None
        for role, name in hops:
            ref = _locate_ref(env, role, name)
            if ref is None:
                return None
            core_obj.act(env["snapshot_id"], ref, {"type": "tap"}, project_id=project_id)
            try:
                env = _snapshot()
            except TargetError as exc:
                if exc.code == "TARGET_DISABLED":
                    raise
                fatal_code = exc.code
                error_code = exc.code
                stop_expansion = True
                return None
        if _scan_content_hash(env.get("nodes") or []) != target_hash:
            return None
        return env

    queue_index = 0
    stop_expansion = False
    while queue_index < len(pages) and not stop_expansion:
        entry = pages[queue_index]
        queue_index += 1
        page = entry["page"]
        env = entry["env"]
        candidates = _scan_tap_candidates(env.get("nodes") or [])
        if app_ref is None:
            stop_reason = stop_reason or "no_app_ref"
            break
        if not candidates:
            continue
        if page["depth"] >= max_depth:
            stop_reason = stop_reason or "max_depth"
            continue
        for candidate in candidates:
            if len(pages) >= max_states:
                stop_reason = stop_reason or "max_states"
                stop_expansion = True
                break
            if current_url != page["url"]:
                try:
                    moved = _relocate(entry["hops"], page["content_hash"])
                except TargetError as exc:
                    if exc.code == "TARGET_DISABLED":
                        raise
                    if exc.code == "TOOL_UNAVAILABLE":
                        fatal_code = exc.code
                        error_code = exc.code
                        stop_expansion = True
                        break
                    error_count += 1
                    error_code = exc.code
                    if error_count >= max_errors:
                        stop_reason = stop_reason or "max_errors"
                        stop_expansion = True
                        break
                    stop_reason = stop_reason or "navigation_error"
                    break
                if moved is None:
                    stop_expansion = True
                    if fatal_code is None:
                        stop_reason = stop_reason or "navigation_error"
                    break
                current_env = moved
                current_url = page["url"]
            if current_env.get("snapshot_id") == env.get("snapshot_id"):
                tap_ref = candidate["ref"]
            else:
                # A ref is bound to the snapshot it came from: on a relocated
                # state, find the same (role, name) node in the fresh snapshot.
                tap_ref = _locate_ref(current_env, candidate["role"], candidate["name"])
            if not tap_ref:
                error_count += 1
                error_code = "STALE_REF"
                current_url = None
                if error_count >= max_errors:
                    stop_reason = stop_reason or "max_errors"
                    stop_expansion = True
                    break
                continue
            try:
                core_obj.act(
                    current_env["snapshot_id"],
                    tap_ref,
                    {"type": "tap"},
                    project_id=project_id,
                )
            except TargetError as exc:
                if exc.code == "TARGET_DISABLED":
                    raise
                if exc.code == "TOOL_UNAVAILABLE":
                    fatal_code = exc.code
                    error_code = exc.code
                    stop_expansion = True
                    break
                error_count += 1
                error_code = exc.code
                current_url = None
                if error_count >= max_errors:
                    stop_reason = stop_reason or "max_errors"
                    stop_expansion = True
                    break
                continue
            try:
                nxt_env = _snapshot()
            except TargetError as exc:
                if exc.code == "TARGET_DISABLED":
                    raise
                fatal_code = exc.code
                error_code = exc.code
                stop_expansion = True
                break
            nxt_hash = _scan_content_hash(nxt_env.get("nodes") or [])
            nxt_url = f"desktop://{profile_id}/{nxt_hash}"
            edge_key = (page["url"], nxt_url, candidate["role"], candidate["name"])
            if edge_key not in seen_edges:
                seen_edges.add(edge_key)
                transitions.append(
                    {
                        "from_url": page["url"],
                        "to_url": nxt_url,
                        "role": candidate["role"],
                        "name": candidate["name"],
                    }
                )
            current_env = nxt_env
            current_url = nxt_url
            if nxt_hash not in by_hash:
                new_page: dict[str, Any] = {
                    "url": nxt_url,
                    "canonical_url": nxt_url,
                    "title": _scan_page_title(nxt_env.get("nodes") or [], app_ref),
                    "depth": page["depth"] + 1,
                    "state": "ok",
                    "content_hash": nxt_hash,
                    "duplicate_of": None,
                    "parent_url": page["url"],
                    "truncated_reason": (
                        "tree_truncated" if nxt_env.get("truncated") else None
                    ),
                }
                by_hash[nxt_hash] = new_page
                hops = entry["hops"] + ((candidate["role"], candidate["name"]),)
                pages.append({"page": new_page, "env": nxt_env, "hops": hops})

    model_pages = [dict(entry["page"]) for entry in pages]
    elements: list[dict[str, Any]] = []
    from app.vision.scan_assist import (
        NOT_APPLICABLE,
        ScanAssistRequest,
        VisionScanAssist,
        assist_scan_state,
        has_unnamed_interactive_node,
        new_scan_run_id,
    )

    assist_obj = (
        vision_assist
        if vision_assist is not None
        else VisionScanAssist(connection=conn, settings_store=settings)
    )
    scan_run_id = new_scan_run_id(profile_id)
    assist_aggregate: dict[str, Any] | None = None
    for model_page, entry in zip(model_pages, pages):
        page = model_page
        env = entry["env"]
        nodes = _scan_element_nodes(env.get("nodes") or [])
        page_elements: list[dict[str, Any]] = []
        a11y_elements: tuple[dict[str, Any], ...] = ()
        if nodes:
            built = build_element_model(page["url"], nodes, {})
            a11y_elements = tuple(built.elements)
            page_elements.extend(a11y_elements)
        if has_unnamed_interactive_node(env):
            outcome_result: Any = None
            try:
                outcome_result = assist_scan_state(
                    assist_obj,
                    ScanAssistRequest(
                        project_id=project_id,
                        run_id=scan_run_id,
                        case_id=page["url"],
                        page_url=page["url"],
                        envelope=env,
                        a11y_elements=a11y_elements,
                        step_no=1,
                    ),
                )
            except Exception:
                _LOG.warning(
                    "desktop scan vision assist failed page_url=%s", page["url"]
                )
                outcome_result = None
            outcome_name = str(getattr(outcome_result, "outcome", "") or "")
            if outcome_result is not None and outcome_name and outcome_name != NOT_APPLICABLE:
                summary = dict(getattr(outcome_result, "summary", None) or {})
                for element in getattr(outcome_result, "elements", ()) or ():
                    page_elements.append(
                        element.as_element()
                        if hasattr(element, "as_element")
                        else dict(element)
                    )
                if assist_aggregate is None:
                    assist_aggregate = {
                        "run_id": scan_run_id,
                        "proposed": 0,
                        "accepted": 0,
                        "rejected": 0,
                        "calls": 0,
                        "outcomes": {},
                    }
                assist_aggregate["proposed"] += int(summary.get("proposed") or 0)
                assist_aggregate["accepted"] += int(summary.get("accepted") or 0)
                assist_aggregate["rejected"] += int(summary.get("rejected") or 0)
                assist_aggregate["calls"] += int(summary.get("calls") or 0)
                assist_aggregate["outcomes"][page["url"]] = outcome_name
                page["vision_assist"] = summary
        elements.extend(page_elements)

    flow_specs: list[dict[str, Any]] = []
    goal_by_flow: dict[str, str] = {}
    for index, page in enumerate(model_pages[1:], start=1):
        name = f"flow-{index:02d}-{page['content_hash'][:12]}"
        flow_specs.append({"name": name, "entry_url": entry_url, "goal_url": page["url"]})
        goal_by_flow[name] = page["url"]
    edge_elements = [
        {
            "element_id": f"{tr['from_url']}|{tr['role']}|{tr['name']}",
            "from_url": tr["from_url"],
            "to_url": tr["to_url"],
        }
        for tr in transitions
    ]
    graph = build_flow_graph(
        model_pages, edge_elements, flow_specs, entry_url=entry_url
    )
    flows = [{"name": flow["name"], "entry_url": entry_url} for flow in graph.flows]
    goal_to_flow = {
        goal_by_flow[flow["name"]]: flow["name"]
        for flow in graph.flows
        if flow["name"] in goal_by_flow
    }
    flow_edges: list[dict[str, Any]] = []
    if flows:
        default_flow = flows[0]["name"]
        for tr in transitions:
            flow_name = (
                goal_to_flow.get(tr["to_url"])
                or goal_to_flow.get(tr["from_url"])
                or default_flow
            )
            flow_edges.append(
                {
                    "flow_name": flow_name,
                    "from_url": tr["from_url"],
                    "to_url": tr["to_url"],
                    "trigger": {
                        "page_url": tr["from_url"],
                        "role": tr["role"],
                        "name": tr["name"],
                    },
                }
            )

    site_hash = sha256_hex(
        canonical_json(
            {
                "project_id": project_id,
                "entry_url": entry_url,
                "pages": [
                    [
                        page["url"],
                        page["title"],
                        page["depth"],
                        page["state"],
                        page["content_hash"],
                        page["parent_url"],
                        page["truncated_reason"],
                    ]
                    for page in model_pages
                ],
                "elements": [
                    [
                        el.get("page_url"),
                        el.get("ordinal"),
                        el.get("role"),
                        el.get("name"),
                        el.get("locators"),
                        bool(el.get("stable")),
                        bool(el.get("ambiguous")),
                        bool(el.get("review_flag")),
                    ]
                    for el in elements
                ],
                "flows": flows,
                "flow_edges": flow_edges,
            }
        )
    )
    if fatal_code is not None:
        # A mid-scan snapshot/tool loss stops the crawl: keep truncated_reason
        # inside the closed AC-16 enum (_TRUNCATION) and let error_code carry
        # the typed stop cause (TARGET_ERROR/TOOL_UNAVAILABLE/...).
        truncated_reason: str | None = "navigation_error"
    elif stop_reason is not None:
        truncated_reason = (
            stop_reason if stop_reason in _TRUNCATION else "navigation_error"
        )
    elif any(p["truncated_reason"] == "tree_truncated" for p in model_pages):
        truncated_reason = "tree_truncated"
    else:
        truncated_reason = None

    model = {
        "project_id": project_id,
        "entry_url": entry_url,
        "site_hash": site_hash,
        "pages": model_pages,
        "elements": elements,
        "flows": flows,
        "flow_edges": flow_edges,
        "api_ops": [],
    }

    _LOG.info(
        "desktop scan project_id=%s profile_id=%s pages=%d elements=%d flows=%d"
        " truncated_reason=%s",
        project_id,
        profile_id,
        len(model_pages),
        len(elements),
        len(flows),
        truncated_reason,
    )
    if fatal_code is not None:
        # A mid-scan tool loss returns the partial summary without overwriting
        # the last complete SiteModel/suite (never a garbage row).
        _LOG.warning("desktop scan stopped code=%s", fatal_code)
        return DesktopScanResult(
            site_hash=site_hash,
            page_count=len(model_pages),
            element_count=len(elements),
            flow_count=len(flows),
            edge_count=len(flow_edges),
            case_count=0,
            suite_id=None,
            truncated_reason=truncated_reason,
            error_count=error_count,
            error_code=error_code,
            vision_assist=assist_aggregate,
        )

    project_row = repo.get_project(project_id) or {}
    root = artifact_root
    if root is None:
        workspace_path = project_row.get("workspace_path")
        if not isinstance(workspace_path, str) or not workspace_path.strip():
            raise TargetError(
                "INVALID_ARGS", "project workspace_path is required for generation"
            )
        root = canonical_artifact_root(workspace_path, project_id)

    saved_hash = SiteModelStore(conn).save(model)
    site_hash = str(saved_hash or site_hash)
    model["site_hash"] = site_hash

    gen = generate_all(model, project_id=project_id, artifact_root=root)
    persist_case_set(repo, gen.case_set)
    case_ids = [case.case_id for case in gen.case_set.cases]

    suite_id: str | None = None
    if flows and case_ids:
        suite_name = f"{SUITE_NAME_PREFIX}{profile_id}"
        description = f"Desktop accessibility scan profile {profile_id}"
        criteria = {
            "site_hash": site_hash,
            "truncated_reason": truncated_reason,
            "profile_id": profile_id,
        }
        existing = next(
            (s for s in repo.list_suites(project_id) if s.get("name") == suite_name),
            None,
        )
        if existing is None:
            suite = repo.create_suite(
                project_id=project_id,
                name=suite_name,
                description=description,
                criteria_json=criteria,
            )
            suite_id = str(suite["id"])
        else:
            suite_id = str(existing["id"])
            repo.update_suite(
                suite_id,
                project_id=project_id,
                description=description,
                criteria_json=criteria,
            )
        current_ids = [
            str(row["case_id"]) for row in repo.list_suite_cases(suite_id)
        ]
        current_set = set(current_ids)
        desired_set = set(case_ids)
        for case_id in current_ids:
            if case_id not in desired_set:
                repo.remove_suite_case(suite_id, case_id)
        for index, case_id in enumerate(case_ids):
            if case_id not in current_set:
                repo.add_suite_case(suite_id, case_id, order_no=index)
        after_ids = [
            str(row["case_id"]) for row in repo.list_suite_cases(suite_id)
        ]
        if after_ids != case_ids and set(after_ids) == desired_set:
            repo.reorder_suite_cases(suite_id, case_ids)

    _LOG.info(
        "desktop scan project_id=%s profile_id=%s pages=%d elements=%d flows=%d"
        " cases=%d truncated_reason=%s",
        project_id,
        profile_id,
        len(model_pages),
        len(elements),
        len(flows),
        len(case_ids),
        truncated_reason,
    )
    return DesktopScanResult(
        site_hash=site_hash,
        page_count=len(model_pages),
        element_count=len(elements),
        flow_count=len(flows),
        edge_count=len(flow_edges),
        case_count=len(case_ids),
        suite_id=suite_id,
        truncated_reason=truncated_reason,
        error_count=error_count,
        error_code=error_code,
        vision_assist=assist_aggregate,
    )
