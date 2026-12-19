"""Lossless context compression before the LLM call (M-023 / F-080).

Runs after ``SecretMasker`` and before the budget gate / adapter (ADR-020).
The transform is pure stdlib, deterministic, and never calls a model, the
network or the database. Repeated regions (>= ``MIN_MATCH`` chars after their
first occurrence) are replaced by a self-describing back-reference marker
``[[CTX:B:<offset>:<length>]]`` pointing at the escaped text; any literal
``[[CTX:`` in the input is escaped as ``[[CTX:ESC]]``, so
``restore(compress(text)) == text`` byte for byte.

``[REDACTED_*]`` placeholders (the five SecretMasker tokens) are
non-compressible islands: no match starts, ends or runs across them, so their
bytes and per-type counts are identical before and after compression.

``context_compression.mode`` is the one opt-in setting (enum ``off|lossless``,
default ``off``); the shipped composition registers it in
``app/api/server.py``. ``mode=off`` (or an absent/unregistered key) is a
byte-for-byte no-op.
"""

from __future__ import annotations

import re
from typing import Any, NamedTuple

from app.security.secret_masker import PLACEHOLDERS, mask
from app.settings.registry import SettingKey

#: The single settings key that turns the feature on (enum off|lossless).
COMPRESSION_KEY = "context_compression.mode"
MODES: tuple[str, ...] = ("off", "lossless")
DEFAULT_MODE = "off"
#: Trace event recorded when the compressor raises or fails its safety check.
FAILED_EVENT = "compression.failed"
#: Shortest repeated region worth replacing by a back-reference marker.
MIN_MATCH = 24
#: Length of the prefix key that indexes earlier positions in the text.
WINDOW = 16
#: Opening token shared by the escape token and every back-reference marker.
MARKER_OPEN = "[[CTX:"
_MARKER_ESCAPE = MARKER_OPEN + "ESC]]"
_BACKREF_OPEN = MARKER_OPEN + "B:"
_MARKER_CLOSE = "]]"
_ESC_BODY = "ESC]]"
#: Every SecretMasker placeholder / redacted tag shape (ordered equality check).
_REDACTED_TAG_RE = re.compile(r"\[REDACTED_[A-Z_]+\]")
#: Restored output cap: keeps ``restore`` linear and bounded on hostile markers.
_MAX_RESTORE_CHARS = 4_000_000
#: Marker numeric fields beyond this many digits are rejected before ``int()``.
_MAX_MARKER_DIGITS = 9

CONTEXT_COMPRESSION_SETTING_KEYS: tuple[SettingKey, ...] = (
    SettingKey(
        key=COMPRESSION_KEY,
        type="enum",
        enum=MODES,
        default=DEFAULT_MODE,
        secret=False,
        restart=False,
        description=(
            "Nén context lossless trước mỗi lời gọi LLM (off|lossless; mặc định off). "
            "Chạy sau SecretMasker và trước cổng budget (ADR-020)."
        ),
    ),
)
#: Alias kept for callers that name the tuple without the ``CONTEXT_`` prefix.
COMPRESSION_SETTING_KEYS = CONTEXT_COMPRESSION_SETTING_KEYS


class CompressionTrace(NamedTuple):
    """One attempt's compression accounting — numbers and closed enums only.

    Never carries prompt text, a placeholder or a secret, so the trail can be
    printed and inspected without a leak (ADR-006).
    """

    step_key: str
    attempt: int
    mode: str
    tokens_before: int
    tokens_after: int
    tokens_saved: int
    event: str | None
    outcome: str  # "off" | "compressed" | "fallback"


#: Alias named by the feature brief (``CompressionMetrics``).
CompressionMetrics = CompressionTrace


def _protected_prefix(escaped: str) -> list[int]:
    """``prefix[k]`` = count of protected chars in ``escaped[:k]``.

    Protected chars belong to an escape token (``[[CTX:ESC]]``) or to one of the
    five ``[REDACTED_*]`` placeholders; matches may neither consume nor copy them.
    """
    n = len(escaped)
    protected = bytearray(n)
    for token in (*PLACEHOLDERS, _MARKER_ESCAPE):
        start = escaped.find(token)
        while start != -1:
            end = start + len(token)
            protected[start:end] = b"\x01" * (end - start)
            start = escaped.find(token, end)
    prefix = [0] * (n + 1)
    total = 0
    for index, flag in enumerate(protected):
        total += flag
        prefix[index + 1] = total
    return prefix


def compress(text: str) -> str:
    """Replace repeated regions of ``text`` by back-reference markers (lossless)."""
    if not isinstance(text, str):
        raise TypeError(f"compress expects str, got {type(text).__name__}")
    if not text:
        return ""
    escaped = text.replace(MARKER_OPEN, _MARKER_ESCAPE)
    n = len(escaped)
    prefix = _protected_prefix(escaped)
    #: next_prot[i] = index of the first protected char at or after i (n if none).
    next_prot = [n] * (n + 1)
    nxt = n
    for index in range(n - 1, -1, -1):
        if prefix[index + 1] > prefix[index]:
            nxt = index
        next_prot[index] = nxt
    out: list[str] = []
    seen: dict[str, int] = {}
    index = 0
    while index < n:
        if prefix[index + 1] > prefix[index]:
            end = index + 1
            while end < n and prefix[end + 1] > prefix[end]:
                end += 1
            out.append(escaped[index:end])
            index = end
            continue
        limit = next_prot[index]
        if index + WINDOW <= limit:
            source = seen.get(escaped[index : index + WINDOW])
            if source is not None and prefix[index] == prefix[source]:
                length = WINDOW
                # Non-overlapping only: ``source + length <= index`` so
                # ``restore`` can validate ``offset + length <= len(chars)``
                # against the prefix restored before the marker (SR-4).
                max_length = min(limit - index, index - source)
                # SIMPLIFICATION: greedy first-occurrence LZ77 back-reference;
                # O(n * match) worst case on adversarial input, measured <100 ms
                # for the 56k-char repeated fixture. Upgrade path: suffix array /
                # hash chain behind the same compress/restore pair.
                while (
                    length < max_length
                    and escaped[source + length] == escaped[index + length]
                ):
                    length += 1
                if length >= MIN_MATCH:
                    out.append(f"{_BACKREF_OPEN}{source}:{length}{_MARKER_CLOSE}")
                    index += length
                    continue
        out.append(escaped[index])
        if index + WINDOW <= limit:
            key = escaped[index : index + WINDOW]
            if key not in seen:
                seen[key] = index
        index += 1
    return "".join(out)


#: Alias named by the design plan.
compress_text = compress


def restore(text: str) -> str:
    """Expand every back-reference marker and unescape ``[[CTX:ESC]]``."""
    if not isinstance(text, str):
        raise TypeError(f"restore expects str, got {type(text).__name__}")
    if MARKER_OPEN not in text:
        return text
    chars: list[str] = []
    open_len = len(MARKER_OPEN)
    index = 0
    n = len(text)
    while index < n:
        pos = text.find(MARKER_OPEN, index)
        if pos == -1:
            if len(chars) + (n - index) > _MAX_RESTORE_CHARS:
                raise ValueError("restored text exceeds expansion cap")
            chars.extend(text[index:])
            break
        if pos > index:
            if len(chars) + (pos - index) > _MAX_RESTORE_CHARS:
                raise ValueError("restored text exceeds expansion cap")
            chars.extend(text[index:pos])
        body_at = pos + open_len
        if text.startswith(_ESC_BODY, body_at):
            chars.extend(_MARKER_ESCAPE)
            index = body_at + len(_ESC_BODY)
            continue
        if not text.startswith("B:", body_at):
            raise ValueError("malformed compression marker")
        close = text.find(_MARKER_CLOSE, body_at + 2)
        if close == -1:
            raise ValueError("unterminated compression marker")
        body = text[body_at + 2 : close]
        offset_text, sep, length_text = body.partition(":")
        if not sep or not offset_text.isdigit() or not length_text.isdigit():
            raise ValueError("malformed compression marker")
        if len(offset_text) > _MAX_MARKER_DIGITS or len(length_text) > _MAX_MARKER_DIGITS:
            raise ValueError("compression marker field too long")
        offset = int(offset_text)
        length = int(length_text)
        # Validate against the prefix restored before this marker, never the
        # growing list: reject out-of-range/overlapping/over-long markers before
        # any append (SR-4).
        if offset + length > len(chars):
            raise ValueError("compression marker points past the restored prefix")
        if len(chars) + length > _MAX_RESTORE_CHARS:
            raise ValueError("restored text exceeds expansion cap")
        chars.extend(chars[offset : offset + length])
        index = close + len(_MARKER_CLOSE)
    restored = "".join(chars)
    return restored.replace(_MARKER_ESCAPE, MARKER_OPEN)


#: Alias named by the design plan.
restore_text = restore


def compress_pair(system: str, user: str) -> tuple[str, str]:
    """Compress both prompt sides through the module-level ``compress``.

    Looking ``compress`` up on the module (not a captured reference) lets a test
    or caller patch one seam and have both sides follow it.
    """
    return compress(system), compress(user)


def verify(
    original_system: str,
    original_user: str,
    out_system: str,
    out_user: str,
) -> bool:
    """Safety check before compressed text may reach the adapter (fail closed).

    Accepts only when both sides are strings, placeholders keep their exact
    per-type counts and ordered ``[REDACTED_*]`` tags, the output never grew,
    the SecretMasker leaves both outputs unchanged (mask-stable, so the adapter
    cannot rewrite or re-bill the wire payload), and both sides restore
    byte-for-byte.
    """
    try:
        values = (original_system, original_user, out_system, out_user)
        if not all(isinstance(value, str) for value in values):
            return False
        if len(out_system) > len(original_system):
            return False
        if len(out_user) > len(original_user):
            return False
        for placeholder in PLACEHOLDERS:
            if out_system.count(placeholder) != original_system.count(placeholder):
                return False
            if out_user.count(placeholder) != original_user.count(placeholder):
                return False
        if _REDACTED_TAG_RE.findall(out_system) != _REDACTED_TAG_RE.findall(
            original_system
        ):
            return False
        if _REDACTED_TAG_RE.findall(out_user) != _REDACTED_TAG_RE.findall(
            original_user
        ):
            return False
        if mask(out_system) != out_system or mask(out_user) != out_user:
            return False
        if restore(out_system) != original_system:
            return False
        if restore(out_user) != original_user:
            return False
        return True
    except Exception:
        return False


def read_mode(
    settings: Any,
    *,
    project_id: str | None = None,
    workspace_id: str | None = None,
) -> str:
    """Resolve ``context_compression.mode`` over project › workspace › global.

    Only a stored row at a layer counts (a layer resolving to the catalog
    default is skipped, like ``read_override``). An absent settings object, an
    unregistered key, a lookup refusal or an unknown value all mean ``off`` —
    compression is opt-in and a read fault must never fail a step.
    """
    if settings is None:
        return DEFAULT_MODE
    layers: list[tuple[str, str]] = []
    if project_id:
        layers.append(("project", str(project_id)))
    if workspace_id:
        layers.append(("workspace", str(workspace_id)))
    layers.append(("global", ""))
    for scope, scope_id in layers:
        try:
            resolved = settings.resolve(key=COMPRESSION_KEY, scope=scope, scope_id=scope_id)
        except Exception:
            continue
        if not getattr(resolved, "is_set", False):
            continue
        source = resolved.source if isinstance(resolved.source, dict) else {}
        if source.get("scope") != scope:
            continue
        value = resolved.value
        if isinstance(value, str) and value in MODES:
            return value
    return DEFAULT_MODE


__all__ = [
    "COMPRESSION_KEY",
    "COMPRESSION_SETTING_KEYS",
    "CompressionMetrics",
    "CompressionTrace",
    "CONTEXT_COMPRESSION_SETTING_KEYS",
    "DEFAULT_MODE",
    "FAILED_EVENT",
    "MARKER_OPEN",
    "MIN_MATCH",
    "MODES",
    "WINDOW",
    "compress",
    "compress_pair",
    "compress_text",
    "read_mode",
    "restore",
    "restore_text",
    "verify",
]
