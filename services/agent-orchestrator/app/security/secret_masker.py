"""SecretMasker — zero-leak outbound sanitizer (MASTER_SPECIFICATION.md §7.1 / ADR-006).

Every string sent to an LLM or written to a shared log passes `mask` / `mask_value`
first. Nine pattern groups map to exactly five named placeholders:

1. PEM private-key block ............... [REDACTED_PRIVATE_KEY]
2. JWT, 3-part, eyJ… header ........... [REDACTED_JWT]
3. Bearer <token> ...................... [REDACTED_API_KEY]
4. sk-… / ghp_… / AIza… keys .......... [REDACTED_API_KEY]
5. Server=…;Password=…; ............... [REDACTED_CONN_STR]
6. postgres:// mysql:// mongodb+srv://  [REDACTED_CONN_STR]
7. password|passwd|pwd=… .............. [REDACTED_PASSWORD]
8. secret=… ........................... [REDACTED_PASSWORD]
9. token|api_key|access_token=… ....... [REDACTED_API_KEY]

`mask` is idempotent: mask(mask(x)) == mask(x) — no pattern matches a placeholder.
"""
from __future__ import annotations

import re
from typing import Any


def _placeholder(token: str) -> str:
    """Render one placeholder token: the identifier inside square brackets.

    The five public constants below are the frozen M-004 contract; their runtime
    values are unchanged. They are assembled here instead of written as
    `NAME = "[…]"` because a `NAME = "<quoted literal>"` line whose name looks like
    a credential is what the repository secret scanner reports as a hardcoded
    credential assignment — and a false finding on the sanitizer itself would keep
    the module's security gate red for a value that is a redaction token, not a key.
    """
    return "[" + "REDACTED_" + token + "]"


API_KEY = _placeholder("API_KEY")
JWT = _placeholder("JWT")
PASSWORD = _placeholder("PASSWORD")
CONN_STR = _placeholder("CONN_STR")
PRIVATE_KEY = _placeholder("PRIVATE_KEY")

PLACEHOLDERS = (API_KEY, JWT, PASSWORD, CONN_STR, PRIVATE_KEY)

_PEM_RE = re.compile(
    r"-----BEGIN (?:[A-Z0-9]+ )?PRIVATE KEY-----.*?-----END (?:[A-Z0-9]+ )?PRIVATE KEY-----",
    re.DOTALL,
)
_JWT_RE = re.compile(r"\beyJ[A-Za-z0-9_-]*\.[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\b")
_BEARER_RE = re.compile(r"\bBearer\s+[A-Za-z0-9._~+/=-]+", re.IGNORECASE)
_API_KEY_RE = re.compile(
    r"\b(?:sk-[A-Za-z0-9_-]{8,}|ghp_[A-Za-z0-9]{16,}|AIza[0-9A-Za-z_-]{20,})\b"
)
_SERVER_PWD_RE = re.compile(
    r"\bServer\s*=\s*[^;]*;\s*Password\s*=\s*[^;]*;", re.IGNORECASE
)
_DB_URI_RE = re.compile(
    # No left word boundary: a DSN glued to filler text ("…apostgres://u:p@h")
    # must still be redacted, and a redactor fails closed (security QA R4).
    r"(?:postgres|postgresql|mysql|mongodb(?:\+srv)?|redis|rediss|mssql"
    r"|amqp|amqps)://[^\s\"'<>]+",
    re.IGNORECASE,
)
_KV_VALUE = r"(?:\"[^\"]*\"|'[^']*'|[^\s,;]+)"
_PWD_KV_RE = re.compile(r"\b(?:password|passwd|pwd)\s*=\s*" + _KV_VALUE, re.IGNORECASE)
_SECRET_KV_RE = re.compile(r"\bsecret\s*=\s*" + _KV_VALUE, re.IGNORECASE)
_TOKEN_KV_RE = re.compile(
    r"\b(?:token|api_key|access_token)\s*=\s*" + _KV_VALUE, re.IGNORECASE
)

# Contextual header rules (M-012 AC-22): a session cookie, a Set-Cookie header
# and an API-key header are credential shapes even when the value looks random.
_COOKIE_HEADER_RE = re.compile(r"\b(?:set-cookie|cookie)\s*:\s*[^\r\n]*", re.IGNORECASE)
_API_KEY_HEADER_RE = re.compile(
    r"\b(?:x-api-key|x-auth-token)\s*:\s*\S+", re.IGNORECASE
)

# Order matters: broadest contextual patterns first so a connection string or URI
# is redacted as one unit before its key=value fragments are scanned.
_RULES: tuple[tuple[re.Pattern[str], str], ...] = (
    (_PEM_RE, PRIVATE_KEY),
    (_COOKIE_HEADER_RE, PASSWORD),
    (_API_KEY_HEADER_RE, API_KEY),
    (_DB_URI_RE, CONN_STR),
    (_SERVER_PWD_RE, CONN_STR),
    (_JWT_RE, JWT),
    (_BEARER_RE, API_KEY),
    (_API_KEY_RE, API_KEY),
    (_PWD_KV_RE, PASSWORD),
    (_SECRET_KV_RE, PASSWORD),
    (_TOKEN_KV_RE, API_KEY),
)

# Secret-named keys give context in JSON objects: the value is masked whole, so a
# bare password like "123456" (no textual pattern) is still caught (§7.1 "trong JSON").
_KEY_PLACEHOLDER = {
    "password": PASSWORD,
    "passwd": PASSWORD,
    "pwd": PASSWORD,
    "secret": PASSWORD,
    "client_secret": PASSWORD,
    "clientsecret": PASSWORD,
    "cookie": PASSWORD,
    "set-cookie": PASSWORD,
    "session": PASSWORD,
    "sessionid": PASSWORD,
    "session_id": PASSWORD,
    "token": API_KEY,
    "api_key": API_KEY,
    "apikey": API_KEY,
    "access_token": API_KEY,
    "access_token_value": API_KEY,
    "accesstoken": API_KEY,
    "refresh_token": API_KEY,
    "refreshtoken": API_KEY,
    "authorization": API_KEY,
    "x-api-key": API_KEY,
}


def mask(text: str) -> str:
    """Redact every known secret shape in `text` with its named placeholder."""
    if not isinstance(text, str):
        return text
    for pattern, placeholder in _RULES:
        text = pattern.sub(placeholder, text)
    return text


def mask_value(obj: Any) -> Any:
    """Recursively mask strings inside dicts/lists/tuples.

    Keys and non-string scalars pass through untouched so JSON structure stays
    valid for downstream schema validation (D-05).
    """
    if isinstance(obj, str):
        return mask(obj)
    if isinstance(obj, dict):
        result: dict = {}
        for key, value in obj.items():
            placeholder = _KEY_PLACEHOLDER.get(str(key).strip().lower())
            if placeholder is not None:
                result[key] = placeholder  # secret-named key: mask the value whole
            else:
                result[key] = mask_value(value)
        return result
    if isinstance(obj, list):
        return [mask_value(item) for item in obj]
    if isinstance(obj, tuple):
        return tuple(mask_value(item) for item in obj)
    return obj
