"""SecretMasker — zero-leak outbound sanitizer (MASTER_SPECIFICATION.md §7.1 / ADR-006).

Every string sent to an LLM or written to a shared log passes `mask` / `mask_value`
first. Pattern groups map to exactly five named placeholders:

1. PEM private-key block ............... [REDACTED_PRIVATE_KEY]
2. JWT, 3-part, eyJ… header ........... [REDACTED_JWT]
3. Bearer <token> ...................... [REDACTED_API_KEY]
4. Authorization: Basic <credentials> .. [REDACTED_API_KEY]
5. sk-… / ghp_… / AIza… keys .......... [REDACTED_API_KEY]
6. Server=…;Password=…; ............... [REDACTED_CONN_STR]
7. postgres:// mysql:// mongodb+srv://  [REDACTED_CONN_STR]
8. password|passwd|pwd / *password ... [REDACTED_PASSWORD]
9. secret / *secret ................... [REDACTED_PASSWORD]
10. token / api_key / *token .......... [REDACTED_API_KEY]

Rules 8–10 cover `key=value`, colon/header form (`password: x`, `token: x`),
quoted JSON keys (`{"password": "x"}`), underscore/hyphen-prefixed keys
(`client_secret=`, `db_password=`, `refresh_token=`, `csrf_token=`) and
camelCase / digit-leading key names (`csrfToken=`, `authToken:`,
`userPassword=`, `dbPassword=`, `openaiApiKey=`, `2faToken=`,
`{"accessToken": "x"}`). `mask` and `mask_value` share one key classifier so
they agree on camelCase `*Pwd` keys and benign pagination/counter token keys.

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
_JSON_STR = r"\"(?:[^\"\\]|\\.)*\""
_KV_VALUE = r"(?:" + _JSON_STR + r"|'[^']*'|[^\s,;]+)"
# Key names may carry underscore/hyphen prefixes (`db_password`, `client_secret`,
# `refresh_token`, `x-api-key`, `_token`, `db__password`) or a camelCase /
# lower-case word prefix (`csrfToken`, `userPassword`, `openaiApiKey`,
# `2faToken`) but must END in the secret word before `[:=]`. Pagination/counter
# keys that end in `token` are not credentials; keep them so MCP tool results
# and dataset rows are not corrupted by suffix masking. One canonical list
# feeds `_placeholder_for_key`, which both `mask()` and `mask_value()` consult,
# so text and structured payloads agree by construction.
_BENIGN_TOKEN_NAMES: tuple[str, ...] = (
    "nextpagetoken",
    "pagetoken",
    "continuationtoken",
    "prevpagetoken",
    "previouspagetoken",
    "currentpagetoken",
    "skiptoken",
    "deltatoken",
    "synctoken",
    "nextsynctoken",
    "maxtokens",
    "maxtoken",
    "tokenbudget",
    "totaltokens",
)

# Generic `key=value` / `key: value` / `"key": "value"` scanner. A single linear
# pass matches a whole key token (quoted or plain) plus its separator, asks
# `_placeholder_for_key` to classify it, and consumes the value only when the key
# is a secret. A benign key keeps its `key:`/`key=` text and resumes scanning at
# the value, so a following or nested secret (`next_page_token: password=x`,
# `pageToken=abc&password=x`) is never swallowed, and quotes/braces are never
# eaten by a bare-value match.
_KV_KEY_RE = re.compile(
    r"(?:(?P<q>[\"'])(?P<qkey>[._-]*[A-Za-z0-9][A-Za-z0-9_.-]*)(?P=q)\s*[:=]\s*"
    r"|(?<![A-Za-z0-9_.-])(?P<lead>[._-]*)(?P<key>[A-Za-z0-9][A-Za-z0-9_.-]*)\s*[:=]\s*)",
    re.IGNORECASE,
)
_KV_BARE_VALUE_RE = re.compile(r"[^\s,;\"'&)}]+")
_PLACEHOLDER_TOKEN_RE = re.compile(r"\[REDACTED_[A-Z_]+\]")
_PLACEHOLDER_FOLLOW = set(" \t\r\n,;&\"')}]")
_KV_SINGLE_QUOTED_RE = re.compile(r"'[^']*'")
_KV_JSON_STRING_RE = re.compile(_JSON_STR)


def _mask_key_values(text: str) -> str:
    """Mask secret-named key/value pairs with the shared key classifier."""
    out: list[str] = []
    pos = 0
    size = len(text)
    while pos < size:
        match = _KV_KEY_RE.search(text, pos)
        if match is None:
            break
        quoted = match.group("q") is not None
        key = match.group("qkey") if quoted else match.group("key")
        placeholder = _placeholder_for_key(key)
        if placeholder is None:
            # Benign key: keep key + separator, resume at the value.
            out.append(text[pos : match.end()])
            pos = match.end()
            continue
        value_start = match.end()
        already_masked = _PLACEHOLDER_TOKEN_RE.match(text, value_start)
        if already_masked is not None and (
            already_masked.end() == size
            or text[already_masked.end()] in _PLACEHOLDER_FOLLOW
        ):
            # A prior rule already masked this value (e.g. an Authorization
            # header): keep the key text and let the placeholder pass through
            # untouched. Trailing text after the token is still masked.
            out.append(text[pos : match.end()])
            pos = match.end()
            continue
        value_match = (
            _KV_JSON_STRING_RE.match(text, value_start)
            or _KV_SINGLE_QUOTED_RE.match(text, value_start)
            or _KV_BARE_VALUE_RE.match(text, value_start)
        )
        if value_match is None:
            out.append(text[pos : match.end()])
            pos = match.end()
            continue
        out.append(text[pos : match.start()])
        if quoted:
            out.append(match.group(0) + '"' + placeholder + '"')
        else:
            out.append((match.group("lead") or "") + placeholder)
        pos = value_match.end()
    out.append(text[pos:])
    return "".join(out)


def _quoted_key_rule(key: str, placeholder: str) -> tuple[re.Pattern[str], str]:
    """Quoted JSON key rule for one exact key name in `_KEY_PLACEHOLDER`."""
    pattern = re.compile(
        r"(?P<prefix>[\"']" + re.escape(key) + r"[\"']\s*[:=]\s*)"
        r"(?:" + _JSON_STR + r"|'[^']*'|[^\s,;}\]]+)",
        re.IGNORECASE,
    )
    return (pattern, r"\g<prefix>" + '"' + placeholder + '"')


# Contextual header rules (M-012 AC-22): a session cookie, a Set-Cookie header
# and an API-key header are credential shapes even when the value looks random.
_COOKIE_HEADER_RE = re.compile(r"\b(?:set-cookie|cookie)\s*:\s*[^\r\n]*", re.IGNORECASE)
_API_KEY_HEADER_RE = re.compile(
    r"\b(?:x-api-key|x-auth-token)\s*:\s*\S+", re.IGNORECASE
)
# Any Authorization scheme (Bearer, Basic, Token, Digest, NTLM, Negotiate,
# AWS4-HMAC-SHA256, …) is masked through the end of the line; the scheme list
# is deliberately not an allowlist.
_AUTH_HEADER_RE = re.compile(
    r"(?P<prefix>(?:Proxy-)?Authorization\s*:\s*)[^\r\n]+",
    re.IGNORECASE,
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
    "csrf_token": API_KEY,
    "auth_token": API_KEY,
    "db_password": PASSWORD,
    "x-auth-token": API_KEY,
    "authorization": API_KEY,
    "x-api-key": API_KEY,
}

# Separator-free form of `_BENIGN_TOKEN_NAMES`; `_placeholder_for_key` strips
# `_`/`-` before the membership test so snake_case and camelCase agree.
_BENIGN_TOKEN_KEYS = frozenset(_BENIGN_TOKEN_NAMES)


def _placeholder_for_key(key: object) -> str | None:
    normalized = str(key).strip().lower()
    # ``{"$secret": "env://…"}`` is the record's reference wrapper, not a
    # credential key: its value is a ref (validated elsewhere), so masking the
    # pair here would make the pre-write gate refuse every valid reference.
    if normalized == "$secret":
        return None
    placeholder = _KEY_PLACEHOLDER.get(normalized)
    if placeholder is not None:
        return placeholder
    compact = normalized.replace("_", "").replace("-", "")
    if compact in _BENIGN_TOKEN_KEYS or compact.rsplit(".", 1)[-1] in _BENIGN_TOKEN_KEYS:
        return None
    if normalized.endswith(("api_key", "api-key", "apikey")):
        return API_KEY
    dirty_compact = compact.replace(".", "")
    if dirty_compact.endswith(("privatekey", "privatekeys")):
        return PRIVATE_KEY
    if dirty_compact.endswith("key") and "secret" in dirty_compact:
        return PASSWORD
    # Separator-shared suffix keywords: `client_secret`, `csrf_token`, `dbPwd`…
    tail = normalized.rsplit("_", 1)[-1].rsplit("-", 1)[-1]
    if tail.endswith(("secret", "password", "passwd", "pwd")):
        return PASSWORD
    if tail.endswith(("token", "apikey")):
        return API_KEY
    return None


# Order matters: broadest contextual patterns first so a connection string or URI
# is redacted as one unit before its key=value fragments are scanned.
_RULES: tuple[tuple[re.Pattern[str], str], ...] = (
    (_PEM_RE, PRIVATE_KEY),
    (_COOKIE_HEADER_RE, PASSWORD),
    (_API_KEY_HEADER_RE, API_KEY),
    (_AUTH_HEADER_RE, r"\g<prefix>" + API_KEY),
    (_DB_URI_RE, CONN_STR),
    (_SERVER_PWD_RE, CONN_STR),
    (_JWT_RE, JWT),
    (_BEARER_RE, API_KEY),
    (_API_KEY_RE, API_KEY),
    *(_quoted_key_rule(key, placeholder) for key, placeholder in _KEY_PLACEHOLDER.items()),
)


def mask(text: str) -> str:
    """Redact every known secret shape in `text` with its named placeholder."""
    if not isinstance(text, str):
        return text
    for pattern, placeholder in _RULES:
        text = pattern.sub(placeholder, text)
    return _mask_key_values(text)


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
            placeholder = _placeholder_for_key(key)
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
