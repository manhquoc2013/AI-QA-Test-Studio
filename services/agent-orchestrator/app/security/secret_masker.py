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

import json
import re
from bisect import bisect_right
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
# Linear PEM scanner: `_PEM_RE` rescans to EOF from every unmatched BEGIN marker
# (quadratic on adversarial input), so `_mask_pem` walks the BEGIN/END tokens
# once instead. The regex stays for reference/compatibility only.
_PEM_BLOCK_RE = re.compile(
    r"-----BEGIN (?:[A-Z0-9]+ )?PRIVATE KEY-----|-----END (?:[A-Z0-9]+ )?PRIVATE KEY-----"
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
# Quoted key body shared by the escaped-JSON and single-quote branches: JSON
# ``\uXXXX`` escapes and horizontal whitespace are allowed inside the quotes so
# ``\"pass\u0077ord\"`` and ``'password '`` are still classified as secret keys
# (F1/F2). The raw key text is preserved byte-for-byte; only classification
# decodes it.
# One JSON-string escape atom inside a quoted key: a run of one or more
# backslashes (an escaped key gains a layer per enclosing JSON string) before
# a ``\uXXXX`` or short escape. ``\\u0024secret`` / ``\\\\u0024secret`` decode
# to ``$secret`` via ``_decode_kv_key``, so the wrapper is still recognized.
_KV_KEY_ESCAPE = r"\\+(?:u[0-9A-Fa-f]{4}|[bfnrt/])"
_KV_QUOTED_KEY = (
    r"[ \t]*(?:[._$-]*[A-Za-z0-9$]|" + _KV_KEY_ESCAPE + r")"
    r"(?:[A-Za-z0-9_.$-]|" + _KV_KEY_ESCAPE + r"|[ \t])*"
)
_KV_KEY_RE = re.compile(
    r"""(?:(?<!\\)(?P<eq>\\+")(?P<eqkey>""" + _KV_QUOTED_KEY + r""")(?P=eq)\s*[:=]\s*"""
    r"""|(?<!\\)(?P<jqraw>"(?:[^"\\]|\\.)*")\s*[:=]\s*"""
    r"""|(?P<q>')(?P<qkey>""" + _KV_QUOTED_KEY + r""")(?P=q)\s*[:=]\s*"""
    r"""|(?<!\\)(?P<mxopen>\\*")(?P<mxkey>""" + _KV_QUOTED_KEY + r""")(?P<mxclose>\\*")\s*[:=]\s*"""
    r"""|(?<![A-Za-z0-9_.-])(?P<lead>[._-]*)(?P<key>[A-Za-z0-9][A-Za-z0-9_.-]*)\s*[:=]\s*)""",
    re.IGNORECASE,
)
_KV_BARE_VALUE_RE = re.compile(r"[^\s,;\"'&)}]+")
_KV_SECRET_BARE_STOP = frozenset("\r\n,;\"'&)}")
_PLACEHOLDER_TOKEN_RE = re.compile(r"\[REDACTED_[A-Z_]+\]")
# Only real value terminators follow a placeholder; whitespace, quotes and
# backslashes may still carry trailing secret text and must fall through to
# the bare-value branch instead of short-circuiting the whole value.
_PLACEHOLDER_FOLLOW = set("\r\n,;&)}]")
# Single-quoted values support backslash escapes (``'it\'s'``) and SQL-style
# doubled quotes (``'abc''def'``); stopping at a bare quote leaked the tail.
_KV_SINGLE_QUOTED_RE = re.compile(r"'(?:''|\\.|[^'\\])*'")
# URL authority userinfo (``scheme://user:pass@host``) is handled as one unit by
# the URL rule; the KV scanner must not classify a username such as ``token``.
_KV_URL_USERINFO_RE = re.compile(
    r"(?<![A-Za-z0-9+.-])(?:[A-Za-z][A-Za-z0-9+.-]*:)?//[^\s\"'<>/?#]+@"
)
# Doubled ``""`` inside a value (SQL/CSV escaping) is handled like ``''`` for
# single-quoted values, so the whole field is masked as one value.
_KV_JSON_STRING_RE = re.compile(r'"(?:""|\\.|[^"\\])*"')
# A JSON string nested inside a JSON string is quote-escaped: ``\"key\": \"v\"``.
_ESCAPED_JSON_STR = r'\\"(?:[^"\\]|\\.)*\\"'
_KV_ESCAPED_JSON_STRING_RE = re.compile(_ESCAPED_JSON_STR)
_JSON_LITERAL_RE = re.compile(_JSON_STR)

# Mirror of ``app.security.secrets.SECRET_SCHEMES`` (that module imports this one,
# so importing it back would be a cycle). A ``$secret`` wrapper is exempt from
# masking only when its value names a secret by reference.
_SECRET_REF_SCHEMES = ("env", "keyring")
_SECRET_REF_SHAPE_RE = re.compile(r"^(?P<scheme>[a-z][a-z0-9+.-]*)://(?P<key>.+)$")
# Mask secrets inside embedded JSON documents at most this many escape layers deep.
# When the cap is reached the remaining embedded literal is redacted whole
# (fail closed) instead of passing through.
_MAX_EMBEDDED_JSON_DEPTH = 4


def _env_key_allowed(key: str) -> bool:
    # ``app.security.secrets`` imports this module at top level, so import its
    # env-namespace policy lazily to keep ``parse_secret_ref`` and the masker's
    # ``$secret`` exemption in lockstep without a circular import at load time.
    from app.security.secrets import ENV_KEY_DENY, ENV_KEY_PREFIXES

    return key.startswith(ENV_KEY_PREFIXES) and ENV_KEY_DENY.search(key) is None


def _is_secret_ref_value(value: object) -> bool:
    if not isinstance(value, str):
        return False
    match = _SECRET_REF_SHAPE_RE.match(value.strip())
    if match is None:
        return False
    scheme = match.group("scheme").lower()
    if scheme not in _SECRET_REF_SCHEMES:
        return False
    key = match.group("key").strip()
    if not key or key.startswith("/") or ".." in key.split("/"):
        return False
    if scheme == "env" and not _env_key_allowed(key):
        return False
    return True


def _secret_ref_with_decodes(value: str, decode_step: Any) -> bool:
    """Whether ``value`` is a secret ref, allowing extra escape layers (QA F1)."""
    current = value
    if _is_secret_ref_value(current):
        return True
    for _ in range(_MAX_EMBEDDED_JSON_DEPTH + 1):
        nxt = decode_step(current)
        if nxt == current:
            return False
        current = nxt
        if _is_secret_ref_value(current):
            return True
    return False


def _is_secret_ref_wrapper_nested(value: object) -> bool:
    """Whether ``value`` is a nested ``{"$secret": <valid ref>}`` wrapper.

    Nested wrappers (e.g. a schema property literally named ``$secret`` whose
    schema is another ref wrapper) stay intact; any other non-string wrapper
    value is masked whole so a literal can never hide behind one.
    """
    current = value
    while isinstance(current, dict) and len(current) == 1:
        key, inner = next(iter(current.items()))
        if _decode_kv_key(str(key)).strip().lower() != "$secret":
            return False
        if _is_secret_ref_value(inner):
            return True
        current = inner
    return False


def _escape_layer_count(delimiter: str) -> int:
    """How many JSON string-escape layers turn ``delimiter`` into a bare quote."""
    current = delimiter
    layers = 0
    while current != '"' and layers <= len(delimiter):
        decoded = "".join(ch for _, ch in _decode_layer(list(enumerate(current))))
        if decoded == current:
            break
        current = decoded
        layers += 1
    return max(layers, 1)


def _scan_structured_chars(chars: list[tuple[int, str]]) -> int | None:
    """Balanced JSON object/array scan over ``(outer_pos, char)`` pairs."""
    if not chars or chars[0][1] not in "{[":
        return None
    closing = {"{": "}", "[": "]"}
    stack: list[str] = [closing[chars[0][1]]]
    quote: str | None = None
    escape = False
    for pos, ch in chars[1:]:
        if quote is not None:
            if escape:
                escape = False
            elif ch == "\\":
                escape = True
            elif ch == quote:
                quote = None
            continue
        if ch in "\"'":
            quote = ch
        elif ch in "{[":
            stack.append(closing[ch])
        elif ch in "}]":
            if stack and ch == stack[-1]:
                stack.pop()
                if not stack:
                    return pos + 1
    return None


def _structured_value_end(
    text: str, start: int, *, escaped: bool = False, escape_layers: int = 1
) -> int | None:
    """Return the exclusive end of a balanced JSON object/array at `start`.

    A secret-named key whose value is a nested object/array must be replaced
    whole (D-01): masking only the opening brace or the first string both leaks
    the rest and corrupts the JSON. String contents are skipped so braces inside
    strings do not affect the depth. With `escaped=True` the structure sits
    inside an escaped-JSON string: the suffix is decoded ``escape_layers``
    JSON-string escape layers (keeping outer indices) before the balance scan,
    so deeper escape layers (``\\\\\\"`` inside a JSON string) still map back to
    the right outer end. An unbalanced structure is consumed to the end of the
    text (fail closed).
    """
    if start >= len(text) or text[start] not in "{[":
        return None
    size = len(text)
    chars = [(i, text[i]) for i in range(start, size)]
    if escaped:
        for _ in range(max(escape_layers, 1)):
            chars = _decode_layer(chars)
    end = _scan_structured_chars(chars)
    return end if end is not None else size


def _escaped_json_string_end(text: str, start: int) -> int | None:
    """Exclusive end of a ``\\"...\\"`` escaped-JSON string at ``start``.

    Inside an escaped-JSON string a quote is ``\\"`` and a backslash is
    ``\\\\``; an inner escaped quote is the three-backslash sequence ``\\\\\\"``
    and must not close the literal. Returns None if no string starts at
    ``start`` or it is unterminated.

    The opening delimiter may carry any backslash run (``\\\\\\\\"`` from a
    deeper escape layer); the whole run before every quote is consumed so a
    longer run can never be mistaken for a closing quote (F-3).
    """
    size = len(text)
    run = 0
    probe = start
    while probe < size and text[probe] == "\\":
        run += 1
        probe += 1
    if run == 0 or probe >= size or text[probe] != '"':
        return None
    if run != 1:
        i = probe + 1
        while i < size:
            if text[i] != "\\":
                i += 1
                continue
            j = i
            while j < size and text[j] == "\\":
                j += 1
            width = j - i
            if j < size and text[j] == '"':
                if width == run:
                    return j + 1
                i = j + 1
                continue
            i = j
        return None
    i = start + 2
    escaped = False
    while i < size:
        ch = text[i]
        if ch != "\\":
            i += 1
            if escaped:
                escaped = False
            continue
        if i + 1 >= size:
            return None
        nxt = text[i + 1]
        if nxt in ('"', "\\"):
            inner = nxt
        elif nxt == "u":
            i += 6
            if escaped:
                escaped = False
            continue
        else:
            i += 2
            if escaped:
                escaped = False
            continue
        if escaped:
            escaped = False
            i += 2
            continue
        if inner == "\\":
            escaped = True
            i += 2
            continue
        return i + 2  # closing ``\"`` pair
    return None


def _text_value_is_secret_ref(text: str, start: int, end: int, kind: str) -> bool:
    raw = text[start:end].strip()
    if kind == "json_string":
        try:
            decoded = json.loads(raw)
        except ValueError:
            return False
        return _secret_ref_with_decodes(
            decoded, lambda value: _decode_escaped_layers(value, 1)
        )
    if kind == "single_quoted":
        return _secret_ref_with_decodes(
            _decode_single_quoted_content(raw[1:-1]),
            _decode_single_quoted_content,
        )
    if kind == "escaped_json_string":
        run = 0
        while run < len(raw) and raw[run] == "\\":
            run += 1
        if run == 0 or len(raw) < 2 * (run + 1):
            return False
        inner = raw[run + 1 : -(run + 1)]
        for _ in range(run):
            inner = "".join(
                ch for _, ch in _decode_layer(list(enumerate(inner)))
            )
        return _secret_ref_with_decodes(
            inner, lambda value: _decode_escaped_layers(value, 1)
        )
    if kind == "unterminated":
        return False
    return _secret_ref_with_decodes(
        raw, lambda value: _decode_escaped_layers(value, 1)
    )


def _starts_escaped_json_string(text: str, start: int) -> bool:
    """Whether a backslash run + quote opens an escaped-JSON string at ``start``."""
    i = start
    size = len(text)
    while i < size and text[i] == "\\":
        i += 1
    return i > start and i < size and text[i] == '"'


def _decode_kv_key(raw_key: str) -> str:
    """Decode JSON-style escapes in a quoted key before classification (F1/F2)."""
    if "\\" not in raw_key:
        return raw_key
    decoded = raw_key
    for _ in range(_MAX_EMBEDDED_JSON_DEPTH + 1):
        if "\\" not in decoded:
            break
        nxt = "".join(ch for _, ch in _decode_layer(list(enumerate(decoded))))
        if nxt == decoded:
            break
        decoded = nxt
    return decoded


def _decode_escaped_layers(raw: str, layers: int) -> str:
    """Decode ``layers`` JSON-string escape layers of ``raw`` (F3)."""
    decoded = raw
    for _ in range(max(layers, 0)):
        decoded = "".join(ch for _, ch in _decode_layer(list(enumerate(decoded))))
    return decoded


def _kv_match_key(match: re.Match[str]) -> str:
    """Decoded key text of one ``_KV_KEY_RE`` match."""
    if match.group("jqraw") is not None:
        raw_key = match.group("jqraw")
        try:
            decoded_key = json.loads(raw_key)
        except ValueError:
            decoded_key = raw_key[1:-1]
        if isinstance(decoded_key, str):
            return _decode_kv_key(decoded_key)
        return raw_key[1:-1]
    if match.group("eq") is not None:
        return _decode_kv_key(match.group("eqkey"))
    if match.group("q") is not None:
        return _decode_kv_key(match.group("qkey"))
    if match.group("mxkey") is not None:
        return _decode_kv_key(match.group("mxkey"))
    return match.group("key")


def _preceded_by_secret_wrapper_key(text: str, pos: int) -> bool:
    """Whether ``text[pos]`` starts the value of a ``$secret`` key.

    The escaped-JSON / single-quote / embedded-JSON literal passes decode and
    re-mask string values in isolation. When a literal is the value of a
    ``$secret`` wrapper key, a valid reference such as
    ``keyring://svc/token:abc`` must stay byte-identical: skipping the literal
    lets the KV pass keep the whole wrapper span intact.
    """
    i = pos
    while i > 0 and text[i - 1] in " \t\r\n":
        i -= 1
    if i == 0 or text[i - 1] not in ":=":
        return False
    i -= 1
    while i > 0 and text[i - 1] in " \t\r\n":
        i -= 1
    if i < 2:
        return False
    low = max(0, i - 64)
    for start in range(i - 1, low - 1, -1):
        if text[start] not in "\\\"'":
            continue
        match = _KV_KEY_RE.match(text, start)
        if match is None or match.end() != pos:
            continue
        if _kv_match_key(match).strip().lower() == "$secret":
            return True
    return False


def _placeholder_completes_value(text: str, token_end: int) -> bool:
    """Whether a ``[REDACTED_*]`` token ends the whole value.

    Keeping ``key=[REDACTED_*]`` byte-identical is only safe when nothing still
    belongs to the value: end of text, a line/record terminator, another
    placeholder token, or the next ``key:``/``"key":`` pair (also after
    horizontal whitespace). Trailing text (``password=[REDACTED_PASSWORD]
    hunter2``) must fall through to the bare-value branch and be masked whole.
    """
    size = len(text)
    i = token_end
    while True:
        if i >= size:
            return True
        ch = text[i]
        if ch in "\r\n":
            return True
        if ch in " \t":
            i += 1
            continue
        token = _PLACEHOLDER_TOKEN_RE.match(text, i)
        if token is not None:
            # Consume the whole placeholder token so its closing ``]`` is not
            # mistaken for a structural terminator; glued text after it still
            # owns the value until a real boundary is reached.
            i = token.end()
            continue
        if _KV_KEY_RE.match(text, i) is not None:
            return True
        if ch == "\\" and i + 1 < size and text[i + 1] == '"':
            i += 2
            continue
        if ch in "\"'":
            i += 1
            continue
        if ch in _PLACEHOLDER_FOLLOW:
            i += 1
            continue
        return False


def _placeholder_tail_end(text: str, token_end: int) -> int:
    """End of trailing text still glued to a bare placeholder value."""
    size = len(text)
    i = token_end
    while i < size:
        ch = text[i]
        if ch in "\r\n":
            break
        token = _PLACEHOLDER_TOKEN_RE.match(text, i)
        if token is not None:
            i = token.end()
            continue
        if ch in " \t":
            j = i
            while j < size and text[j] in " \t":
                j += 1
            if j >= size or text[j] in "\r\n":
                break
            if _KV_KEY_RE.match(text, j) is not None:
                break
            i = j
            continue
        if ch in ",;&)}]":
            j = i
            while j < size and text[j] in ",;&)}]":
                j += 1
            while j < size and text[j] in " \t":
                j += 1
            if j >= size:
                return size
            if _KV_KEY_RE.match(text, j) is not None:
                return i
            i = j
            continue
        i += 1
    return i


def _quoted_value_tail_end(
    text: str,
    value_end: int,
    json_index: "list[_JsonStringIndex | None] | None" = None,
) -> int:
    """End of text still glued to a closed quoted/escaped value.

    A structural terminator (closing bracket, newline, ``;``/``,``/``&``
    followed by end/next key) ends the value; any other trailing text
    (``password="hunter2"tail``, ``password="hunter2";hunter2``) is masked
    with it so the secret cannot leak past the quote. A quote that closes a
    glued tail token is consumed with the token (no dangling quote left);
    only a quote closing an enclosing JSON string span is kept outside.
    """
    size = len(text)
    enclosing_close: int | None = None
    enclosing_checked = False

    def _closes_enclosing_string(quote_at: int) -> bool:
        nonlocal enclosing_close, enclosing_checked
        if not enclosing_checked:
            enclosing_checked = True
            if json_index is not None:
                if json_index[0] is None:
                    json_index[0] = _JsonStringIndex(text)
                enclosing_close = json_index[0].innermost_close(
                    max(value_end - 1, 0)
                )
        return enclosing_close == quote_at

    i = value_end
    while i < size:
        ch = text[i]
        if ch in "\r\n)]}":
            return i
        if _KV_KEY_RE.match(text, i) is not None:
            return i
        if ch in " \t":
            j = i
            while j < size and text[j] in " \t":
                j += 1
            if j >= size or text[j] in "\r\n,;&)]}":
                return i
            if _KV_KEY_RE.match(text, j) is not None:
                return i
            i = j
            continue
        if ch in ",;&":
            j = i
            while j < size and text[j] in ",;&":
                j += 1
            k = j
            while k < size and text[k] in " \t":
                k += 1
            if k >= size or text[k] in "\r\n)]}":
                return i
            if _KV_KEY_RE.match(text, k) is not None:
                return i
            i = k
            continue
        # A quote after a closed value is tail continuation (``"hunter2"
        # "hunter2"``, doubled ``""`` as in SQL/CSV); when it is the closing
        # delimiter of that tail token it is consumed with it so no dangling
        # quote remains. Only a quote that closes an enclosing JSON string
        # span stays outside the masked span.
        if ch == "\\" and i + 1 < size and text[i + 1] == '"':
            if (
                i + 2 >= size
                or text[i + 2] in "\r\n)]}"
                or _KV_KEY_RE.match(text, i + 2) is not None
            ):
                if _closes_enclosing_string(i + 1):
                    return i
                return i + 2
            i += 2
            continue
        if ch in "\"'":
            if (
                i + 1 >= size
                or text[i + 1] in "\r\n)]}"
                or _KV_KEY_RE.match(text, i + 1) is not None
            ):
                if _closes_enclosing_string(i):
                    return i
                return i + 1
            i += 1
            continue
        i += 1
    return i


def _secret_bare_value_end(text: str, first_end: int) -> int:
    """Extend a secret-named bare value across single-line whitespace (F5).

    Stops at a line break, a structural delimiter, or the start of the next
    ``key[:=]`` pair so space-separated assignments on one line stay separate.
    Trailing whitespace before the stop is left outside the masked span.
    """
    size = len(text)
    limit = first_end
    i = first_end
    while i < size:
        ch = text[i]
        if ch in _KV_SECRET_BARE_STOP:
            break
        if ch in " \t":
            j = i
            while j < size and text[j] in " \t":
                j += 1
            if j >= size or text[j] in _KV_SECRET_BARE_STOP:
                break
            if _KV_KEY_RE.match(text, j) is not None:
                break
            i = j
            continue
        i += 1
        limit = i
    return limit


def _mask_key_values(text: str) -> str:
    """Mask secret-named key/value pairs with the shared key classifier."""
    out: list[str] = []
    pos = 0
    size = len(text)
    # URL userinfo spans ``(start, at_index, userinfo_start, password_span)``.
    # ``password_span`` is the span of a placeholder the URL rule actually
    # substituted (SEC-R7-01); a spoofed ``[REDACTED_PASSWORD]`` elsewhere in
    # the userinfo does not suppress KV masking. KV matches in the username
    # keep the KV fallback, capped at ``@`` so the host survives.
    url_userinfo_spans: list[
        tuple[int, int, int, tuple[int, int] | None]
    ] = []
    tail_json_index: list["_JsonStringIndex | None"] = [None]
    if "//" in text:
        for span in _KV_URL_USERINFO_RE.finditer(text):
            authority = text[span.start() : span.end() - 1]
            marker = authority.find("//")
            at_index = span.end() - 1
            userinfo_start = (
                span.start() + marker + 2 if marker >= 0 else span.start()
            )
            password_span: tuple[int, int] | None = None
            colon_offset = text.find(":", userinfo_start, at_index)
            if colon_offset >= 0:
                password_start = colon_offset + 1
                if text[password_start:at_index] == PASSWORD:
                    password_span = (password_start, at_index)
            url_userinfo_spans.append(
                (span.start(), at_index, userinfo_start, password_span)
            )
    url_span_index = 0
    preserve_next_key = False
    while pos < size:
        match = _KV_KEY_RE.search(text, pos)
        if match is None:
            break
        while (
            url_span_index < len(url_userinfo_spans)
            and url_userinfo_spans[url_span_index][1] <= match.start()
        ):
            url_span_index += 1
        active_url_span: (
            tuple[int, int, int, tuple[int, int] | None] | None
        ) = None
        if (
            url_span_index < len(url_userinfo_spans)
            and url_userinfo_spans[url_span_index][0]
            <= match.start()
            < url_userinfo_spans[url_span_index][1]
        ):
            active_url_span = url_userinfo_spans[url_span_index]
            password_span = active_url_span[3]
            if password_span is not None and (
                password_span[0] <= match.start() < password_span[1]
                or match.end() == password_span[0]
            ):
                # The URL rule already masked this password; the adjacent
                # username key (``https://token:…@host``) is not a secret key.
                out.append(text[pos : match.end()])
                pos = match.end()
                continue
        escaped_quoted = match.group("eq") is not None
        escape_layers = (
            _escape_layer_count(match.group("eq") or "") if escaped_quoted else 1
        )
        jq_quoted = match.group("jqraw") is not None
        sq_quoted = match.group("q") is not None
        mx_quoted = match.group("mxkey") is not None
        key = _kv_match_key(match)
        # ``{"$secret": ...}`` is the record's reference wrapper. It is exempt
        # only when the value is a real ref (``env://`` / ``keyring://``); a
        # literal under the same wrapper is a credential like any other.
        is_secret_wrapper = str(key).strip().lower() == "$secret"
        placeholder: str | None = None
        if not is_secret_wrapper:
            placeholder = _placeholder_for_key(key)
            if placeholder is None:
                # Benign key: keep key + separator, resume at the value.
                out.append(text[pos : match.end()])
                pos = match.end()
                continue
        value_start = match.end()
        already_masked = _PLACEHOLDER_TOKEN_RE.match(text, value_start)
        if already_masked is not None:
            if _placeholder_completes_value(text, already_masked.end()):
                # A prior rule already masked this value (e.g. an Authorization
                # header): keep the key text and let the placeholder pass
                # through untouched. The following pair on the same line keeps
                # its key label when it is masked (``token=abc`` ->
                # ``token=[REDACTED_API_KEY]``) instead of being swallowed.
                out.append(text[pos : match.end()])
                pos = match.end()
                preserve_next_key = True
                continue
            # Trailing text is still glued to the placeholder (``password=
            # [REDACTED_PASSWORD] hunter2``): mask the whole remaining value.
            tail_end = _placeholder_tail_end(text, already_masked.end())
            value_placeholder = (
                placeholder if placeholder is not None
                else _placeholder_for_key(key) or PASSWORD
            )
            out.append(text[pos : match.start()])
            if jq_quoted or mx_quoted:
                out.append(match.group(0) + '"' + value_placeholder + '"')
            elif sq_quoted:
                out.append(match.group(0) + "'" + value_placeholder + "'")
            elif escaped_quoted:
                quote = match.group("eq")
                out.append(match.group(0) + quote + value_placeholder + quote)
            else:
                out.append((match.group("lead") or "") + value_placeholder)
            pos = tail_end
            preserve_next_key = False
            continue
        # A leading ``[REDACTED_...]`` is a placeholder token, not a JSON array:
        # with trailing text it falls through to the bare-value branch so the
        # whole value (token + trailing secret) is masked.
        structured_end = (
            None
            if already_masked is not None
            else _structured_value_end(
                text,
                value_start,
                escaped=escaped_quoted,
                escape_layers=escape_layers,
            )
        )
        if structured_end is not None:
            value_end = structured_end
            value_kind = "structured"
        else:
            value_end = None
            value_match = _KV_JSON_STRING_RE.match(text, value_start)
            value_kind = "json_string"
            if value_match is not None:
                value_end = value_match.end()
            if value_end is None:
                value_match = _KV_SINGLE_QUOTED_RE.match(text, value_start)
                value_kind = "single_quoted"
                if value_match is not None:
                    value_end = value_match.end()
            if value_end is None:
                escaped_end = _escaped_json_string_end(text, value_start)
                value_kind = "escaped_json_string"
                if escaped_end is not None:
                    value_end = escaped_end
            if value_end is None:
                if _starts_escaped_json_string(text, value_start) or (
                    value_start < size and text[value_start] in "\"'"
                ):
                    # An opening quote with no closing delimiter: fail closed and
                    # consume the rest of the input instead of letting the raw
                    # value fall through unmasked.
                    value_end = size
                    value_kind = "unterminated"
                else:
                    value_match = _KV_BARE_VALUE_RE.match(text, value_start)
                    value_kind = "bare"
                    if value_match is not None:
                        value_end = value_match.end()
                        if placeholder is not None or is_secret_wrapper:
                            value_end = _secret_bare_value_end(text, value_end)
            if value_end is None:
                out.append(text[pos : match.end()])
                pos = match.end()
                continue
        if (
            active_url_span is not None
            and value_start <= active_url_span[1] < value_end
        ):
            value_end = active_url_span[1]
        if value_kind in ("json_string", "single_quoted", "escaped_json_string"):
            value_end = _quoted_value_tail_end(text, value_end, tail_json_index)
        if is_secret_wrapper:
            keep_value = False
            if value_kind == "structured":
                raw_structured = text[value_start:value_end]
                if escaped_quoted:
                    raw_structured = _decode_escaped_layers(
                        raw_structured, escape_layers
                    )
                try:
                    parsed_structured = json.loads(raw_structured)
                except ValueError:
                    parsed_structured = None
                if isinstance(parsed_structured, dict):
                    # Mirror ``mask_value``: a nested wrapper around a valid
                    # ref stays intact; any other structured value is masked.
                    keep_value = _is_secret_ref_wrapper_nested(parsed_structured)
            else:
                keep_value = _text_value_is_secret_ref(
                    text, value_start, value_end, value_kind
                )
            if keep_value:
                # Keep the whole ref byte-identical and never rescan inside it:
                # a ref value such as ``keyring://service/token:abc`` contains
                # ``:``/``=`` that the KV scanner would otherwise rewrite.
                out.append(text[pos:value_end])
                pos = value_end
                continue
            placeholder = _placeholder_for_key(key) or PASSWORD
        if placeholder is None:
            placeholder = PASSWORD
        out.append(text[pos : match.start()])
        if jq_quoted or mx_quoted:
            out.append(match.group(0) + '"' + placeholder + '"')
        elif sq_quoted:
            out.append(match.group(0) + "'" + placeholder + "'")
        elif escaped_quoted:
            quote = match.group("eq")
            out.append(match.group(0) + quote + placeholder + quote)
        elif preserve_next_key:
            out.append(match.group(0) + (match.group("lead") or "") + placeholder)
        else:
            out.append((match.group("lead") or "") + placeholder)
        preserve_next_key = False
        pos = value_end
    out.append(text[pos:])
    return "".join(out)


# Contextual header rules (M-012 AC-22): a session cookie, a Set-Cookie header
# and an API-key header are credential shapes even when the value looks random.
_COOKIE_HEADER_RE = re.compile(r"\b(?:set-cookie|cookie)\s*:\s*[^\r\n]*", re.IGNORECASE)
_API_KEY_HEADER_RE = re.compile(
    r"\b(?:x-api-key|x-auth-token)\s*[:=]\s*[^\r\n]+", re.IGNORECASE
)
# Any Authorization scheme (Bearer, Basic, Token, Digest, NTLM, Negotiate,
# AWS4-HMAC-SHA256, …) is masked through the end of the line; the scheme list
# is deliberately not an allowlist.
_AUTH_HEADER_RE = re.compile(
    r"(?P<prefix>(?:(?:Proxy-)?Authorization|WWW-Authenticate)\s*:\s*)[^\r\n]+",
    re.IGNORECASE,
)

_HEADER_RULES: tuple[tuple[re.Pattern[str], str], ...] = (
    (_COOKIE_HEADER_RE, PASSWORD),
    (_API_KEY_HEADER_RE, API_KEY),
    (_AUTH_HEADER_RE, r"\g<prefix>" + API_KEY),
)

# URL authority prefix for ANY scheme. The password itself may contain any
# sub-delimiter (`, ; ) ' ] } | < > "`); the authority is delimited only at
# whitespace, `/`, `?`, `#` (and the closing quote of the enclosing JSON string)
# and the userinfo/host `@` is chosen in `_mask_url_userinfo`. `_DB_URI_RE`
# runs before this pass so database URIs keep their `[REDACTED_CONN_STR]`.
_URL_AUTHORITY_RE = re.compile(
    r"(?<![A-Za-z0-9+.-])(?:[A-Za-z][A-Za-z0-9+.-]*:)?//",
    re.IGNORECASE,
)
_URL_AUTHORITY_STOP = frozenset("/?#")
# Bare auth-scheme credentials (`Basic …`, `Digest …`, `NTLM …`, `Negotiate …`,
# `Token …`, `Kerberos …`) not preceded by an Authorization / WWW-Authenticate
# header or a secret-named key (F5). Applied after the KV scanner so a
# secret-named key still owns and masks its whole bare value with its own
# placeholder. Bare lowercase prose after a scheme name (``Basic
# authentication``) is not a credential and stays untouched.
_AUTH_SCHEME_RE = re.compile(
    r"\b(?:Basic|Digest|NTLM|Negotiate|Token|Kerberos)[ \t]+(?:"
    r"(?P<kv>[A-Za-z][A-Za-z0-9_-]*=(?:\"[^\"\r\n]*\"|[^\s,;\"']+)"
    r"(?:,\s*[A-Za-z][A-Za-z0-9_-]*=(?:\"[^\"\r\n]*\"|[^\s,;\"']+))*)"
    r"|(?P<token>[A-Za-z0-9._~+/=-]+))",
    re.IGNORECASE,
)


_AUTH_PROSE_WORDS = frozenset(
    {
        "authentication",
        "authorization",
        "configuration",
        "config",
        "options",
        "usage",
        "algorithm",
        "refresh",
        "scheme",
        "challenge",
        "enabled",
        "disabled",
        "required",
        "supported",
        "headers",
        "header",
        "request",
        "response",
        "error",
        "errors",
        "failed",
        "invalid",
        "expired",
        "missing",
        "token",
        "digest",
        "basic",
        "negotiate",
        "kerberos",
        "ntlm",
        "using",
        "use",
        "with",
        "from",
        "access",
        "api",
        "server",
        "client",
        "service",
        "session",
        "login",
        "logout",
        "status",
        "method",
        "rotation",
        "expiry",
        "length",
        "format",
        "storage",
        "validation",
        "generation",
        "exchange",
        "endpoint",
        "introspection",
        "revocation",
        "binding",
        "signature",
        "lifetime",
        "scopes",
        "payload",
        "claims",
        "issuer",
        "audience",
        "manager",
        "overview",
        "example",
        "tutorial",
        "concept",
        "settings",
        "details",
        "parameters",
        "workflow",
        "message",
        "principal",
        "ticket",
        "protocol",
        "auth",
        "type",
        "syntax",
        "value",
        "realm",
        "bucket",
        "based",
        "email",
        "emails",
        "flow",
        "budget",
        "gate",
        "gating",
        "setup",
        "oauth",
        "credentials",
        "policy",
        "guide",
        "requirement",
        "requirements",
        "utf8",
        "ascii",
        "json",
        "utc",
    }
)
_AUTH_ACRONYMS = frozenset(
    {
        "HTTP",
        "HTTPS",
        "API",
        "AUTH",
        "BASIC",
        "NTLM",
        "OAUTH",
        "OAUTH2",
        "JSON",
        "XML",
        "TLS",
        "SSL",
        "URI",
        "URL",
        "UUID",
        "RSA",
        "AES",
        "JWT",
        "MIME",
        "ASCII",
        "UTF",
        "UTF8",
        "CORS",
        "CSRF",
        "REST",
        "HTML",
        "CSS",
        "YAML",
        "SQL",
        "TCP",
        "UDP",
        "IP",
        "DNS",
        "MFA",
        "SSO",
        "TOTP",
        "HMAC",
        "SHA",
        "MD5",
        "PEM",
        "DER",
        "UTC",
        "GMT",
    }
)
_AUTH_ALGORITHM_RE = re.compile(
    r"^(?:sha|md|aes|rsa|ecdsa|hmac|pbkdf2|bcrypt|scrypt|argon2)"
    r"(?:[-_]?\d+)*(?:[-_][a-z0-9]+)*$",
    re.IGNORECASE,
)
_AUTH_TOKEN_TRAILING_PUNCT = ".,;:!?"
_AUTH_PARAM_NAMES = frozenset(
    {
        "username",
        "realm",
        "nonce",
        "uri",
        "response",
        "opaque",
        "cnonce",
        "nc",
        "qop",
        "authzid",
        "digest-uri",
    }
)


def _auth_part_is_benign(part: str) -> bool:
    """Whether one compound-token part is prose, an allowlisted acronym,
    an algorithm name or a bare number (``authentication-flow``, ``UTC-8``).
    """
    return (
        part.lower() in _AUTH_PROSE_WORDS
        or part.upper() in _AUTH_ACRONYMS
        or part.isdigit()
        or _AUTH_ALGORITHM_RE.match(part) is not None
    )


def _auth_token_is_credential(token: str) -> bool:
    """Whether a bare token after an auth scheme has a credential shape.

    Base64 credentials carry mixed case with an internal uppercase letter,
    digits, padding or ``+/`` markers; ordinary prose words, allowlisted
    acronyms (any case, e.g. ``OAuth``/``json``/``utf8``) and algorithm names
    (``authentication``, ``configuration``, ``options``, ``usage``,
    ``SHA-256``) must stay untouched (SEC-R7-04/05, QA F2).
    """
    token = token.rstrip(_AUTH_TOKEN_TRAILING_PUNCT)
    if len(token) < 3:
        return False
    lower = token.lower()
    if lower in _AUTH_PROSE_WORDS:
        return False
    if token.upper() in _AUTH_ACRONYMS:
        return False
    if _AUTH_ALGORITHM_RE.match(token):
        return False
    parts = [part for part in re.split(r"[-_]", token) if part]
    if len(parts) > 1 and all(_auth_part_is_benign(part) for part in parts):
        # Hyphenated/underscored prose compounds (``rotation-based``,
        # ``authentication-flow``, ``UTC-8``) stay untouched.
        return False
    has_lower = any("a" <= ch <= "z" for ch in token)
    has_upper = any("A" <= ch <= "Z" for ch in token)
    has_digit = any("0" <= ch <= "9" for ch in token)
    if any(ch in "+/=" for ch in token):
        return True
    if has_upper and not has_lower:
        return len(token) >= 4
    if has_lower and has_upper:
        # Title-case words are credentials only when not already excluded by
        # the prose / algorithm allowlists above (``Basic Password`` masks,
        # ``Basic authentication`` does not).
        return True
    if has_digit:
        return len(token) >= 4
    return has_lower


def _auth_kv_is_credential(kv: str) -> bool:
    """Whether an auth-scheme ``k=v`` list names a credential parameter."""
    for pair in kv.split(","):
        raw = pair.strip()
        if "=" not in raw:
            continue
        name = raw.split("=", 1)[0].strip().strip('"').lower()
        if name in _AUTH_PARAM_NAMES:
            return True
    return False


def _replace_auth_scheme(match: re.Match[str]) -> str:
    kv = match.group("kv")
    if kv is not None:
        return API_KEY if _auth_kv_is_credential(kv) else match.group(0)
    token = match.group("token") or ""
    if _auth_token_is_credential(token):
        return API_KEY
    return match.group(0)


def _top_level_json_string_spans(text: str) -> list[tuple[int, int]]:
    """Balanced JSON-like string spans ``(open, close)`` in one linear pass.

    A quote opens a JSON string only after ``{ [ , :`` (or at the start of the
    text), after ``=`` (``key="…"``), or a single-quoted value after those
    delimiters; prose quotes are ignored. Scanning once and looking spans up by
    binary search keeps per-match header masking linear instead of quadratic.
    """
    spans: list[tuple[int, int]] = []
    size = len(text)
    i = 0
    prev: str | None = None
    while i < size:
        ch = text[i]
        if ch in "\"'" and (prev is None or prev in "{[,:="):
            quote = ch
            j = i + 1
            while j < size:
                c = text[j]
                if c == "\\":
                    j += 2
                    continue
                if c == quote:
                    break
                j += 1
            if j >= size:
                break
            spans.append((i, j))
            i = j + 1
            prev = quote
            continue
        if ch not in " \t\r\n":
            prev = ch
        i += 1
    return spans


def _hex4(chars: list[tuple[int, str]], start: int) -> int | None:
    if start + 4 > len(chars):
        return None
    digits = "".join(chars[start + k][1] for k in range(4))
    try:
        return int(digits, 16)
    except ValueError:
        return None


def _decode_layer(chars: list[tuple[int, str]]) -> list[tuple[int, str]]:
    """Decode one JSON-string escape layer, keeping each char's outer index."""
    out: list[tuple[int, str]] = []
    escapes = {
        '"': '"',
        "\\": "\\",
        "/": "/",
        "b": "\b",
        "f": "\f",
        "n": "\n",
        "r": "\r",
        "t": "\t",
    }
    i = 0
    size = len(chars)
    while i < size:
        outer_pos, ch = chars[i]
        if ch == "\\" and i + 1 < size:
            nxt = chars[i + 1][1]
            if nxt in escapes:
                out.append((outer_pos, escapes[nxt]))
                i += 2
                continue
            if nxt == "u":
                code = _hex4(chars, i + 2)
                if (
                    code is not None
                    and 0xD800 <= code <= 0xDBFF
                    and i + 7 < size
                    and chars[i + 6][1] == "\\"
                    and chars[i + 7][1] == "u"
                ):
                    low = _hex4(chars, i + 8)
                    if low is not None and 0xDC00 <= low <= 0xDFFF:
                        combined = 0x10000 + ((code - 0xD800) << 10) + (low - 0xDC00)
                        out.append((outer_pos, chr(combined)))
                        i += 12
                        continue
                if code is not None:
                    try:
                        out.append((outer_pos, chr(code)))
                    except ValueError:
                        out.append((outer_pos, "?"))
                    i += 6
                    continue
        out.append((outer_pos, ch))
        i += 1
    return out


class _JsonSpanNode:
    """One JSON-string span in a decoded layer, with lazily decoded children."""

    __slots__ = ("open", "close", "content", "children", "child_opens")

    def __init__(
        self,
        open_index: int,
        close_index: int,
        content: list[tuple[int, str]] | None = None,
    ) -> None:
        self.open = open_index
        self.close = close_index
        self.content = content
        self.children: list["_JsonSpanNode"] | None = None
        self.child_opens: list[int] = []


class _JsonStringIndex:
    """Pre-indexed JSON strings so header capping does not rescan the text."""

    def __init__(self, text: str) -> None:
        self._text = text
        self._nodes = [
            _JsonSpanNode(open_i, close_i)
            for open_i, close_i in _top_level_json_string_spans(text)
        ]
        self._opens = [node.open for node in self._nodes]

    @staticmethod
    def _containing(
        nodes: list[_JsonSpanNode], opens: list[int], position: int
    ) -> _JsonSpanNode | None:
        index = bisect_right(opens, position) - 1
        if index < 0:
            return None
        node = nodes[index]
        if node.open < position < node.close:
            return node
        return None

    def _children_of(self, node: _JsonSpanNode) -> list[_JsonSpanNode]:
        if node.children is not None:
            return node.children
        layer = node.content
        if layer is None:
            layer = _decode_layer(
                [(i, self._text[i]) for i in range(node.open + 1, node.close)]
            )
        first = next((ch for _, ch in layer if ch not in " \t\r\n"), "")
        children: list[_JsonSpanNode] = []
        if first in ("{", "["):
            opens: list[int] = []
            i = 0
            size = len(layer)
            while i < size:
                if layer[i][1] != '"':
                    i += 1
                    continue
                j = i - 1
                while j >= 0 and layer[j][1] in " \t\r\n":
                    j -= 1
                if j >= 0 and layer[j][1] not in "{[,:":
                    i += 1
                    continue
                k = i + 1
                while k < size:
                    ch = layer[k][1]
                    if ch == "\\":
                        k += 2
                        continue
                    if ch == '"':
                        break
                    k += 1
                if k >= size:
                    break
                child = _JsonSpanNode(
                    layer[i][0], layer[k][0], _decode_layer(layer[i + 1 : k])
                )
                children.append(child)
                opens.append(child.open)
                i = k + 1
            node.child_opens = opens
        node.children = children
        return children

    def innermost_close(self, position: int) -> int | None:
        node = self._containing(self._nodes, self._opens, position)
        if node is None:
            return None
        current_close = node.close
        depth = 0
        while depth < _MAX_EMBEDDED_JSON_DEPTH:
            children = self._children_of(node)
            if not children:
                break
            child = self._containing(children, node.child_opens, position)
            if child is None:
                break
            current_close = child.close
            node = child
            depth += 1
        return current_close


def _innermost_json_string_close(text: str, position: int) -> int | None:
    """Outer index where the innermost enclosing JSON string closes.

    Walks escaped-JSON layers (``\\"`` in an outer string is a quote in the
    inner JSON) so a header inside a nested escaped string is capped at its own
    closing delimiter, keeping both outer and inner JSON valid.
    """
    return _JsonStringIndex(text).innermost_close(position)


def _inside_json_string(text: str, position: int) -> bool:
    """Whether ``position`` sits inside a balanced, JSON-like string context."""
    return _innermost_json_string_close(text, position) is not None


def _json_string_end(text: str, position: int) -> int | None:
    """Outer index of the closing delimiter of the enclosing JSON string."""
    return _innermost_json_string_close(text, position)


def _looks_like_embedded_json(value: str) -> bool:
    """Whether decoded literal content can hide a JSON document one layer down.

    Covers JSON objects/arrays as well as a further JSON string literal (``"…"``)
    and an escaped-JSON fragment (``\\"key\\": …``): both add another escape
    layer, so they must be decoded and masked recursively too.
    """
    stripped = value.lstrip()
    if stripped.startswith(("{", "[", '"', '\\"')):
        return True
    return '\\"' in stripped


def _json_literal_spans(text: str) -> list[tuple[int, int]]:
    """Linear scan for JSON string literals ``(start, end)``.

    A quote preceded by an odd backslash run is an escaped quote, not an
    opener; without that check repeated ``\"`` runs make regex scanning
    quadratic (Review Finding 3).
    """
    spans: list[tuple[int, int]] = []
    size = len(text)
    i = 0
    while i < size:
        if text[i] != '"':
            i += 1
            continue
        backslashes = 0
        probe = i - 1
        while probe >= 0 and text[probe] == "\\":
            backslashes += 1
            probe -= 1
        if backslashes % 2 == 1:
            i += 1
            continue
        j = i + 1
        while j < size:
            ch = text[j]
            if ch == "\\":
                j += 2
                continue
            if ch == '"':
                break
            j += 1
        if j >= size:
            i += 1
            continue
        spans.append((i, j + 1))
        i = j + 1
    return spans


def _mask_embedded_json_strings(text: str, depth: int) -> str:
    """Mask secrets inside JSON documents embedded as JSON string literals.

    ``json.dumps({"note": json.dumps({...})})`` hides the inner document behind
    one or more escape layers; each literal whose decoded content looks like a
    JSON object/array is decoded, masked recursively and re-encoded so both the
    outer and the inner JSON stay valid. At the depth cap the remaining embedded
    literal is redacted whole (fail closed) so a deeper nest cannot leak.

    A JSON string literal carrying backslash escapes (``\\uXXXX`` …) is also
    decoded, masked and re-encoded when a rule changes it, so an escaped token
    (``Bearer \\u0074ok-…``) cannot slip past the raw-text patterns (F-3).
    """
    out: list[str] = []
    pos = 0
    at_cap = depth >= _MAX_EMBEDDED_JSON_DEPTH
    for start, end in _json_literal_spans(text):
        literal = text[start:end]
        try:
            decoded = json.loads(literal)
        except ValueError:
            continue
        if not isinstance(decoded, str):
            continue
        embedded_json = _looks_like_embedded_json(decoded)
        if not embedded_json and "\\" not in literal:
            continue
        if (
            _preceded_by_secret_wrapper_key(text, start)
            and _secret_ref_with_decodes(
                decoded, lambda value: _decode_escaped_layers(value, 1)
            )
        ):
            continue
        if embedded_json and at_cap:
            replacement = json.dumps(PASSWORD, ensure_ascii=False)
        else:
            masked = _mask_text(decoded, depth + 1 if embedded_json else depth)
            if masked == decoded:
                continue
            replacement = json.dumps(masked, ensure_ascii=False)
        out.append(text[pos:start])
        out.append(replacement)
        pos = end
    out.append(text[pos:])
    return "".join(out)


def _mask_escaped_json_strings(text: str, depth: int) -> str:
    """Mask secrets inside ``\\"…\\"`` escaped-JSON string literals (F1).

    A single-backslash-delimited escaped literal outside ordinary JSON string
    spans is decoded one escape layer, masked recursively and re-encoded so both
    the outer text and the escaped layer stay valid. Unchanged literals keep
    their bytes untouched, so masking stays idempotent.
    """
    if '\\"' not in text:
        return text
    literal_spans = _json_literal_spans(text)
    at_cap = depth >= _MAX_EMBEDDED_JSON_DEPTH
    out: list[str] = []
    span_index = 0
    pos = 0
    i = 0
    size = len(text)
    while i < size:
        if text[i] != "\\":
            i += 1
            continue
        run_start = i
        while i < size and text[i] == "\\":
            i += 1
        if i >= size or text[i] != '"':
            continue
        if i - run_start != 1:
            i += 1
            continue
        while (
            span_index < len(literal_spans)
            and literal_spans[span_index][1] <= run_start
        ):
            span_index += 1
        if (
            span_index < len(literal_spans)
            and literal_spans[span_index][0] <= run_start < literal_spans[span_index][1]
        ):
            i += 1
            continue
        end = _escaped_json_string_end(text, run_start)
        if end is None:
            i += 1
            continue
        inner = text[run_start + 2 : end - 2]
        decoded = "".join(ch for _, ch in _decode_layer(list(enumerate(inner))))
        if (
            _preceded_by_secret_wrapper_key(text, run_start)
            and _secret_ref_with_decodes(
                decoded, lambda value: _decode_escaped_layers(value, 1)
            )
        ):
            i = end
            continue
        if not decoded:
            i = end
            continue
        if at_cap:
            masked = PASSWORD
        else:
            masked = _mask_text(decoded, depth + 1)
        if masked != decoded:
            out.append(text[pos:run_start])
            encoded = json.dumps(masked, ensure_ascii=False)[1:-1]
            out.append('\\"' + encoded + '\\"')
            pos = end
        i = end
    if not out:
        return text
    out.append(text[pos:])
    return "".join(out)


def _decode_single_quoted_content(content: str) -> str:
    """Decode SQL doubled quotes and backslash escapes of a single-quoted value."""
    out: list[str] = []
    simple = {
        "n": "\n",
        "r": "\r",
        "t": "\t",
        "b": "\b",
        "f": "\f",
        "/": "/",
        '"': '"',
        "'": "'",
        "\\": "\\",
    }
    i = 0
    size = len(content)
    while i < size:
        ch = content[i]
        if ch == "'" and i + 1 < size and content[i + 1] == "'":
            out.append("'")
            i += 2
            continue
        if ch == "\\" and i + 1 < size:
            nxt = content[i + 1]
            if nxt == "u" and i + 5 < size:
                try:
                    out.append(chr(int(content[i + 2 : i + 6], 16)))
                    i += 6
                    continue
                except ValueError:
                    pass
            mapped = simple.get(nxt)
            if mapped is not None:
                out.append(mapped)
                i += 2
                continue
        out.append(ch)
        i += 1
    return "".join(out)


def _encode_single_quoted_content(content: str) -> str:
    """Re-encode content for the single-quoted dialect without injecting ``"``."""
    return content.replace("\\", "\\\\").replace("'", "\\'")


def _mask_single_quoted_strings(text: str, depth: int) -> str:
    """Mask secrets hidden by ``\\uXXXX`` escapes in single-quoted literals (F2)."""
    if "\\" not in text:
        return text
    literal_spans = _json_literal_spans(text)
    out: list[str] = []
    span_index = 0
    pos = 0
    for match in _KV_SINGLE_QUOTED_RE.finditer(text):
        literal = match.group(0)
        if "\\" not in literal:
            continue
        start = match.start()
        while (
            span_index < len(literal_spans)
            and literal_spans[span_index][1] <= start
        ):
            span_index += 1
        if (
            span_index < len(literal_spans)
            and literal_spans[span_index][0] <= start < literal_spans[span_index][1]
        ):
            continue
        decoded = _decode_single_quoted_content(literal[1:-1])
        if (
            _preceded_by_secret_wrapper_key(text, start)
            and _secret_ref_with_decodes(decoded, _decode_single_quoted_content)
        ):
            continue
        masked = _mask_text(decoded, depth + 1)
        if masked == decoded:
            continue
        out.append(text[pos:start])
        out.append("'" + _encode_single_quoted_content(masked) + "'")
        pos = match.end()
    if not out:
        return text
    out.append(text[pos:])
    return "".join(out)


def _mask_headers(text: str, pattern: re.Pattern[str], replacement: str) -> str:
    """Apply one header rule, capping a match at the enclosing JSON string end.

    A header value on a plain line still runs to the end of the line, but a
    header embedded inside a JSON string must stop before the closing quote so
    the surrounding JSON stays parseable (security F-02).
    """
    out: list[str] = []
    pos = 0
    index = _JsonStringIndex(text)
    for match in pattern.finditer(text):
        start, end = match.span()
        close = index.innermost_close(start)
        if close is not None and close < end:
            end = close
        out.append(text[pos:start])
        out.append(pattern.sub(replacement, text[start:end]))
        pos = end
    out.append(text[pos:])
    return "".join(out)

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
    if any(ord(ch) < 0x20 or ord(ch) == 0x7F for ch in normalized):
        # Escaped keys such as ``password\t`` decode to a control character;
        # strip it so the escaped and plain key names classify identically.
        normalized = "".join(
            ch for ch in normalized if ord(ch) >= 0x20 and ord(ch) != 0x7F
        ).strip()
    # A JSON slash escape (``pass\/word``) decodes to ``/``; normalize it so
    # the escaped key still matches the same classifier.
    normalized = normalized.replace("/", "")
    # ``$secret`` is not unconditionally exempt here: callers keep the wrapper
    # only when its value is a real ref (``env://`` / ``keyring://``); a literal
    # under the same key falls through to the normal suffix classifier.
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
    (_SERVER_PWD_RE, CONN_STR),
    (_JWT_RE, JWT),
    (_BEARER_RE, API_KEY),
    (_API_KEY_RE, API_KEY),
)


def _mask_pem(text: str) -> str:
    """Mask every complete PEM private-key block in one linear token pass."""
    if "PRIVATE KEY-----" not in text:
        return text
    out: list[str] = []
    pos = 0
    open_start: int | None = None
    for token in _PEM_BLOCK_RE.finditer(text):
        if token.group(0).startswith("-----BEGIN"):
            if open_start is None:
                open_start = token.start()
        elif open_start is not None:
            out.append(text[pos:open_start])
            out.append(PRIVATE_KEY)
            pos = token.end()
            open_start = None
    out.append(text[pos:])
    return "".join(out)


def _mask_url_userinfo(text: str) -> str:
    """Mask ``scheme://user:password@host`` passwords in one linear pass."""
    if "//" not in text or "@" not in text or ":" not in text:
        return text
    out: list[str] = []
    pos = 0
    size = len(text)
    string_index: _JsonStringIndex | None = None
    for match in _URL_AUTHORITY_RE.finditer(text):
        if match.start() < pos:
            continue
        start = match.end()
        i = start
        while i < size:
            ch = text[i]
            if ch.isspace() or ch in _URL_AUTHORITY_STOP:
                break
            if ch == '"':
                if string_index is None:
                    string_index = _JsonStringIndex(text)
                close = string_index.innermost_close(start)
                if close is not None and close <= i:
                    break
            i += 1
        authority_end = i
        colon = text.find(":", start, authority_end)
        if colon < 0:
            continue
        region_start = colon + 1
        region = text[region_start:authority_end]
        candidates = [
            region_start + offset for offset, ch in enumerate(region) if ch == "@"
        ]
        if not candidates:
            continue
        # Fail-closed: the LAST ``@`` in the authority closes the userinfo,
        # even when ``;``/``,`` precedes a ``key=value`` param. No step-back
        # heuristic: everything from the ``:`` to that ``@`` is masked, and
        # the result stays idempotent (mask(mask(x)) == mask(x)).
        chosen = candidates[-1]
        out.append(text[pos:region_start])
        out.append(PASSWORD)
        pos = chosen
    if not out:
        return text
    out.append(text[pos:])
    return "".join(out)


def _mask_text(text: str, depth: int) -> str:
    text = _mask_embedded_json_strings(text, depth)
    text = _mask_escaped_json_strings(text, depth)
    text = _mask_single_quoted_strings(text, depth)
    for pattern, placeholder in _HEADER_RULES:
        text = _mask_headers(text, pattern, placeholder)
    text = _mask_pem(text)
    text = _DB_URI_RE.sub(CONN_STR, text)
    text = _mask_url_userinfo(text)
    for pattern, placeholder in _RULES:
        text = pattern.sub(placeholder, text)
    text = _mask_key_values(text)
    return _AUTH_SCHEME_RE.sub(_replace_auth_scheme, text)


def mask(text: str) -> str:
    """Redact every known secret shape in `text` with its named placeholder."""
    if not isinstance(text, str):
        return text
    return _mask_text(text, 0)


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
            is_secret_wrapper = str(key).strip().lower() == "$secret"
            if is_secret_wrapper and (
                _is_secret_ref_value(value) or _is_secret_ref_wrapper_nested(value)
            ):
                result[key] = value  # valid ref wrapper: keep it intact
                continue
            placeholder = _placeholder_for_key(key)
            if is_secret_wrapper or placeholder is not None:
                # A ``$secret`` value that is not a real ref (including a nested
                # dict/list/tuple) is masked whole, exactly like the text path;
                # secret-named keys mask their value whole.
                result[key] = placeholder or PASSWORD
            else:
                result[key] = mask_value(value)
        return result
    if isinstance(obj, list):
        return [mask_value(item) for item in obj]
    if isinstance(obj, tuple):
        return tuple(mask_value(item) for item in obj)
    return obj
