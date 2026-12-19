"""Android device adapter — adb + uiautomator dump (M-021 / F-075, D-2, D-3)."""
from __future__ import annotations

import re
import shutil
import subprocess
import threading
import time
import unicodedata
import xml.etree.ElementTree as ET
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
_SERIAL_RE = re.compile(r"^(?!-)[A-Za-z0-9._:-]{1,64}$")
_APP_REF_RE = re.compile(r"^[A-Za-z][A-Za-z0-9_]*(\.[A-Za-z][A-Za-z0-9_]*)+$")
_BOUNDS_RE = re.compile(r"^\[(-?\d+),(-?\d+),(-?\d+),(-?\d+)\]$")
_XML_DECL_GUARD = re.compile(r"<!\s*(doctype|entity|element|attlist)", re.IGNORECASE)
_SHELL_META = set(";|&$`()<>\"'\\\n\r\t\x00")
_ACTIONS = ("tap", "type", "swipe", "launch", "back")

_ROLE_SUFFIX = {
    "Button": "button",
    "ImageButton": "button",
    "EditText": "textbox",
    "TextView": "text",
    "ImageView": "image",
    "CheckBox": "checkbox",
    "Switch": "switch",
}


def strip_diacritics(text: Any) -> tuple[str, bool]:
    """NFD minus combining marks + đ/Đ→d/D; returns ``(stripped, lossy)`` (D-2)."""
    if not isinstance(text, str):
        raise TargetError("INVALID_ARGS", "text must be a string")
    decomposed = unicodedata.normalize("NFD", text)
    out: list[str] = []
    for char in decomposed:
        if unicodedata.combining(char):
            continue
        if char == "đ":
            out.append("d")
        elif char == "Đ":
            out.append("D")
        else:
            out.append(char)
    stripped = unicodedata.normalize("NFC", "".join(out))
    return stripped, stripped != text


def _has_shell_meta(text: str) -> bool:
    return any(
        char in _SHELL_META or ord(char) < 0x20 or ord(char) == 0x7F for char in text
    )


def _role_for(class_name: str) -> str:
    suffix = class_name.rsplit(".", 1)[-1] if class_name else ""
    if suffix in _ROLE_SUFFIX:
        return _ROLE_SUFFIX[suffix]
    return suffix.lower() or "node"


def _parse_bounds(raw: str) -> list[int]:
    match = _BOUNDS_RE.match(raw or "")
    if match is None:
        return [0, 0, 0, 0]
    return [int(match.group(i)) for i in range(1, 5)]


def parse_uiautomator_xml(
    xml: Any, snapshot_id: str, *, max_nodes: int = DEFAULT_MAX_NODES
) -> dict[str, Any]:
    """Parse ``uiautomator dump`` XML into the shared envelope; pure Python."""
    if not isinstance(xml, str) or not xml.strip():
        raise TargetError("INVALID_ARGS", "uiautomator XML payload is empty")
    if _XML_DECL_GUARD.search(xml):
        raise TargetError(
            "INVALID_ARGS", "XML declarations and entity blocks are refused (XXE guard)"
        )
    try:
        root = ET.fromstring(xml)
    except ET.ParseError:
        raise TargetError("INVALID_ARGS", "uiautomator XML is not well formed") from None
    if root.tag == "hierarchy":
        roots = [child for child in root if child.tag == "node"]
    elif root.tag == "node":
        roots = [root]
    else:
        raise TargetError("INVALID_ARGS", "uiautomator XML root must be <hierarchy>")

    nodes: list[dict[str, Any]] = []
    state = {"truncated": False}

    def walk(element: Any, depth: int, parent_ref: str | None) -> None:
        if state["truncated"]:
            return
        attrs = element.attrib
        text = attrs.get("text", "") or ""
        content_desc = attrs.get("content-desc", "") or ""
        class_name = attrs.get("class", "") or ""
        name = text if text.strip() else content_desc
        if len(nodes) >= max_nodes:
            state["truncated"] = True
            return
        index = len(nodes) + 1
        ref = make_ref(snapshot_id, index)
        clickable = (attrs.get("clickable", "false") or "").strip().lower() == "true"
        node = {
            "ref": ref,
            "role": _role_for(class_name),
            "name": name,
            "value": text,
            "depth": depth,
            "parent_ref": parent_ref,
            "clickable": clickable,
            "enabled": (attrs.get("enabled", "true") or "").strip().lower() == "true",
            "bounds_px": _parse_bounds(attrs.get("bounds", "")),
            "resource_id": attrs.get("resource-id", "") or "",
            "class_name": class_name,
        }
        nodes.append(node)
        for child in element:
            if child.tag == "node":
                walk(child, depth + 1, ref)

    for child in roots:
        walk(child, 0, None)
    return build_envelope(
        nodes,
        snapshot_id=snapshot_id,
        target_kind="android",
        truncated=state["truncated"],
    )


def check_touch_target_48dp(
    envelope: dict[str, Any], density_dpi: int = 160
) -> list[dict[str, Any]]:
    """Pure-Python check: clickable nodes narrower than 48dp (F-075)."""
    try:
        dpi = int(density_dpi)
    except (TypeError, ValueError):
        raise TargetError("INVALID_ARGS", "density_dpi must be an integer") from None
    if dpi <= 0:
        raise TargetError("INVALID_ARGS", "density_dpi must be positive")
    floor_px = 48 * dpi // 160
    violations: list[dict[str, Any]] = []
    for node in envelope.get("nodes", []):
        if not node.get("clickable"):
            continue
        bounds = node.get("bounds_px") or [0, 0, 0, 0]
        width = int(bounds[2]) - int(bounds[0])
        if width < floor_px:
            violations.append(
                {"ref": node.get("ref"), "width_px": width, "min_px": floor_px}
            )
    return violations


def check_no_name(envelope: dict[str, Any]) -> list[dict[str, Any]]:
    """Pure-Python check: clickable nodes without an accessible name."""
    return [
        {"ref": node.get("ref"), "name": node.get("name", "")}
        for node in envelope.get("nodes", [])
        if node.get("clickable") and not (node.get("name") or "").strip()
    ]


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
        raise TargetError("TARGET_ERROR", "adb command timed out") from None
    except (OSError, subprocess.SubprocessError) as exc:
        raise TargetError("TARGET_ERROR", mask(str(exc))) from None
    if not hasattr(getattr(proc, "stdout", None), "read"):
        # A non-streaming test double exposes no pipe: use the blocking stub.
        try:
            proc.wait(timeout=_CMD_TIMEOUT_SECONDS)
        except subprocess.TimeoutExpired:
            _kill_child(proc)
            raise TargetError("TARGET_ERROR", "adb command timed out") from None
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
            raise TargetError("TARGET_ERROR", "adb command timed out") from None
        except (OSError, subprocess.SubprocessError) as exc:
            raise TargetError("TARGET_ERROR", mask(str(exc))) from None
        stdout = done.stdout or ""
        stderr = done.stderr or ""
        if len(stdout) > MAX_TOOL_OUTPUT_BYTES or len(stderr) > MAX_TOOL_OUTPUT_BYTES:
            raise TargetError("TARGET_ERROR", "adb output exceeded the pre-parse size cap")
        if done.returncode != 0:
            masked = mask(stderr.strip())[:500]
            raise TargetError(
                "TARGET_ERROR",
                f"adb exited {done.returncode}: {masked}",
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
        raise TargetError("TARGET_ERROR", "adb output exceeded the pre-parse size cap") from None
    if timed_out:
        _kill_child(proc)
        raise TargetError("TARGET_ERROR", "adb command timed out") from None
    for reader in readers:
        reader.join(timeout=0.2)
    if out.error is not None or err.error is not None:
        _kill_child(proc)
        raise TargetError("TARGET_ERROR", "adb stream read failed") from None
    remaining = max(0.0, deadline - time.monotonic())
    try:
        returncode = proc.wait(timeout=remaining)
    except subprocess.TimeoutExpired:
        _kill_child(proc)
        raise TargetError("TARGET_ERROR", "adb command timed out") from None
    if returncode is not None and returncode != 0:
        masked = mask(b"".join(err.chunks).decode("utf-8", "replace").strip())[:500]
        raise TargetError(
            "TARGET_ERROR",
            f"adb exited {returncode}: {masked}",
            {"stderr": masked},
        )
    return b"".join(out.chunks).decode("utf-8", "replace")


class AndroidTargetAdapter:
    """Snapshot/act adapter over one Android device, opt-in gated."""

    target_kind = "android"

    def __init__(self, *, max_nodes: int = DEFAULT_MAX_NODES) -> None:
        self._max_nodes = max_nodes
        self._snapshots: dict[str, dict[str, Any]] = {}

    def _require_adb(
        self, tool_probe: Any, *, fixture: bool
    ) -> str | None:
        if tool_probe is not None:
            found = tool_probe("adb")
            if not found:
                raise TargetError("TOOL_UNAVAILABLE", "adb is not available")
            return found if isinstance(found, str) else "adb"
        if fixture:
            return None
        found = shutil.which("adb")
        if not found:
            raise TargetError("TOOL_UNAVAILABLE", "adb is not installed")
        return found

    def snapshot(
        self,
        profile: dict[str, Any],
        *,
        fixture_xml: Any = None,
        enabled: Any = None,
        tool_probe: Any = None,
    ) -> dict[str, Any]:
        if enabled is not True:
            raise TargetError(
                "TARGET_DISABLED", "android target requires explicit opt-in"
            )
        fixture = fixture_xml is not None
        adb_path = self._require_adb(tool_probe, fixture=fixture)
        config = profile.get("config") if isinstance(profile, dict) else None
        if not isinstance(config, dict):
            config = {}
        serial = config.get("serial")
        if serial is None and fixture:
            serial = "fixture-device"
        if not isinstance(serial, str) or not _SERIAL_RE.match(serial):
            raise TargetError("INVALID_ARGS", "android serial is missing or invalid")
        density_dpi = config.get("density_dpi", 160)
        if isinstance(density_dpi, bool) or not isinstance(density_dpi, int) or density_dpi <= 0:
            raise TargetError("INVALID_ARGS", "density_dpi must be a positive integer")

        snapshot_id = new_snapshot_id()
        if fixture:
            xml = fixture_xml
        else:
            adb = adb_path or shutil.which("adb")
            if not adb:
                raise TargetError("TOOL_UNAVAILABLE", "adb is not installed")
            _run_allowlisted(
                [adb, "-s", serial, "shell", "uiautomator", "dump", "/sdcard/window_dump.xml"]
            )
            xml = _run_allowlisted([adb, "-s", serial, "exec-out", "cat", "/sdcard/window_dump.xml"])
        envelope = parse_uiautomator_xml(xml, snapshot_id, max_nodes=self._max_nodes)
        envelope["device_ref"] = clean_scalar(serial)
        app_ref = config.get("app_ref")
        envelope["app_ref"] = clean_scalar(app_ref) if app_ref else None
        self._snapshots[snapshot_id] = {
            "env": envelope,
            "serial": serial,
            "enabled": True,
            "density_dpi": density_dpi,
            "adb_path": adb_path,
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
        if action_type in ("tap", "type", "swipe") and ref is None:
            raise TargetError("INVALID_ARGS", f"{action_type} requires a ref")
        if entry.get("enabled") is not True:
            raise TargetError("TARGET_DISABLED", "android target is not enabled")

        node = None
        if ref is not None:
            node = next(
                (n for n in entry["env"].get("nodes", []) if n.get("ref") == ref), None
            )
            if node is None:
                raise TargetError("STALE_REF", f"ref {ref!r} is not in this snapshot")

        argv: list[str]
        lossy = False
        if action_type == "launch":
            app_ref = action.get("app_ref")
            if not isinstance(app_ref, str) or not _APP_REF_RE.match(app_ref):
                raise TargetError("INVALID_ARGS", "invalid app_ref")
            argv = [
                "adb",
                "-s",
                entry["serial"],
                "shell",
                "monkey",
                "-p",
                app_ref,
                "-c",
                "android.intent.category.LAUNCHER",
                "1",
            ]
        elif action_type == "back":
            argv = ["adb", "-s", entry["serial"], "shell", "input", "keyevent", "4"]
        elif action_type == "tap":
            bounds = (node or {}).get("bounds_px") or [0, 0, 0, 0]
            x = (int(bounds[0]) + int(bounds[2])) // 2
            y = (int(bounds[1]) + int(bounds[3])) // 2
            argv = [
                "adb", "-s", entry["serial"], "shell", "input", "tap", str(x), str(y),
            ]
        elif action_type == "type":
            text = action.get("text")
            if not isinstance(text, str) or _has_shell_meta(text):
                raise TargetError("INVALID_ARGS", "text contains shell metacharacters")
            stripped, lossy = strip_diacritics(text)
            if _has_shell_meta(stripped):
                raise TargetError("INVALID_ARGS", "text contains shell metacharacters")
            argv = [
                "adb", "-s", entry["serial"], "shell", "input", "text", stripped,
            ]
        else:  # swipe
            coords = []
            for key in ("x1", "y1", "x2", "y2"):
                value = action.get(key)
                if isinstance(value, bool) or not isinstance(value, int):
                    raise TargetError("INVALID_ARGS", f"swipe {key} must be an integer")
                coords.append(str(value))
            argv = [
                "adb", "-s", entry["serial"], "shell", "input", "swipe",
                coords[0], coords[1], coords[2], coords[3], "300",
            ]

        adb = entry.get("adb_path") or shutil.which("adb")
        if not adb:
            raise TargetError("TOOL_UNAVAILABLE", "adb is not installed")
        argv[0] = adb
        _run_allowlisted(argv)
        return mask_value(
            {
                "ok": True,
                "lossy": lossy,
                "action": action_type,
                "ref": ref if ref is not None else None,
                "snapshot_id": snapshot_id,
            }
        )
