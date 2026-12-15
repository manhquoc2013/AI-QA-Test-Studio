"""Secret refs and the leak scan (F-044 / AC-19..AC-24).

A secret is addressed by a ref — ``env://NAME`` or ``keyring://service/key`` —
and resolved in-process; the database and the evidence bundle only ever hold the
ref. :func:`scan_db` and :func:`scan_paths` prove that claim before publish:
they reuse :func:`app.security.secret_masker.mask`, so "a finding" means exactly
"a value the outbound masker would have redacted".

Error messages name the ref or the location and never echo a value.
"""
from __future__ import annotations

import os
import re
import sqlite3
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Iterable, Mapping

from app.security.secret_masker import mask

SECRET_SCHEMES: tuple[str, ...] = ("env", "keyring")
_REF_RE = re.compile(r"^(?P<scheme>[a-z][a-z0-9+.-]*)://(?P<key>.+)$")
#: Only these environment namespaces may be opened (security review R3 / T2):
#: the app's own bearer token is ``QA_ORCH_TOKEN`` and stays unreachable.
ENV_KEY_PREFIXES: tuple[str, ...] = ("QA_", "TEST_", "E2E_")
ENV_KEY_DENY = re.compile(r"(^|_)(ORCH|APP|HOST|AWS|OPENAI|ANTHROPIC)(_|$)", re.IGNORECASE)
CHUNK_BYTES = 1024 * 1024
CHUNK_OVERLAP = 512
_PLACEHOLDER_RE = re.compile(r"\[REDACTED_[A-Z_]+\]")


class InvalidSecretRefError(ValueError):
    """The value is not a ref at all (a literal, an empty ref, an unknown scheme)."""


class UnresolvableSecretRefError(RuntimeError):
    """The ref is well-formed but the store it points at has no such key."""


class SecretLeakDetectedError(RuntimeError):
    """A scan found at least one value the masker would redact."""

    def __init__(self, findings: Iterable["LeakFinding"]) -> None:
        self.findings: list[LeakFinding] = list(findings)
        rendered = ", ".join(f"{item.location} ({item.rule})" for item in self.findings[:5])
        super().__init__(f"{len(self.findings)} secret leak(s) found: {rendered}")


@dataclass(frozen=True)
class SecretRef:
    scheme: str
    key: str

    def __str__(self) -> str:
        return f"{self.scheme}://{self.key}"


@dataclass(frozen=True)
class LeakFinding:
    location: str
    rule: str = "masked_value"
    preview: str = ""


@dataclass(frozen=True)
class ScanReceipt:
    clean: bool
    findings: list[LeakFinding] = field(default_factory=list)
    scanned: int = 0


def parse_secret_ref(value: Any) -> SecretRef:
    """``env://NAME`` / ``keyring://service/key``; anything else is refused."""
    if not isinstance(value, str) or not value.strip():
        raise InvalidSecretRefError(
            f"invalid secret ref {_echo(value)!r}: expected scheme://key"
        )
    text = value.strip()
    match = _REF_RE.match(text)
    if match is None:
        raise InvalidSecretRefError(
            f"invalid secret ref {_echo(text)!r}: expected scheme://key (a literal is not a ref)"
        )
    scheme = match.group("scheme").lower()
    key = match.group("key").strip()
    if scheme not in SECRET_SCHEMES:
        raise InvalidSecretRefError(
            f"invalid secret ref {_echo(text)!r}: unknown scheme {scheme!r}"
            f" (expected one of {list(SECRET_SCHEMES)})"
        )
    if not key or key.startswith("/") or ".." in key.split("/"):
        raise InvalidSecretRefError(f"invalid secret ref {_echo(text)!r}: bad key path")
    if scheme == "env" and not _env_key_allowed(key):
        raise InvalidSecretRefError(
            f"invalid secret ref {_echo(text)!r}: environment key outside the allowed"
            f" namespace {list(ENV_KEY_PREFIXES)}"
        )
    return SecretRef(scheme=scheme, key=key)


def _echo(value: Any) -> str:
    """Echo a refused ref for the operator, but never a credential literal."""
    return mask(str(value))


def _env_key_allowed(key: str) -> bool:
    return key.startswith(ENV_KEY_PREFIXES) and ENV_KEY_DENY.search(key) is None


def resolve_secret(ref: Any, store: Any = None) -> str:
    """Open a ref in-process. A missing key fails closed, never falls back."""
    if isinstance(ref, SecretRef):
        parsed = ref
    else:
        parsed = parse_secret_ref(ref)
    if parsed.scheme == "env":
        value = os.environ.get(parsed.key)
    else:
        value = None if store is None else store.get(parsed.key)
    if value is None:
        raise UnresolvableSecretRefError(f"cannot resolve secret ref {parsed}: key not present")
    return str(value)


# ---------------------------------------------------------------------------
# leak scan (AC-19..AC-21)
# ---------------------------------------------------------------------------
def _rule_for(masked: str, offset: int) -> str:
    """Placeholder label for the first difference at ``offset``.

    Prefer a placeholder whose span covers ``offset`` (the replacement may
    start before the first differing char when the raw value begins with the
    same character), else the first placeholder after it; an earlier literal
    placeholder in the text is never reported for this finding.
    """
    fallback: str | None = None
    for match in _PLACEHOLDER_RE.finditer(masked):
        if match.start() <= offset < match.end():
            return match.group(0).strip("[]")
        if fallback is None and match.start() >= offset:
            fallback = match.group(0).strip("[]")
    return fallback or "masked_value"


def _finding_for(location: str, text: str) -> LeakFinding | None:
    masked = mask(text)
    if masked == text:
        return None
    offset = next((i for i, (a, b) in enumerate(zip(text, masked)) if a != b), 0)
    rule = _rule_for(masked, offset)
    # Slice the already-masked text: re-masking a narrow raw slice can start
    # inside a JSON key (`password": "x"}`) and echo the raw value back.
    preview = masked[max(offset - 12, 0) : offset + 24]
    return LeakFinding(location=location, rule=rule, preview=preview)


def _scan_text(location: str, text: str) -> LeakFinding | None:
    if not isinstance(text, str) or not text:
        return None
    return _finding_for(location, text)


def _text_tables(conn: Any) -> list[tuple[str, list[str]]]:
    tables = [
        row[0]
        for row in conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'"
            " ORDER BY name"
        ).fetchall()
    ]
    found: list[tuple[str, list[str]]] = []
    for table in tables:
        columns = [
            row[1] for row in conn.execute(f'PRAGMA table_info("{table}")').fetchall()
            if str(row[2]).upper() in ("TEXT", "")
        ]
        if columns:
            found.append((table, columns))
    return found


def scan_db(conn: Any, *, raise_on_findings: bool = True) -> ScanReceipt:
    """Walk every TEXT column and report values the outbound masker would redact."""
    findings: list[LeakFinding] = []
    scanned = 0
    for table, columns in _text_tables(conn):
        projection = ", ".join(f'"{column}"' for column in columns)
        try:
            rows = conn.execute(f'SELECT rowid, {projection} FROM "{table}"').fetchall()
        except sqlite3.OperationalError:  # a WITHOUT ROWID / shadow table: number the rows
            rows = [
                (index, *row)
                for index, row in enumerate(
                    conn.execute(f'SELECT {projection} FROM "{table}"').fetchall(), start=1
                )
            ]
        for row in rows:
            for index, column in enumerate(columns, start=1):
                scanned += 1
                finding = _scan_text(f"{table}.{column}#{row[0]}", str(row[index]))
                if finding is not None:
                    findings.append(finding)
    receipt = ScanReceipt(clean=not findings, findings=findings, scanned=scanned)
    if findings and raise_on_findings:
        raise SecretLeakDetectedError(findings)
    return receipt


def scan_paths(
    paths: Iterable[Any], *, raise_on_findings: bool = True
) -> ScanReceipt:
    """Scan files or directories read-only, every chunk; location is ``path#offset``."""
    findings: list[LeakFinding] = []
    scanned = 0
    for target in paths:
        path = Path(target)
        candidates = [path] if path.is_file() else sorted(p for p in path.rglob("*") if p.is_file())
        for candidate in candidates:
            found = _scan_file(candidate)
            scanned += 1
            if found is not None:
                findings.append(found)
    receipt = ScanReceipt(clean=not findings, findings=findings, scanned=scanned)
    if findings and raise_on_findings:
        raise SecretLeakDetectedError(findings)
    return receipt


def _scan_file(candidate: Path) -> LeakFinding | None:
    """Scan every byte: the final short chunk included, with an overlap for straddles.

    ``text`` always covers the global range ``[base, base + len(text))``: ``carry`` is
    the last ``CHUNK_OVERLAP`` bytes already scanned, so a literal split across a
    chunk boundary is seen whole on the next pass and ``location`` stays exact.
    """
    base = 0
    carry = ""
    with candidate.open("rb") as handle:
        while True:
            chunk = handle.read(CHUNK_BYTES)
            text = carry + chunk.decode("utf-8", errors="ignore")
            if text:
                masked = mask(text)
                if masked != text:
                    offset = next(
                        (i for i, (a, b) in enumerate(zip(text, masked)) if a != b), 0
                    )
                    return LeakFinding(
                        location=f"{candidate.as_posix()}#{base + offset}",
                        rule=_rule_for(masked, offset),
                        preview=masked[max(offset - 12, 0) : offset + 24],
                    )
            if not chunk:
                return None
            carry = text[-CHUNK_OVERLAP:]
            base += len(text) - len(carry)

def assert_clean(findings: Iterable[LeakFinding] | ScanReceipt) -> None:
    """Raise :class:`SecretLeakDetectedError` unless there is nothing to report."""
    found = list(findings.findings if isinstance(findings, ScanReceipt) else findings)
    if found:
        raise SecretLeakDetectedError(found)


def assert_clean_text(text: str, location: str) -> None:
    """Pre-write gate (design S1): refuse a payload the masker would redact."""
    finding = _scan_text(location, text)
    if finding is not None:
        raise SecretLeakDetectedError([finding])


def redact_mapping(payload: Mapping[str, Any]) -> dict[str, Any]:
    """Serialise a payload keeping refs (``*_ref`` keys) and masking values."""
    from app.security.secret_masker import mask_value

    out: dict[str, Any] = {}
    for key, value in payload.items():
        if str(key).endswith("_ref"):
            out[str(key)] = value
        else:
            out[str(key)] = mask_value(value)
    return out
