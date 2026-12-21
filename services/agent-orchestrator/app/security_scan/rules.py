"""Closed passive observation rules (M-024 / F-083, D-8).

Pure functions over observed candidate metadata (URL, headers, cookies); no
network, process or model call ever runs here.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any, Iterable
from urllib.parse import unquote_plus, urlsplit

from app.security.secret_masker import mask_value

#: Query parameter names that always name a credential.
SECRET_QUERY_KEYS = frozenset(
    {
        "api_key",
        "api-key",
        "apikey",
        "key",
        "token",
        "access_token",
        "refresh_token",
        "id_token",
        "jwt",
        "auth",
        "authorization",
        "password",
        "passwd",
        "pwd",
        "secret",
        "client_secret",
        "session",
        "session_id",
        "sessionid",
        "sig",
        "signature",
        "csrf_token",
    }
)

_JWT_SHAPE = re.compile(r"^[A-Za-z0-9_-]{6,}\.[A-Za-z0-9_-]{6,}\.[A-Za-z0-9_-]{6,}$")
_CREDENTIAL_VALUE = re.compile(
    r"^(?:sk-[A-Za-z0-9_-]{8,}|ghp_[A-Za-z0-9]{16,}|AIza[0-9A-Za-z_-]{20,})$"
)
_VERSION = re.compile(r"\d+\.\d+")


@dataclass(frozen=True)
class RuleHit:
    rule_id: str
    title: str
    severity: str
    confidence: str


def query_carries_credential(query: str) -> bool:
    """True when any query pair is secret-named or credential-shaped."""
    if not query:
        return False
    for pair in query.split("&"):
        if not pair:
            continue
        raw_key, _sep, raw_value = pair.partition("=")
        key = unquote_plus(raw_key).strip().lower()
        value = unquote_plus(raw_value)
        if key in SECRET_QUERY_KEYS:
            return True
        if value and (
            _JWT_SHAPE.match(value)
            or _CREDENTIAL_VALUE.match(value)
            or mask_value(value) != value
        ):
            return True
    return False


def _cookie_missing_flags(cookies: Iterable[str]) -> bool:
    for cookie in cookies:
        text = str(cookie or "")
        if not text:
            continue
        names: set[str] = set()
        for part in text.lower().split(";"):
            token = part.strip().split("=", 1)[0].strip()
            if token:
                names.add(token)
        if "secure" not in names or "httponly" not in names:
            return True
    return False


def _version_banner(headers: Iterable[tuple[str, str]]) -> bool:
    for name, value in headers:
        if str(name).strip().lower() in ("server", "x-powered-by") and _VERSION.search(
            str(value or "")
        ):
            return True
    return False


def evaluate_rules(obs: Any) -> list[RuleHit]:
    """Evaluate the closed passive rule set against one observation."""
    hits: list[RuleHit] = []
    url = getattr(obs, "url", None) or ""
    parts = None
    if isinstance(url, str) and url:
        try:
            parts = urlsplit(url)
        except ValueError:
            parts = None
    if parts is not None:
        if parts.scheme.lower() == "http":
            hits.append(
                RuleHit(
                    "PASSIVE-INSECURE-TRANSPORT",
                    "Target URL uses plaintext HTTP transport",
                    "high",
                    "high",
                )
            )
        if query_carries_credential(parts.query):
            hits.append(
                RuleHit(
                    "PASSIVE-CREDENTIAL-IN-QUERY",
                    "Credential-like value present in the URL query string",
                    "critical",
                    "medium",
                )
            )
    cookies = tuple(getattr(obs, "set_cookies", ()) or ())
    if cookies and _cookie_missing_flags(cookies):
        hits.append(
            RuleHit(
                "PASSIVE-COOKIE-FLAGS",
                "Set-Cookie lacks Secure and/or HttpOnly flags",
                "medium",
                "high",
            )
        )
    headers: tuple[tuple[str, str], ...] = tuple(getattr(obs, "headers", ()) or ())
    if headers:
        names = {str(name).strip().lower() for name, _value in headers}
        if "content-security-policy" not in names:
            hits.append(
                RuleHit(
                    "PASSIVE-MISSING-SECURITY-HEADERS",
                    "Response metadata has no Content-Security-Policy header",
                    "medium",
                    "medium",
                )
            )
        if _version_banner(headers):
            hits.append(
                RuleHit(
                    "PASSIVE-VERSION-BANNER",
                    "Server or X-Powered-By header exposes a version banner",
                    "low",
                    "medium",
                )
            )
    return hits
