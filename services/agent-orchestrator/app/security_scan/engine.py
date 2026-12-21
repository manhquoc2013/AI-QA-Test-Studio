"""Pure passive finding engine over observed metadata (M-024 / F-083, D-8).

Input is candidate metadata already collected elsewhere; output is findings
with masked target URLs and deterministic dedupe keys. Nothing here opens a
connection, spawns a process or calls a model.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any, Mapping
from urllib.parse import unquote_plus, urlsplit, urlunsplit

from app.security.secret_masker import API_KEY, PASSWORD, mask, mask_value

from .dedupe import dedupe_key
from .errors import ScanError
from .matrix import tier_for
from .rules import SECRET_QUERY_KEYS, evaluate_rules

_JWT_SHAPE = re.compile(r"^[A-Za-z0-9_-]{6,}\.[A-Za-z0-9_-]{6,}\.[A-Za-z0-9_-]{6,}$")
_PASSWORD_KEYS = frozenset(
    {
        "password",
        "passwd",
        "pwd",
        "secret",
        "client_secret",
        "db_password",
        "session",
        "session_id",
        "sessionid",
    }
)


@dataclass(frozen=True)
class Finding:
    rule_id: str
    title: str
    severity: str
    confidence: str
    tier: str
    method: str
    target_url: str
    dedupe_key: str


@dataclass(frozen=True)
class CandidateObservation:
    source: str
    method: str
    url: str | None = None
    path_template: str | None = None
    status: int | None = None
    resource_type: str = ""
    headers: tuple[tuple[str, str], ...] = ()
    set_cookies: tuple[str, ...] = ()


def mask_target_url(url: Any) -> str:
    """Mask credential-bearing query pairs (and any other secret) in a URL."""
    if not isinstance(url, str) or not url:
        return ""
    try:
        parts = urlsplit(url)
    except ValueError:
        return mask(url)
    base = urlunsplit((parts.scheme, parts.netloc, parts.path, "", ""))
    if not parts.query:
        return mask(base)
    masked_pairs: list[str] = []
    for pair in parts.query.split("&"):
        if not pair:
            continue
        raw_key, _sep, raw_value = pair.partition("=")
        key = unquote_plus(raw_key).strip().lower()
        value = unquote_plus(raw_value)
        if key in SECRET_QUERY_KEYS or key in _PASSWORD_KEYS:
            placeholder = (
                PASSWORD
                if key in _PASSWORD_KEYS
                or key.endswith(("password", "passwd", "pwd", "secret"))
                else API_KEY
            )
            masked_pairs.append(f"{raw_key}={placeholder}")
        elif value and (_JWT_SHAPE.match(value) or mask_value(value) != value):
            masked_pairs.append(f"{raw_key}={API_KEY}")
        else:
            masked_pairs.append(mask(pair))
    query = "&".join(masked_pairs)
    result = base + ("?" + query if query else "")
    return mask(result)


def _normalize_headers(raw: Any) -> list[tuple[str, str]]:
    out: list[tuple[str, str]] = []
    if not raw:
        return out
    if isinstance(raw, Mapping):
        for name, value in raw.items():
            out.append((str(name), str(value)))
        return out
    if isinstance(raw, (list, tuple)):
        for entry in raw:
            if isinstance(entry, (list, tuple)) and len(entry) >= 2:
                out.append((str(entry[0]), str(entry[1])))
            elif isinstance(entry, Mapping):
                for name, value in entry.items():
                    out.append((str(name), str(value)))
            elif isinstance(entry, str) and ":" in entry:
                name, _, value = entry.partition(":")
                out.append((name.strip(), value.strip()))
    return out


def _normalize_cookies(raw: Any) -> list[str]:
    if raw is None:
        return []
    if isinstance(raw, str):
        return [raw] if raw else []
    if isinstance(raw, (list, tuple)):
        return [str(item) for item in raw if item]
    return []


def coerce_candidate(item: Any, scope_origin: str) -> CandidateObservation:
    """Accept observation instances, URL strings or candidate mappings."""
    origin = str(scope_origin or "").rstrip("/")
    if isinstance(item, CandidateObservation):
        if item.url:
            return item
        if item.path_template:
            path = str(item.path_template)
            url = origin + (path if path.startswith("/") else "/" + path)
            return CandidateObservation(
                source=item.source,
                method=item.method or "GET",
                url=url,
                path_template=item.path_template,
                status=item.status,
                resource_type=item.resource_type,
                headers=tuple(item.headers or ()),
                set_cookies=tuple(item.set_cookies or ()),
            )
        return item
    if isinstance(item, str):
        url = item if "://" in item else origin + (
            item if item.startswith("/") else "/" + item
        )
        return CandidateObservation(source="candidate", method="GET", url=url)
    if isinstance(item, Mapping):
        source = str(item.get("source") or "network")
        method = str(item.get("method") or "GET").upper()
        raw_path = item.get("path_template") or item.get("path")
        raw_url = item.get("url")
        if not raw_url and raw_path:
            path = str(raw_path)
            raw_url = origin + (path if path.startswith("/") else "/" + path)
        headers = _normalize_headers(item.get("headers")) + _normalize_headers(
            item.get("response_headers")
        )
        cookies = _normalize_cookies(item.get("set_cookies")) + _normalize_cookies(
            item.get("set_cookie")
        )
        status_raw = item.get("status")
        try:
            status_int = int(status_raw) if status_raw is not None else None
        except (TypeError, ValueError):
            status_int = None
        return CandidateObservation(
            source=source,
            method=method,
            url=str(raw_url) if raw_url is not None else None,
            path_template=str(raw_path) if raw_path is not None else None,
            status=status_int,
            resource_type=str(item.get("resource_type") or ""),
            headers=tuple(headers),
            set_cookies=tuple(cookies),
        )
    raise ScanError("INVALID_ARGS", "unsupported candidate shape")


class PassiveFindingEngine:
    """Pure deterministic engine: observations in, findings out, no I/O."""

    def evaluate(
        self, obs: Any, scope_origin: str | None = None
    ) -> list[Finding]:
        if not isinstance(obs, CandidateObservation):
            obs = coerce_candidate(obs, scope_origin or "")
        method = (obs.method or "GET").upper()
        target = mask_target_url(obs.url or "")
        findings: list[Finding] = []
        for hit in evaluate_rules(obs):
            findings.append(
                Finding(
                    rule_id=hit.rule_id,
                    title=mask(hit.title),
                    severity=hit.severity,
                    confidence=hit.confidence,
                    tier=tier_for(hit.severity, hit.confidence),
                    method=method,
                    target_url=target,
                    dedupe_key=dedupe_key(hit.rule_id, method, target),
                )
            )
        return findings
