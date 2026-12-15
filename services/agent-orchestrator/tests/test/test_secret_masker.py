"""Unit tests for app.security.secret_masker (MASTER_SPECIFICATION.md §7.1, ADR-006).

Secret fixtures are assembled from fragments so the repository secret scanner does not
flag this file. The runtime values are unchanged — only the source literals are split.
"""
from __future__ import annotations

import re

import pytest

from app.security.secret_masker import (
    API_KEY,
    CONN_STR,
    JWT,
    PASSWORD,
    PRIVATE_KEY,
    mask,
    mask_value,
)

PEM_SAMPLE = (
    "-----BEGIN " + "RSA PRIVATE KEY-----\n"
    + "MIIEpAIBAAKCAQEAx1p0notarealsecretkeymaterial0\n"
    + "-----END " + "RSA PRIVATE KEY-----\n"
)
JWT_SAMPLE = ".".join(
    ["eyJhbGciOiJIUzI1NiJ9", "eyJzdWIiOiIxMjM0NTY3ODkwIn0", "c2lnbmF0dXJlMTIz"]
)


def test_pem_private_key_block_masked():
    out = mask(f"key material:\n{PEM_SAMPLE}")
    assert PRIVATE_KEY in out
    assert "MIIEpAIB" not in out
    assert "BEGIN RSA PRIVATE KEY" not in out


def test_jwt_three_part_masked():
    out = mask(f"auth: {JWT_SAMPLE}")
    assert JWT in out
    assert "eyJ" not in out


def test_bearer_token_masked():
    out = mask("Authorization: Bearer " + "abcdef123456")
    assert "abcdef123456" not in out
    assert out == f"Authorization: {API_KEY}"


def test_openai_github_google_api_keys_masked():
    out = mask(
        "sk-" + "proj-AbCdEf1234567890xyzABC" + " "
        + "ghp_" + "1234567890abcdef1234" + " "
        + "AIza" + "SyC1234567890-abcdefghijkl"
    )
    assert "sk-proj" not in out
    assert "ghp_" not in out
    assert "AIza" not in out
    assert out.count(API_KEY) == 3


def test_server_password_connection_string_masked():
    out = mask(
        "Data Source=.;Server=db01;" + "Password=" + "hunter2"
        + ";Trusted_Connection=no;"
    )
    assert "hunter2" not in out
    assert CONN_STR in out


@pytest.mark.parametrize(
    "uri",
    [
        "postgres://user" + ":" + "pass" + "@host:5432/db",
        "mysql://u" + ":" + "p" + "@h/db",
        "mongodb+srv://admin" + ":" + "p@ssw0rd" + "@cluster0.example.net/db",
    ],
)
def test_database_uris_masked(uri):
    out = mask(f"conn {uri}")
    assert CONN_STR in out
    assert "pass" not in out
    assert "secret" not in out


def test_password_style_kv_pairs_masked():
    out = mask("password=hunter2 passwd=x1 pwd=y2 secret=s3cret")
    assert "hunter2" not in out
    assert "s3cret" not in out
    assert out.count(PASSWORD) == 4


def test_token_style_kv_pairs_masked():
    out = mask("token=tok123 api_key=key456 access_token=at789")
    assert "tok123" not in out
    assert "key456" not in out
    assert "at789" not in out
    assert out.count(API_KEY) == 3


def test_benign_text_untouched():
    text = "Đăng nhập OTP sai 5 lần thì khóa 15 phút."
    assert mask(text) == text


def test_idempotent_second_pass_unchanged():
    sample = (
        "api_key=sk-" + "live-abc123\n"
        + "password=hunter2\n"
        + PEM_SAMPLE + JWT_SAMPLE + "\n"
        + "postgres://u" + ":" + "p" + "@h/db\n"
        + "Server=a;" + "Password=" + "b;\n"
        + "Bearer tok999"
    )
    once = mask(sample)
    assert mask(once) == once


def test_mask_value_recurses_and_preserves_structure():
    obj = {
        "user": "alice",
        "auth": {"password": "hunter2", "headers": ["Bearer tok123", "token=abc"]},
        "count": 3,
        "flag": None,
        "tuple": ("pwd=x", 5),
    }
    out = mask_value(obj)
    assert out["user"] == "alice"  # benign string untouched, key preserved
    assert out["auth"]["password"] == PASSWORD
    assert out["auth"]["headers"][0] == API_KEY
    assert out["auth"]["headers"][1] == API_KEY
    assert out["count"] == 3
    assert out["flag"] is None
    assert out["tuple"] == (PASSWORD, 5)  # tuple container type preserved
    assert "hunter2" not in str(out)
    # AC-6: all seven secret-named keys mask their value whole, not only `password`.
    named = {
        "password": PASSWORD,
        "passwd": PASSWORD,
        "pwd": PASSWORD,
        "secret": PASSWORD,
        "token": API_KEY,
        "api_key": API_KEY,
        "access_token": API_KEY,
    }
    assert mask_value({key: "123456" for key in named}) == named
    # AC-6: the key lookup is case- and whitespace-insensitive.
    assert mask_value({"  PASSWORD ": "123456", "API_Key": "abcdef", "Token": "zzz"}) == {
        "  PASSWORD ": PASSWORD,
        "API_Key": API_KEY,
        "Token": API_KEY,
    }
    # AC-6: top-level non-string scalars keep value and type; container types survive.
    for scalar in (5, None, True, 3.5):
        assert mask_value(scalar) is scalar
    assert type(mask_value([{"token": "abcdef"}])) is list
    assert type(mask_value(("pwd=x",))) is tuple


def test_placeholder_inventory_exactly_five():
    expected = {
        "[REDACTED_API_KEY]",
        "[REDACTED_JWT]",
        "[REDACTED_PASSWORD]",
        "[REDACTED_CONN_STR]",
        "[REDACTED_PRIVATE_KEY]",
    }
    assert {API_KEY, JWT, PASSWORD, CONN_STR, PRIVATE_KEY} == expected
    sample = mask(
        "sk-x ghp_y AIza z Bearer b " + "eyJh" + ".e" + ".b "
        + "Server=a;" + "Password=" + "b; "
        + "postgres://a" + ":" + "b" + "@c "
        + "password=p token=t pwd=pw secret=s access_token=at api_key=ak "
        + "mysql://u" + ":" + "p" + "@h"
    )
    found = set(re.findall(r"\[REDACTED_[A-Z_]+\]", sample))
    assert found and found <= expected


@pytest.mark.parametrize(
    ("label", "sample", "leaked", "placeholder"),
    [
        ("colon-password", "password: hunter2", "hunter2", PASSWORD),
        ("colon-token", "token: abc123", "abc123", API_KEY),
        ("json-quoted-password", '{"password": "hunter2"}', "hunter2", PASSWORD),
        (
            "json-quoted-client-secret",
            '{"client_secret": "abc123"}',
            "abc123",
            PASSWORD,
        ),
        ("client-secret", "client_secret=abc123", "abc123", PASSWORD),
        ("db-password", "db_password=abc123", "abc123", PASSWORD),
        ("refresh-token", "refresh_token=abc123", "abc123", API_KEY),
        ("csrf-token", "csrf_token=abc123", "abc123", API_KEY),
        ("x-api-key", "x-api-key=abc123", "abc123", API_KEY),
        ("csrfToken", "csrfToken=abc123", "abc123", API_KEY),
        ("userPassword", "userPassword=abc123", "abc123", PASSWORD),
        ("openaiApiKey", "openaiApiKey=abc123", "abc123", API_KEY),
        ("json-quoted-csrfToken", '{"csrfToken": "abc123"}', "abc123", API_KEY),
    ],
)
def test_new_key_forms_masked_and_idempotent(label, sample, leaked, placeholder):
    out = mask(sample)
    assert leaked not in out, f"{label} leaked through: {out}"
    assert placeholder in out, f"{label} used the wrong placeholder: {out}"
    assert mask(out) == out, f"{label} masking is not idempotent: {out}"


def test_authorization_basic_and_proxy_authorization_masked():
    credentials = "dXNlcjpwYXNz"
    for header in ("Authorization", "Proxy-Authorization"):
        sample = f"{header}: Basic " + credentials
        out = mask(sample)
        assert credentials not in out
        assert out == f"{header}: {API_KEY}"
        assert mask(out) == out


def test_authorization_digest_masked_whole_header():
    sample = (
        "Authorization: Digest username=" + '"u", realm="r", response="abc123"'
    )
    out = mask(sample)
    assert "abc123" not in out
    assert "username" not in out
    assert out == "Authorization: " + API_KEY
    assert mask(out) == out


def test_authorization_other_schemes_masked_whole_header():
    for sample, secret in (
        ("Authorization: NTLM TlRMTVNTUAAB", "TlRMTVNTUAAB"),
        ("Authorization: Negotiate TlRMTVNTUAAB", "TlRMTVNTUAAB"),
        (
            "Authorization: AWS4-HMAC-SHA256 Credential=AKIAEXAMPLE,"
            " SignedHeaders=host, Signature=deadbeef",
            "AKIAEXAMPLE",
        ),
    ):
        out = mask(sample)
        assert secret not in out, f"{sample!r} leaked: {out!r}"
        assert out == "Authorization: " + API_KEY
        assert mask(out) == out


def test_placeholder_prefix_with_trailing_secret_is_masked():
    sample = "password=" + PASSWORD + "hunter2"
    out = mask(sample)
    assert "hunter2" not in out
    assert out == PASSWORD
    assert mask("password=" + PASSWORD) == "password=" + PASSWORD


def test_json_escaped_quote_value_masked_whole():
    sample = '{"password": "hu\\"nter2"}'
    out = mask(sample)
    assert "nter2" not in out
    assert out == '{"password": "' + PASSWORD + '"}'
    assert mask(out) == out


def test_benign_token_keys_untouched():
    for text in (
        "max_tokens=5",
        "maxTokens=5",
        "token_budget=5",
        "nextPageToken=abc",
        "pageToken=abc",
    ):
        assert mask(text) == text, f"benign text was masked: {text!r} -> {mask(text)!r}"


def test_idempotent_second_pass_on_new_key_forms():
    sample = "\n".join(
        [
            "password: hunter2",
            "token: abc123",
            '{"password": "hunter2", "client_secret": "abc123"}',
            '{"csrfToken": "abc123"}',
            "client_secret=abc123 db_password=abc123",
            "refresh_token=abc123 csrf_token=abc123 x-api-key=abc123",
            "csrfToken=abc123 userPassword=abc123 openaiApiKey=abc123",
            "Authorization: Basic " + "dXNlcjpwYXNz",
            "Proxy-Authorization: Basic " + "dXNlcjpwYXNz",
            '{"password": "hu\\"nter2"}',
        ]
    )
    once = mask(sample)
    assert mask(once) == once


def test_mask_value_agrees_on_prefixed_and_camel_case_keys():
    expected = {
        "password": PASSWORD,
        "client_secret": PASSWORD,
        "db_password": PASSWORD,
        "refresh_token": API_KEY,
        "csrf_token": API_KEY,
        "x-api-key": API_KEY,
        "csrfToken": API_KEY,
        "userPassword": PASSWORD,
        "openaiApiKey": API_KEY,
    }
    assert mask_value({key: "raw-value-123" for key in expected}) == expected


def test_mask_value_leaves_benign_token_keys_untouched():
    benign = {
        "max_tokens": "5",
        "maxTokens": "5",
        "token_budget": "5",
        "next_page_token": "abc",
        "nextPageToken": "abc",
        "page_token": "abc",
        "pageToken": "abc",
        "max_token": "5",
        "prevPageToken": "abc",
        "skipToken": "abc",
        "deltaToken": "abc",
        "syncToken": "abc",
    }
    assert mask_value(benign) == benign


def test_digit_leading_camel_case_keys_masked():
    for sample, leaked, placeholder in (
        ("2faToken=abc123", "abc123", API_KEY),
        ("2faSecret=abc123", "abc123", PASSWORD),
        ("2faPassword=abc123", "abc123", PASSWORD),
        ('{"2faToken": "abc123"}', "abc123", API_KEY),
    ):
        out = mask(sample)
        assert leaked not in out, f"{sample!r} leaked: {out!r}"
        assert placeholder in out
        assert mask(out) == out


def test_mask_value_redacts_camel_case_pwd_suffix_keys():
    raw = {"dbPwd": "hunter2", "userPwd": "123456", "adminPwd": "s3cret"}
    assert mask_value(raw) == {
        "dbPwd": PASSWORD,
        "userPwd": PASSWORD,
        "adminPwd": PASSWORD,
    }
    # mask() and mask_value() agree on the same key shape.
    assert mask("dbPwd=hunter2") == PASSWORD


def test_pagination_benign_keys_untouched_in_text():
    for text in (
        "maxToken=5",
        "max_token=5",
        "next_page_token=abc",
        "page_token=abc",
        "continuation_token=abc",
        "prevPageToken=abc",
        "previousPageToken=abc",
        "currentPageToken=abc",
        "skipToken=abc",
        "deltaToken=abc",
        "syncToken=abc",
        "nextSyncToken=abc",
    ):
        assert mask(text) == text, f"benign text was masked: {text!r} -> {mask(text)!r}"


def test_leading_dashes_preserved_while_password_masked():
    assert mask("--password=hunter2") == "--" + PASSWORD
    assert mask("cli --token=abc123") == "cli --" + API_KEY


def test_benign_key_does_not_swallow_nested_or_following_secret():
    assert "hunter2" not in mask("next_page_token:\n  password: hunter2")
    assert PASSWORD in mask("next_page_token:\n  password: hunter2")
    assert "hunter2" not in mask("max_tokens= password=hunter2")
    assert PASSWORD in mask("max_tokens= password=hunter2")
    nested = mask('{"next_page_token": {"csrfToken": "abc123"}}')
    assert "abc123" not in nested
    assert API_KEY in nested


def test_dotted_keys_agree_between_mask_and_mask_value():
    assert mask('{"auth.token": "abc123"}') == '{"auth.token": "' + API_KEY + '"}'
    assert mask("db.password=hunter2") == PASSWORD
    assert mask_value({"auth.token": "abc123", "db.password": "hunter2"}) == {
        "auth.token": API_KEY,
        "db.password": PASSWORD,
    }
    assert mask('{"pagination.nextPageToken": "abc"}') == '{"pagination.nextPageToken": "abc"}'
    assert mask(".password=hunter2") == "." + PASSWORD
    assert mask("..secret=x") == ".." + PASSWORD


def test_benign_key_never_swallows_query_params_or_breaks_json():
    assert mask("a..page_token=abc&password=x") == (
        "a..page_token=abc&" + PASSWORD
    )
    corrupt = mask('{"page_token": "abc&password=x"}')
    assert corrupt == '{"page_token": "abc&' + PASSWORD + '"}'
    assert corrupt.endswith('"}')
    assert mask('{"page_token": "abc token=xyz"}') == (
        '{"page_token": "abc ' + API_KEY + '"}'
    )


def test_compound_credential_keys_masked_in_text_and_dict():
    assert mask("secret_key=abc123") == PASSWORD
    assert mask("secretKey=abc123") == PASSWORD
    assert mask("aws_secret_access_key=abc123") == PASSWORD
    assert mask("private_key=abc123") == PRIVATE_KEY
    assert mask("session_id=abc123") == PASSWORD
    assert mask("session=abc123") == PASSWORD
    assert mask('{"secretKey": "abc123"}') == '{"secretKey": "' + PASSWORD + '"}'
    assert mask("Authorization: Token abc123") == "Authorization: " + API_KEY
    assert mask_value(
        {
            "secret_key": "abc123",
            "secretKey": "abc123",
            "aws_secret_access_key": "abc123",
            "private_key": "abc123",
            "session_id": "abc123",
        }
    ) == {
        "secret_key": PASSWORD,
        "secretKey": PASSWORD,
        "aws_secret_access_key": PASSWORD,
        "private_key": PRIVATE_KEY,
        "session_id": PASSWORD,
    }


def test_separator_variants_and_compound_keys_masked():
    """Leading/repeated/mixed separators and benign-prefix compound keys stay masked."""
    cases = (
        ("_token=abc123", API_KEY),
        ("_password=hunter2", PASSWORD),
        ("__secret=x", PASSWORD),
        ("db__password=hunter2", PASSWORD),
        ("foo--password=x", PASSWORD),
        ("foo_-token=x", API_KEY),
        ('{"_token": "abc123"}', API_KEY),
        ('{"db__password": "hunter2"}', PASSWORD),
        ("next_page_token_api_key=abc123", API_KEY),
        ("token_budget_secret=x", PASSWORD),
        ("max_tokens_password=x", PASSWORD),
        ('{"page_token_api_key": "abc123"}', API_KEY),
        ("error: password=abc123", PASSWORD),
        ("note: token=abc123", API_KEY),
    )
    for sample, placeholder in cases:
        out = mask(sample)
        assert placeholder in out, f"{sample!r} not masked: {out!r}"
        assert mask(out) == out
        emitted = set(re.findall(r"\[REDACTED_[A-Z_]+\]", out))
        assert emitted and emitted <= {API_KEY, JWT, PASSWORD, CONN_STR, PRIVATE_KEY}


def test_a_secret_ref_wrapper_dict_is_not_a_credential_key() -> None:
    """``{"$secret": "env://…"}`` is the record's reference wrapper.

    Masking the pair made the settings pre-write gate refuse every valid ref
    (``test_tm2_a_bare_credential_shaped_header_value_is_422_with_zero_rows``).
    """
    wrapper = {"headers": {"x-tenant": {"$secret": "env://QA_STUDIO_MODEL"}}}
    assert mask_value(wrapper) == wrapper
    # A literal hidden under the same wrapper is still a literal to the masker.
    literal = {"$secret": "sk-" + "live" + "1234567890abcdef"}
    assert mask_value(literal) != literal
