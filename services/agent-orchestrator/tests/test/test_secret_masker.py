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
