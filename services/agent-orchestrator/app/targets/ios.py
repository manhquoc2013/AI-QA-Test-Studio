"""iOS Simulator adapter — axe JSON + simctl, fail typed off macOS (M-021 / F-076)."""
from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
import threading
import time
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
from app.targets.errors import TargetError

MAX_TOOL_OUTPUT_BYTES = 1024 * 1024
_CMD_TIMEOUT_SECONDS = 15
_UDID_RE = re.compile(r"^[0-9A-Fa-f-]{8,}$")
_APP_REF_RE = re.compile(r"^[A-Za-z][A-Za-z0-9_]*(\.[A-Za-z][A-Za-z0-9_]*)+$")
_TAG = re.compile(r"<[^>]*>?")
_ACTIONS = ("tap", "swipe", "launch")
_INTERACTIVE_ROLES = {"button", "textfield", "link", "switch", "cell", "imagebutton", "tab"}


def _strip_markup(value: Any) -> str:
    if value is None:
        return ""
    if not isinstance(value, str):
        value = str(value)
    return _TAG.sub("", value).strip()


def _frame_of(node: dict[str, Any]) -> list[Any]:
    frame = node.get("frame")
    if isinstance(frame, dict):
        out: list[Any] = []
        for key in ("x", "y", "width", "height"):
            value = frame.get(key, 0)
            if isinstance(value, bool) or not isinstance(value, (int, float)):
                value = 0
            if isinstance(value, float) and value.is_integer():
                value = int(value)
            out.append(value)
        return out
    if isinstance(frame, list) and len(frame) == 4:
        return [
            v if isinstance(v, (int, float)) and not isinstance(v, bool) else 0
            for v in frame
        ]
    return [0, 0, 0, 0]


def _children_of(node: dict[str, Any]) -> list[dict[str, Any]]:
    for key in ("children", "nodes"):
        children = node.get(key)
        if isinstance(children, list):
            return [child for child in children if isinstance(child, dict)]
    return []


def parse_axe_json(
    payload: Any, snapshot_id: str, *, max_nodes: int = DEFAULT_MAX_NODES
) -> dict[str, Any]:
    """Pure-Python axe ``describe-ui`` reducer (list/dict/JSON string)."""
    if isinstance(payload, str):
        try:
            payload = json.loads(payload)
        except ValueError:
            raise TargetError("INVALID_ARGS", "axe JSON payload is not valid JSON") from None
    if isinstance(payload, dict):
        roots: list[Any] = [payload]
    elif isinstance(payload, list):
        roots = payload
    else:
        raise TargetError("INVALID_ARGS", "axe payload must be a list or object")

    nodes: list[dict[str, Any]] = []
    state = {"truncated": False}

    def walk(raw: Any, depth: int, parent_ref: str | None) -> None:
        if state["truncated"] or not isinstance(raw, dict):
            return
        role = _strip_markup(raw.get("type") or raw.get("role") or "")
        name = _strip_markup(raw.get("title") if raw.get("title") is not None else raw.get("name"))
        value_raw = raw.get("value")
        if role or name or value_raw is not None:
            if len(nodes) >= max_nodes:
                state["truncated"] = True
                return
            index = len(nodes) + 1
            ref = make_ref(snapshot_id, index)
            node = {
                "ref": ref,
                "role": role or "node",
                "name": name,
                "value": clean_scalar(_strip_markup(value_raw)) if value_raw is not None else "",
                "depth": depth,
                "parent_ref": parent_ref,
                "frame": _frame_of(raw),
                "enabled": raw.get("enabled") is not False,
            }
            nodes.append(node)
            next_parent = ref
            next_depth = depth + 1
        else:
            next_parent = parent_ref
            next_depth = depth
        for child in _children_of(raw):
            walk(child, next_depth, next_parent)

    for root in roots:
        walk(root, 0, None)
    return build_envelope(
        nodes,
        snapshot_id=snapshot_id,
        target_kind="ios",
        truncated=state["truncated"],
    )


def check_touch_target_44pt(
    envelope: dict[str, Any], scale: float = 1.0
) -> list[dict[str, Any]]:
    """Pure-Python 44pt touch-target check over node frames."""
    try:
        factor = float(scale)
    except (TypeError, ValueError):
        raise TargetError("INVALID_ARGS", "scale must be a number") from None
    if factor <= 0:
        raise TargetError("INVALID_ARGS", "scale must be positive")
    floor = 44.0 * factor
    violations: list[dict[str, Any]] = []
    for node in envelope.get("nodes", []):
        role = str(node.get("role", "")).lower()
        if role and role not in _INTERACTIVE_ROLES:
            continue
        frame = node.get("frame") or [0, 0, 0, 0]
        width = float(frame[2])
        height = float(frame[3])
        if min(width, height) < floor:
            violations.append(
                {"ref": node.get("ref"), "frame": frame, "min_pt": 44.0 * factor}
            )
    return violations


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
    """Run one allowlisted argv, draining both pipes under one monotonic deadline."""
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
        raise TargetError("TARGET_ERROR", "axe/simctl command timed out") from None
    except (OSError, subprocess.SubprocessError) as exc:
        raise TargetError("TARGET_ERROR", mask(str(exc))) from None
    if not hasattr(getattr(proc, "stdout", None), "read"):
        # A non-streaming test double exposes no pipe: use the blocking stub.
        try:
            proc.wait(timeout=_CMD_TIMEOUT_SECONDS)
        except subprocess.TimeoutExpired:
            _kill_child(proc)
            raise TargetError("TARGET_ERROR", "axe/simctl command timed out") from None
        except Exception:
            pass
        try:
            done = subprocess.run(
                argv,
                capture_output=True,
                text=True,
                timeout=_CMD_TIMEOUT_SECONDS,
                shell=False,
            )
        except subprocess.TimeoutExpired:
            raise TargetError("TARGET_ERROR", "axe/simctl command timed out") from None
        except (OSError, subprocess.SubprocessError) as exc:
            raise TargetError("TARGET_ERROR", mask(str(exc))) from None
        stdout = done.stdout or ""
        stderr = done.stderr or ""
        if len(stdout) > MAX_TOOL_OUTPUT_BYTES or len(stderr) > MAX_TOOL_OUTPUT_BYTES:
            raise TargetError("TARGET_ERROR", "axe output exceeded the pre-parse size cap")
        if done.returncode != 0:
            masked = mask(stderr.strip())[:500]
            raise TargetError(
                "TARGET_ERROR",
                f"axe exited {done.returncode}: {masked}",
                {"stderr": masked},
            )
        return stdout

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
        raise TargetError("TARGET_ERROR", "axe output exceeded the pre-parse size cap") from None
    if timed_out:
        _kill_child(proc)
        raise TargetError("TARGET_ERROR", "axe/simctl command timed out") from None
    for reader in readers:
        reader.join(timeout=0.2)
    if out.error is not None or err.error is not None:
        _kill_child(proc)
        raise TargetError("TARGET_ERROR", "axe stream read failed") from None
    remaining = max(0.0, deadline - time.monotonic())
    try:
        returncode = proc.wait(timeout=remaining)
    except subprocess.TimeoutExpired:
        _kill_child(proc)
        raise TargetError("TARGET_ERROR", "axe/simctl command timed out") from None
    if returncode is not None and returncode != 0:
        masked = mask(b"".join(err.chunks).decode("utf-8", "replace").strip())[:500]
        raise TargetError(
            "TARGET_ERROR",
            f"axe exited {returncode}: {masked}",
            {"stderr": masked},
        )
    return b"".join(out.chunks).decode("utf-8", "replace")


class IosTargetAdapter:
    """Snapshot/act adapter over one iOS Simulator, opt-in + macOS gated."""

    target_kind = "ios"

    def __init__(self, *, max_nodes: int = DEFAULT_MAX_NODES) -> None:
        self._max_nodes = max_nodes
        self._snapshots: dict[str, dict[str, Any]] = {}

    @staticmethod
    def _probe_tools(tool_probe: Any, *, fixture: bool, plat: str) -> dict[str, str | None]:
        if tool_probe is not None:
            paths: dict[str, str | None] = {}
            for name in ("axe", "simctl", "xcrun"):
                found = tool_probe(name)
                if not found:
                    raise TargetError("TOOL_UNAVAILABLE", f"{name} is not available")
                paths[name] = found if isinstance(found, str) else name
            return paths
        if fixture:
            return {"axe": None, "simctl": None, "xcrun": None}
        paths = {}
        for name in ("axe", "simctl", "xcrun"):
            found = shutil.which(name)
            if not found:
                raise TargetError("TOOL_UNAVAILABLE", f"{name} is not installed")
            paths[name] = found
        return paths

    def snapshot(
        self,
        profile: dict[str, Any],
        *,
        fixture_json: Any = None,
        enabled: Any = None,
        platform: str | None = None,
        tool_probe: Any = None,
    ) -> dict[str, Any]:
        if enabled is not True:
            raise TargetError("TARGET_DISABLED", "ios target requires explicit opt-in")
        config = profile.get("config") if isinstance(profile, dict) else None
        if not isinstance(config, dict):
            config = {}
        udid = config.get("udid")
        if not isinstance(udid, str) or not _UDID_RE.match(udid):
            raise TargetError("INVALID_ARGS", "ios UDID is missing or invalid")
        plat = platform if platform is not None else sys.platform
        if plat != "darwin":
            raise TargetError(
                "UNSUPPORTED_PLATFORM", "iOS Simulator targets require macOS (darwin)"
            )
        fixture = fixture_json is not None
        paths = self._probe_tools(tool_probe, fixture=fixture, plat=plat)

        snapshot_id = new_snapshot_id()
        if fixture:
            envelope = parse_axe_json(fixture_json, snapshot_id, max_nodes=self._max_nodes)
        else:
            axe = paths.get("axe") or shutil.which("axe")
            if not axe:
                raise TargetError("TOOL_UNAVAILABLE", "axe is not installed")
            stdout = _run_allowlisted([axe, "describe-ui", "--udid", udid])
            envelope = parse_axe_json(stdout, snapshot_id, max_nodes=self._max_nodes)
        envelope["device_ref"] = clean_scalar(udid)
        app_ref = config.get("app_ref")
        envelope["app_ref"] = clean_scalar(app_ref) if app_ref else None
        self._snapshots[snapshot_id] = {
            "env": envelope,
            "udid": udid,
            "platform": plat,
            "enabled": True,
            "paths": paths,
        }
        return envelope

    def act(self, snapshot_id: Any, ref: Any, action: Any) -> dict[str, Any]:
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
        if action_type in ("tap", "swipe") and ref is None:
            raise TargetError("INVALID_ARGS", f"{action_type} requires a ref")
        if entry.get("enabled") is not True:
            raise TargetError("TARGET_DISABLED", "ios target is not enabled")

        node = None
        if ref is not None:
            node = next(
                (n for n in entry["env"].get("nodes", []) if n.get("ref") == ref), None
            )
            if node is None:
                raise TargetError("STALE_REF", f"ref {ref!r} is not in this snapshot")

        paths = entry.get("paths") or {}
        udid = entry["udid"]
        argv: list[str]
        if action_type == "launch":
            app_ref = action.get("app_ref")
            if not isinstance(app_ref, str) or not _APP_REF_RE.match(app_ref):
                raise TargetError("INVALID_ARGS", "invalid app_ref")
            xcrun = paths.get("xcrun") or shutil.which("xcrun")
            if not xcrun:
                raise TargetError("TOOL_UNAVAILABLE", "xcrun is not installed")
            argv = [xcrun, "simctl", "launch", udid, app_ref]
        elif action_type == "tap":
            axe = paths.get("axe") or shutil.which("axe")
            if not axe:
                raise TargetError("TOOL_UNAVAILABLE", "axe is not installed")
            frame = (node or {}).get("frame") or [0, 0, 0, 0]
            x = int(float(frame[0]) + float(frame[2]) / 2)
            y = int(float(frame[1]) + float(frame[3]) / 2)
            argv = [axe, "tap", "--udid", udid, str(x), str(y)]
        else:  # swipe
            axe = paths.get("axe") or shutil.which("axe")
            if not axe:
                raise TargetError("TOOL_UNAVAILABLE", "axe is not installed")
            coords = []
            for key in ("x1", "y1", "x2", "y2"):
                value = action.get(key)
                if isinstance(value, bool) or not isinstance(value, int):
                    raise TargetError("INVALID_ARGS", f"swipe {key} must be an integer")
                coords.append(str(value))
            argv = [axe, "swipe", "--udid", udid, *coords]

        _run_allowlisted(argv)
        return mask_value(
            {
                "ok": True,
                "lossy": False,
                "action": action_type,
                "ref": ref if ref is not None else None,
                "snapshot_id": snapshot_id,
            }
        )
