"""Video evidence capture settings + browser-case helpers (M-013 / F-118).

One opt-in project-scoped flag (``evidence.video.enabled``, bool, default
``False``; fail closed on any missing/bad/errored read) turns on Playwright
``--video=on --output=<tmp>`` capture for browser cases. The helpers here are
the single source of truth shared by the runner (capture) and the campaign
gate (profile + bundle completeness), so both sides resolve the flag and
recognise a browser case the same way.
"""
from __future__ import annotations

from pathlib import Path
from typing import Any, Iterable

from app.settings.registry import SettingKey

EVIDENCE_VIDEO_KEY = "evidence.video.enabled"
VIDEO_KIND = "video"
VIDEO_FILENAME = "video.webm"

EVIDENCE_SETTING_KEYS: tuple[SettingKey, ...] = (
    SettingKey(
        key=EVIDENCE_VIDEO_KEY,
        type="bool",
        default=False,
        description=(
            "Bật ghi video Playwright (.webm) vào bundle bằng chứng cho case trình duyệt"
            " (opt-in, mặc định tắt)."
        ),
    ),
)

#: Target kinds that never capture video even when the flag is ON.
_NON_BROWSER_TARGETS = frozenset({"desktop", "android", "ios"})


def read_video_enabled(store: Any, project_id: str | None) -> bool:
    """True only when the project-scoped flag resolves to literal ``True``.

    Missing store/project, a missing row, a wrong-typed value or a store error
    all fail closed to ``False`` (AC-55, BR-17).
    """
    if store is None or not isinstance(project_id, str) or not project_id:
        return False
    try:
        value = store.resolve(
            key=EVIDENCE_VIDEO_KEY, scope="project", scope_id=project_id
        ).value
    except Exception:  # noqa: BLE001 - fail closed on any read error
        return False
    return value is True


def is_browser_case(payload: Any, target_kind: Any) -> bool:
    """Whether a case is a Playwright browser case (AC-56/AC-59).

    ``desktop``/``android``/``ios`` bindings are never browser cases even if
    their payload carries a generated test file; a ``web`` binding is always
    one; otherwise the payload's generated test file or Playwright
    ``automation_ref`` decides.
    """
    kind = target_kind if isinstance(target_kind, str) else ""
    if kind in _NON_BROWSER_TARGETS:
        return False
    if kind == "web":
        return True
    if not isinstance(payload, dict):
        return False
    generated = payload.get("generated")
    if isinstance(generated, dict):
        test_file = generated.get("test_file")
        if isinstance(test_file, str) and test_file.strip():
            return True
    automation = payload.get("automation_ref")
    if isinstance(automation, dict):
        framework = automation.get("framework")
        if isinstance(framework, str) and framework.strip() == "playwright-python":
            return True
    return False


def video_args(existing_args: Iterable[str], output_dir: str | Path) -> list[str]:
    """Append ``--video=on`` and ``--output=<dir>`` only when absent."""
    args = [str(item) for item in existing_args]
    has_video = any(item == "--video=on" or item.startswith("--video=") for item in args)
    has_output = any(item.startswith("--output=") for item in args)
    if not has_video:
        args.append("--video=on")
    if not has_output:
        args.append(f"--output={output_dir}")
    return args


def video_entry_valid(verified: Any) -> bool:
    """True when a verified bundle carries a ``video`` entry with ``size > 0``.

    ``verify_bundle_dir`` accepts a zero-byte entry (its size and sha256 still
    match); the PASS gate uses this helper to reject it (AC-58, R3).
    """
    if not isinstance(verified, dict):
        return False
    entries = verified.get("entries")
    if not isinstance(entries, list):
        return False
    for entry in entries:
        if not isinstance(entry, dict) or entry.get("kind") != VIDEO_KIND:
            continue
        size = entry.get("size")
        if isinstance(size, int) and not isinstance(size, bool) and size > 0:
            return True
    return False
