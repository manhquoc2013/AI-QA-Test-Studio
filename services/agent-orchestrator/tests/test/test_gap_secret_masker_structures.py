"""Gap tests (full-system-review-20261217): SecretMasker on structured JSON and edge inputs.

Covers behaviors not exercised by ``test_secret_masker.py``: a secret-named key whose
value is an object or array (pre-LLM ``mask`` called on a JSON string), single-quoted
key/value pairs, idempotence on structured payloads, benign token-named keys and
secret-reference wrappers.
"""
from __future__ import annotations

import json
from time import perf_counter

from app.security.secret_masker import (
    API_KEY,
    CONN_STR,
    PASSWORD,
    PRIVATE_KEY,
    mask,
    mask_value,
)


def test_secret_named_key_with_nested_object_does_not_leak_or_corrupt_json():
    source = '{"password": {"hint": "hunter2"}}'
    out = mask(source)
    assert "hunter2" not in out
    parsed = json.loads(out)
    assert parsed["password"] == PASSWORD


def test_secret_named_key_with_array_redacts_every_element_and_keeps_json():
    source = '{"token": ["abc123", "def456"]}'
    out = mask(source)
    assert "abc123" not in out
    assert "def456" not in out
    parsed = json.loads(out)
    assert parsed["token"] == API_KEY


def test_single_quoted_kv_pair_stays_leak_free_and_parseable():
    out = mask("'password': 'hunter2'")
    assert "hunter2" not in out
    assert PASSWORD in out
    # The single-quoted dialect must not be broken by injecting a double quote.
    assert '"' not in out


def test_mask_value_masks_whole_secret_containers():
    assert mask_value({"password": {"hint": "hunter2"}}) == {"password": PASSWORD}
    assert mask_value({"token": ["abc123", "def456"]}) == {"token": API_KEY}


def test_nested_secret_under_benign_json_key_is_masked_and_benign_kept():
    source = '{"config": {"password": "hunter2", "name": "ok"}}'
    out = mask(source)
    assert "hunter2" not in out
    parsed = json.loads(out)
    assert parsed["config"]["password"] == PASSWORD
    assert parsed["config"]["name"] == "ok"


def test_secret_ref_wrapper_is_preserved():
    source = '{"$secret": "env://QA_GAP_TOKEN"}'
    assert mask(source) == source


def test_benign_token_named_json_keys_are_not_masked():
    source = (
        '{"next_page_token": "abc123", "pageToken": "def456",'
        ' "max_tokens": 4096, "token_budget": 100}'
    )
    assert mask(source) == source


def test_query_string_and_authorization_header_forms_redacted():
    out = mask("GET /login?password=hunter2&token=tok123 HTTP/1.1")
    assert "hunter2" not in out and "tok123" not in out
    header = mask("Authorization: Bearer " + "tok-" + "abcdef0123456789")
    assert "tok-abcdef0123456789" not in header
    assert API_KEY in header


def test_mask_is_idempotent_on_structured_forms():
    source = (
        '{"password": "hunter2", "auth": {"token": "tok123"},'
        ' "note": "Authorization: Bearer tok-abcdef0123456789"}'
    )
    once = mask(source)
    assert mask(once) == once


def test_empty_non_string_and_benign_inputs_pass_through_unchanged():
    assert mask("") == ""
    assert mask_value(123) == 123
    assert mask_value(None) is None
    text = "Đăng nhập OTP sai 5 lần thì khóa 15 phút."
    assert mask(text) == text


def test_authorization_header_inside_json_string_keeps_json_parseable():
    source = json.dumps({"note": "Authorization: Bearer " + "tok-" + "abcdef0123456789"})
    out = mask(source)
    assert "tok-abcdef0123456789" not in out
    parsed = json.loads(out)
    assert parsed == {"note": "Authorization: " + API_KEY}


def test_nested_escaped_json_string_secret_is_masked_and_outer_json_stays_valid():
    source = json.dumps({"note": json.dumps({"password": "hunter2"})})
    out = mask(source)
    assert "hunter2" not in out
    parsed = json.loads(out)
    assert "password" in parsed["note"]
    assert PASSWORD in parsed["note"]


def test_single_quoted_escaped_and_doubled_quotes_do_not_leak_tail():
    assert mask("password: 'it\\'s-secret'") == PASSWORD
    assert mask("password: 'abc''def'") == PASSWORD
    # Double-quoted escapes still behave as before.
    assert mask('password: "abc\\"def"') == PASSWORD


def test_url_userinfo_password_is_redacted_and_scheme_user_host_survive():
    source = "https://user:" + "pass" + "@host.example/path?x=1"
    out = mask(source)
    assert "pass" not in out
    assert out == "https://user:" + PASSWORD + "@host.example/path?x=1"
    assert mask("http://user:" + "pass" + "@host/path") == (
        "http://user:" + PASSWORD + "@host/path"
    )


def test_secret_wrapper_only_exempts_real_reference_values():
    masked_dict = mask_value({"$secret": "hunter2"})
    assert "hunter2" not in str(masked_dict)
    assert masked_dict["$secret"] == PASSWORD
    literal_text = '{"$secret": "hunter2"}'
    out_text = mask(literal_text)
    assert "hunter2" not in out_text
    assert PASSWORD in out_text
    assert json.loads(out_text) == {"$secret": PASSWORD}
    for ref in ("env://QA_STUDIO_MODEL", "keyring://svc/key"):
        wrapper = {"$secret": ref}
        assert mask_value(wrapper) == wrapper
        assert mask(json.dumps(wrapper)) == json.dumps(wrapper)


def test_url_userinfo_password_with_at_sign_masks_to_last_at():
    out = mask("http://user:pa@ss@host/path")
    assert out == "http://user:" + PASSWORD + "@host/path"
    assert "ss@host" not in out
    assert "pa@ss" not in out
    encoded = mask("https://user:" + "p%40ss" + "@host.example/path?x=1")
    assert encoded == "https://user:" + PASSWORD + "@host.example/path?x=1"


def test_escaped_json_object_value_keeps_outer_and_inner_json_valid_with_tail():
    source = json.dumps({"note": json.dumps({"password": {"hint": "hunter2"}, "tail": 2})})
    out = mask(source)
    assert "hunter2" not in out
    outer = json.loads(out)
    inner = json.loads(outer["note"])
    assert inner["password"] == PASSWORD
    assert inner["tail"] == 2
    assert mask(out) == out


def test_escaped_json_array_value_is_masked_whole_and_keeps_inner_json_valid():
    source = json.dumps({"note": json.dumps({"token": ["abc123", "def456"], "tail": 2})})
    out = mask(source)
    assert "abc123" not in out
    assert "def456" not in out
    inner = json.loads(json.loads(out)["note"])
    assert inner["token"] == API_KEY
    assert inner["tail"] == 2
    assert mask(out) == out


def test_double_escaped_json_string_secret_is_masked_at_every_level():
    one = json.dumps({"note": json.dumps({"password": "hunter2"})})
    two = json.dumps({"note": json.dumps({"note": json.dumps({"password": "hunter2"})})})
    one_out = mask(one)
    assert "hunter2" not in one_out
    assert json.loads(json.loads(one_out)["note"])["password"] == PASSWORD
    two_out = mask(two)
    assert "hunter2" not in two_out
    outer = json.loads(two_out)
    middle = json.loads(outer["note"])
    innermost = json.loads(middle["note"])
    assert innermost["password"] == PASSWORD
    assert mask(two_out) == two_out
    two_obj = json.dumps(
        {"note": json.dumps({"note": json.dumps({"password": {"hint": "hunter2"}, "tail": 2})})}
    )
    two_obj_out = mask(two_obj)
    assert "hunter2" not in two_obj_out
    deep_obj = json.loads(json.loads(json.loads(two_obj_out)["note"])["note"])
    assert deep_obj["password"] == PASSWORD
    assert deep_obj["tail"] == 2


def test_authorization_header_in_nested_escaped_json_keeps_both_levels_valid():
    token = "tok-" + "abcdef0123456789"
    source = json.dumps({"note": json.dumps({"note": "Authorization: Bearer " + token})})
    out = mask(source)
    assert token not in out
    outer = json.loads(out)
    inner = json.loads(outer["note"])
    assert inner["note"] == "Authorization: " + API_KEY
    assert mask(out) == out


def test_plain_text_odd_quote_before_header_does_not_leak_tail():
    out = mask('he said "hi\nAuthorization: Bearer abc"def')
    assert "abc" not in out
    assert "def" not in out
    assert out == 'he said "hi\nAuthorization: ' + API_KEY


def test_secret_wrapper_non_ref_containers_are_masked_whole():
    for value in ({"hint": "hunter2"}, ["hunter2"], ("hunter2",)):
        masked = mask_value({"$secret": value})
        assert "hunter2" not in str(masked)
        assert masked == {"$secret": PASSWORD}
    for source in ('{"$secret": {"hint": "hunter2"}}', '{"$secret": ["hunter2"]}'):
        out = mask(source)
        assert "hunter2" not in out
        assert json.loads(out) == {"$secret": PASSWORD}
        assert mask(out) == out
    for ref in ("env://QA_STUDIO_MODEL", "keyring://svc/key"):
        wrapper = {"$secret": ref}
        assert mask_value(wrapper) == wrapper
        assert mask(json.dumps(wrapper)) == json.dumps(wrapper)


def test_many_authorization_headers_are_masked_in_linear_time():
    source = "\n".join(
        f"Authorization: Bearer tok-{index:04d}-abcdef0123456789"
        for index in range(2000)
    )
    started = perf_counter()
    out = mask(source)
    elapsed = perf_counter() - started
    assert "tok-0000-abcdef0123456789" not in out
    assert "tok-1999-abcdef0123456789" not in out
    assert API_KEY in out
    assert out.count(API_KEY) == 2000
    assert elapsed < 2.0, elapsed


def test_unterminated_quoted_secret_value_fails_closed():
    samples = [
        '{"password": "hunter2',
        "{\"password\": 'hunter2",
        "'password': 'hunter2",
        "'password': \"hunter2",
        'password: "hunter2',
        "password: 'hunter2",
    ]
    for source in samples:
        out = mask(source)
        assert "hunter2" not in out, source
        assert PASSWORD in out, source
        assert mask(out) == out, source


def _escaped_layers(layers: int) -> str:
    inner = json.dumps({"password": "hunter2"})
    for _ in range(layers):
        inner = json.dumps({"note": inner})
    return inner


def test_escaped_json_deeper_than_depth_cap_does_not_leak_and_outer_json_is_valid():
    for layers in (5, 6, 7):
        source = _escaped_layers(layers)
        out = mask(source)
        assert "hunter2" not in out, layers
        assert mask(out) == out, layers
        value = json.loads(out)
        parsed = 1
        while isinstance(value, dict) and isinstance(value.get("note"), str):
            assert "hunter2" not in value["note"]
            try:
                value = json.loads(value["note"])
            except ValueError:
                break
            parsed += 1
        assert parsed >= 4, layers
        assert PASSWORD in out


def test_json_string_literal_and_escaped_fragment_hidden_in_json_are_masked():
    nested_string = json.dumps({"note": json.dumps(json.dumps({"password": "hunter2"}))})
    out = mask(nested_string)
    assert "hunter2" not in out
    assert mask(out) == out
    outer = json.loads(out)
    inner_text = json.loads(outer["note"])
    assert json.loads(inner_text)["password"] == PASSWORD

    fragment = json.dumps({"note": '\\"password\\": \\"hunter2\\"'})
    fragment_out = mask(fragment)
    assert "hunter2" not in fragment_out
    assert mask(fragment_out) == fragment_out
    note = json.loads(fragment_out)["note"]
    assert "password" in note
    assert PASSWORD in note


def test_url_userinfo_secret_like_username_is_preserved():
    for username in ("token", "api_key", "password"):
        source = "https://" + username + ":secret" + "@host.example/path?x=1"
        out = mask(source)
        assert out == (
            "https://" + username + ":" + PASSWORD + "@host.example/path?x=1"
        ), username
    query = mask("https://token:secret" + "@host.example/path?password=hunter2")
    assert query == (
        "https://token:" + PASSWORD + "@host.example/path?" + PASSWORD
    )


def test_secret_ref_with_colon_or_equals_stays_byte_identical_in_text():
    for ref in (
        "keyring://service/token:abc",
        "keyring://svc/password=abc",
        "env://QA_STUDIO_MODEL",
    ):
        source = '{"$secret": "' + ref + '"}'
        assert mask(source) == source
        assert mask(mask(source)) == source


def test_secret_ref_wrapper_env_namespace_mirrors_parse_secret_ref_policy():
    valid = {"$secret": "env://QA_STUDIO_MODEL"}
    assert mask_value(valid) == valid
    for ref in ("env://OPENAI_API_KEY", "env://QA_ORCH_TOKEN", "env://PATH"):
        wrapper = {"$secret": ref}
        masked = mask_value(wrapper)
        assert masked == {"$secret": PASSWORD}, ref
        assert mask(json.dumps(wrapper)) == json.dumps(masked), ref


def test_url_userinfo_password_masked_for_every_scheme_and_db_uri_kept():
    cases = {
        "ftp://password:hunter2@host": "ftp://password:" + PASSWORD + "@host",
        "ftp://user:secret@host": "ftp://user:" + PASSWORD + "@host",
        "ws://token:secret@host": "ws://token:" + PASSWORD + "@host",
        "wss://token:secret@host": "wss://token:" + PASSWORD + "@host",
        "ldap://admin:pass@host": "ldap://admin:" + PASSWORD + "@host",
    }
    for source, expected in cases.items():
        out = mask(source)
        assert out == expected, source
        assert mask(out) == out, source
    api_key_url = mask("https://api_key=s3cret@host")
    assert "s3cret" not in api_key_url
    assert api_key_url.startswith("https://") and api_key_url.endswith("@host")
    assert mask(api_key_url) == api_key_url
    assert mask("postgres://u:p@h/db") == CONN_STR


def test_json_secret_key_escapes_and_whitespace_are_decoded_before_classification():
    cases = [
        ('{"pass\\u0077ord": "hunter2"}', "hunter2"),
        ('{"\\u0070assword": "hunter2"}', "hunter2"),
        ('{"password ": "s3cr3tValue"}', "s3cr3tValue"),
        ('{" password": "s3cr3tValue"}', "s3cr3tValue"),
        ('{"password\\t": "s3cr3tValue"}', "s3cr3tValue"),
        ('{"\\u0024secret": "hunter2"}', "hunter2"),
        ('{"$secret ": "hunter2"}', "hunter2"),
    ]
    for source, leaked in cases:
        out = mask(source)
        assert leaked not in out, source
        assert PASSWORD in out, source
        parsed = json.loads(out)
        assert list(parsed.values()) == [PASSWORD], source
        assert mask(out) == out, source


def test_escaped_unicode_in_json_string_values_cannot_hide_tokens():
    bearer = '{"note": "Bearer \\u0074ok-abcdef0123456789"}'
    bearer_out = mask(bearer)
    assert "tok-abcdef0123456789" not in bearer_out
    assert "\\u0074" not in bearer_out
    parsed = json.loads(bearer_out)
    assert "tok-abcdef0123456789" not in parsed["note"]
    assert API_KEY in parsed["note"]
    assert mask(bearer_out) == bearer_out

    sk = '{"note": "sk-\\u0061bcdefghijkl"}'
    sk_out = mask(sk)
    assert "abcdefghijkl" not in sk_out
    assert "\\u0061" not in sk_out
    assert json.loads(sk_out)["note"] == API_KEY
    assert mask(sk_out) == sk_out


def test_escaped_json_kv_with_multiple_backslashes_before_quotes_is_masked():
    for run in (2, 3, 4):
        backslashes = "\\" * run
        source = (
            f'{backslashes}"password{backslashes}": '
            f'{backslashes}"hunter2{backslashes}"'
        )
        out = mask(source)
        assert "hunter2" not in out, source
        assert PASSWORD in out, source
        assert mask(out) == out, source

        wrapped = json.dumps({"note": source})
        wrapped_out = mask(wrapped)
        assert "hunter2" not in wrapped_out, (run, wrapped)
        assert PASSWORD in wrapped_out, (run, wrapped)
        assert mask(wrapped_out) == wrapped_out, (run, wrapped)
        assert "hunter2" not in json.loads(wrapped_out)["note"], run


def test_api_key_headers_mask_all_tokens_on_the_line():
    out = mask("x-api-key: Bearer hunter2")
    assert "hunter2" not in out
    assert out == API_KEY
    assert mask(out) == out
    token = mask("x-auth-token: Basic dXNlcjpwYXNz")
    assert "dXNlcjpwYXNz" not in token
    assert token == API_KEY
    assert mask(token) == token


def test_many_unterminated_pem_begin_markers_are_linear():
    marker = "-----BEGIN RSA PRIVATE KEY-----\n"
    started = perf_counter()
    out = mask(marker * 4000)
    elapsed = perf_counter() - started
    assert elapsed < 1.0, elapsed
    assert out == marker * 4000
    real = (
        "-----BEGIN RSA PRIVATE KEY-----\n"
        "MIIEpAIBAAKCAQEAx1p0notarealsecretkeymaterial0\n"
        "-----END RSA PRIVATE KEY-----\n"
    )
    masked = mask("before\n" + real + real + "after")
    assert "MIIEpAIB" not in masked
    assert "BEGIN RSA PRIVATE KEY" not in masked
    assert masked.count(PRIVATE_KEY) == 2
    assert "before\n" in masked and "after" in masked


def test_header_masking_preserves_single_and_equals_quoted_delimiters_and_tail():
    assert mask('key="Authorization: Bearer tok-abc"') == (
        'key="Authorization: ' + API_KEY + '"'
    )
    assert mask("key='Authorization: Bearer tok-abc'") == (
        "key='Authorization: " + API_KEY + "'"
    )
    assert mask('note="x", key="Authorization: Bearer tok-abc", tail=1') == (
        'note="x", key="Authorization: ' + API_KEY + '", tail=1'
    )
    assert mask("{'note': 'Authorization: Bearer tok-abc', 'k': 1}") == (
        "{'note': 'Authorization: " + API_KEY + "', 'k': 1}"
    )


def test_nested_valid_secret_ref_wrapper_is_byte_identical_in_text_and_dict():
    wrapper = {"$secret": {"$secret": "keyring://svc/key"}}
    assert mask_value(wrapper) == wrapper
    for source in (
        '{"properties":{"$secret":{"$secret":"keyring://svc/key"}}}',
        json.dumps({"properties": wrapper}),
    ):
        assert mask(source) == source
        assert mask(mask(source)) == source
    literal = {"$secret": {"$secret": "hunter2"}}
    assert "hunter2" not in str(mask_value(literal))
    out = mask('{"properties":{"$secret":{"$secret":"hunter2"}}}')
    assert "hunter2" not in out
    assert PASSWORD in out
    assert mask(out) == out


def test_escaped_json_unicode_whitespace_keys_and_escaped_tokens_are_masked():
    cases = (
        (r'\"pass\u0077ord\": \"hunter2\"', "hunter2", PASSWORD),
        (r'\"password \": \"hunter2\"', "hunter2", PASSWORD),
        (r'\"note\": \"Bearer \u0074ok-abcdef0123456789\"',
         "tok-abcdef0123456789", API_KEY),
    )
    for raw, leaked, placeholder in cases:
        out = mask(raw)
        assert leaked not in out, raw
        assert placeholder in out, raw
        assert mask(out) == out, raw

        wrapped = json.dumps({"note": raw})
        wrapped_out = mask(wrapped)
        assert leaked not in wrapped_out, wrapped
        assert placeholder in wrapped_out, wrapped
        assert mask(wrapped_out) == wrapped_out, wrapped
        note = json.loads(wrapped_out)["note"]
        assert leaked not in note
        assert placeholder in note


def test_single_quoted_unicode_whitespace_keys_and_escaped_tokens_are_masked():
    cases = (
        ("{'pass\\u0077ord': 'hunter2'}", "hunter2", PASSWORD),
        ("{'password ': 'hunter2'}", "hunter2", PASSWORD),
        ("{'$secret ': 'hunter2'}", "hunter2", PASSWORD),
        ("{'note': 'Bearer \\u0074ok-abcdef0123456789'}",
         "tok-abcdef0123456789", API_KEY),
    )
    for raw, leaked, placeholder in cases:
        out = mask(raw)
        assert leaked not in out, raw
        assert placeholder in out, raw
        assert '"' not in out, raw
        assert mask(out) == out, raw

        wrapped = json.dumps({"note": raw})
        wrapped_out = mask(wrapped)
        assert leaked not in wrapped_out, wrapped
        assert placeholder in wrapped_out, wrapped
        assert mask(wrapped_out) == wrapped_out, wrapped
        note = json.loads(wrapped_out)["note"]
        assert leaked not in note
        assert '"' not in note


def test_nested_valid_secret_ref_wrapper_survives_json_string_and_escaped_layer():
    plain = '{"properties":{"$secret":{"$secret":"keyring://svc/key"}}}'
    assert mask(plain) == plain
    wrapped = json.dumps({"note": plain})
    wrapped_out = mask(wrapped)
    assert wrapped_out == wrapped
    assert mask(wrapped_out) == wrapped_out
    assert json.loads(wrapped_out) == {"note": plain}

    fragment = r'\"$secret\": {\"$secret\": \"keyring://svc/key\"}'
    assert mask(fragment) == fragment
    fragment_wrapped = json.dumps({"note": fragment})
    assert mask(fragment_wrapped) == fragment_wrapped

    # A nested literal that is not a valid ref is still masked, raw and escaped.
    literal_wrapped = json.dumps(
        {"note": '{"$secret":{"$secret":"hunter2"}}'}
    )
    literal_out = mask(literal_wrapped)
    assert "hunter2" not in literal_out
    assert PASSWORD in literal_out
    assert mask(literal_out) == literal_out
    escaped_literal = r'\"$secret\": {\"$secret\": \"hunter2\"}'
    escaped_out = mask(escaped_literal)
    assert "hunter2" not in escaped_out
    assert PASSWORD in escaped_out
    assert mask(escaped_out) == escaped_out


def test_url_userinfo_with_empty_username_masks_password_only():
    assert mask("https://:pass@host/path") == "https://:" + PASSWORD + "@host/path"
    assert mask("ftp://:secret@host") == "ftp://:" + PASSWORD + "@host"
    assert mask("redis://:pass@host") == CONN_STR
    assert mask("https://user:pass@host/path") == (
        "https://user:" + PASSWORD + "@host/path"
    )
    for sample in ("https://:pass@host/path", "ftp://:secret@host"):
        assert mask(mask(sample)) == mask(sample)


def test_secret_bare_values_with_spaces_and_auth_schemes_are_masked_whole():
    assert mask("secret: Basic dXNlcjpwYXNz") == PASSWORD
    assert mask("x-auth-token=Basic dXNlcjpwYXNz") == API_KEY
    assert mask("api_key=Basic dXNlcjpwYXNz") == API_KEY
    assert mask("password: hunter 2") == PASSWORD
    assert mask("token: abc def") == API_KEY
    assert mask("Basic dXNlcjpwYXNz") == API_KEY
    digest = mask('Digest username="u", realm="r", response="abc123"')
    assert "abc123" not in digest
    assert API_KEY in digest
    assert "TlRMTVNTUAAB" not in mask("NTLM TlRMTVNTUAAB")
    for sample in (
        "secret: Basic dXNlcjpwYXNz",
        "x-auth-token=Basic dXNlcjpwYXNz",
        "api_key=Basic dXNlcjpwYXNz",
        "password: hunter 2",
        "token: abc def",
        "Basic dXNlcjpwYXNz",
        'Digest username="u", realm="r", response="abc123"',
        "NTLM TlRMTVNTUAAB",
    ):
        assert mask(mask(sample)) == mask(sample), sample


def test_json_short_escape_quoted_keys_are_masked_without_corrupting_bytes():
    for esc in ("t", "n", "r", "f", "b", "/"):
        fragment = '\\"password\\' + esc + '\\": \\"hunter2\\"'
        expected = '\\"password\\' + esc + '\\": \\"' + PASSWORD + '\\"'
        out = mask(fragment)
        assert "hunter2" not in out, esc
        assert out == expected, esc
        assert mask(out) == out, esc

        leading = '\\"\\' + esc + 'password\\": \\"hunter2\\"'
        leading_expected = '\\"\\' + esc + 'password\\": \\"' + PASSWORD + '\\"'
        lead_out = mask(leading)
        assert "hunter2" not in lead_out, esc
        assert lead_out == leading_expected, esc
        assert mask(lead_out) == lead_out, esc

        wrapped = json.dumps({"note": fragment})
        wrapped_out = mask(wrapped)
        assert "hunter2" not in wrapped_out, esc
        assert mask(wrapped_out) == wrapped_out, esc
        assert json.loads(wrapped_out) == {"note": expected}, esc

        single = "{'password\\" + esc + "': 'hunter2'}"
        single_expected = "{'password\\" + esc + "': '" + PASSWORD + "'}"
        single_out = mask(single)
        assert "hunter2" not in single_out, esc
        assert single_out == single_expected, esc
        assert mask(single_out) == single_out, esc


def test_secret_ref_with_colon_stays_byte_identical_in_escaped_and_single_quoted_forms():
    fragment = r'\"$secret\": \"keyring://svc/token:abc\"'
    assert mask(fragment) == fragment
    assert mask(mask(fragment)) == fragment

    single = "{'$secret': 'keyring://svc/\\u0074oken:abc'}"
    assert mask(single) == single
    assert mask(mask(single)) == single

    wrapped = json.dumps({"note": fragment})
    assert mask(wrapped) == wrapped
    assert mask(mask(wrapped)) == wrapped

    nested = r'\"$secret\": {\"$secret\": \"keyring://svc/token:abc\"}'
    assert mask(nested) == nested
    assert mask(mask(nested)) == nested

    plain = '{"$secret": "keyring://svc/token:abc"}'
    assert mask(plain) == plain

    # A literal that is not a valid ref is still masked in every dialect.
    for literal in (
        r'\"$secret\": \"hunter2\"',
        r'\"$secret\": \"env://OPENAI_API_KEY\"',
        "{'$secret': 'hunter2'}",
    ):
        out = mask(literal)
        assert "hunter2" not in out, literal
        assert PASSWORD in out, literal
        assert mask(out) == out, literal


def test_url_userinfo_edges_spoof_and_linear_time():
    email_tag = "[" + "REDACTED_" + "EMAIL" + "]"
    assert mask("https://" + email_tag + ":s3cret@host/path") == (
        "https://" + email_tag + ":" + PASSWORD + "@host/path"
    )
    assert mask("https://user:pass@") == "https://user:" + PASSWORD + "@"
    assert mask("https://user:pass@/path") == (
        "https://user:" + PASSWORD + "@" + "/path"
    )
    spoof = mask("https://" + PASSWORD + "@h:password=hunter2@host")
    assert "hunter2" not in spoof
    assert spoof == "https://" + PASSWORD + "@h:" + PASSWORD + "@host"
    assert mask(spoof) == spoof

    # Host:port without userinfo is not a userinfo match.
    assert mask("https://host:8080/path") == "https://host:8080/path"
    assert mask("redis://:pass@host") == CONN_STR
    assert mask("postgres://u:p@h/db") == CONN_STR

    for sample in ("https://user:pass@", "https://user:pass@/path"):
        assert mask(mask(sample)) == mask(sample), sample

    started = perf_counter()
    long_alpha = "a" * 32000
    assert mask(long_alpha) == long_alpha
    assert perf_counter() - started < 1.0

    started = perf_counter()
    long_url = "https://" + "a" * 32000 + "/path"
    assert mask(long_url) == long_url
    assert perf_counter() - started < 1.0


def test_auth_scheme_bare_prose_stays_untouched_and_credentials_are_masked():
    from app.security.secrets import assert_clean_text

    benign = (
        "Basic authentication",
        "basic configuration",
        "Digest algorithm: SHA-256",
        "Use Basic authentication to access the API.",
        "The basic configuration is documented below.",
        "NTLM authentication is enabled",
        "Negotiate options",
        "Token usage",
        "Kerberos authentication is required",
    )
    for sample in benign:
        assert mask(sample) == sample, sample
        assert mask(mask(sample)) == sample, sample
    assert_clean_text("Digest algorithm", "test_digest_algorithm_negative")

    digest = mask('Digest username="u", realm="r", response="abc123"')
    assert "abc123" not in digest
    assert digest == API_KEY
    for sample in (
        "Basic dTpw",
        "Basic dXNlcjpwYXNz",
        "NTLM TlRMTVNTUAAB",
        "Negotiate TlRMTVNTUAAB",
        "Token abc123",
        "Kerberos YIIBabcDEF123",
    ):
        assert mask(sample) == API_KEY, sample
        assert mask(mask(sample)) == API_KEY, sample

    assert mask("WWW-Authenticate: Negotiate TlRMTVNTUAAB") == (
        "WWW-Authenticate: " + API_KEY
    )
    wrapped = json.dumps({"note": "WWW-Authenticate: Negotiate TlRMTVNTUAAB"})
    wrapped_out = mask(wrapped)
    assert "TlRMTVNTUAAB" not in wrapped_out
    assert json.loads(wrapped_out) == {
        "note": "WWW-Authenticate: " + API_KEY
    }
    assert mask(wrapped_out) == wrapped_out

    # KV / header ownership still masks real credentials under secret keys.
    assert mask("secret: Basic dXNlcjpwYXNz") == PASSWORD
    assert mask("x-auth-token=Basic dXNlcjpwYXNz") == API_KEY
    assert mask("api_key=Basic dXNlcjpwYXNz") == API_KEY
    assert mask("Authorization: Basic dTpw") == "Authorization: " + API_KEY


def test_placeholder_trailing_text_falls_through_to_bare_value_masking():
    assert mask("password=" + PASSWORD) == "password=" + PASSWORD
    assert mask("password=" + PASSWORD + " hunter2") == PASSWORD
    for sample in (
        "password=" + PASSWORD + ", hunter2",
        "password=" + PASSWORD + "\\nhunter2",
        "password=" + PASSWORD + '"hunter2',
        "token: " + API_KEY + " abc def",
    ):
        out = mask(sample)
        assert "hunter2" not in out, sample
        assert "abc" not in out, sample
        assert mask(out) == out, sample

    # A trailing next key=value pair is still preserved, not swallowed.
    assert mask("password=" + PASSWORD + ", user=alice") == (
        "password=" + PASSWORD + ", user=alice"
    )
    masked_next = mask("password=" + PASSWORD + ", token=abc123")
    assert "abc123" not in masked_next
    assert mask(masked_next) == masked_next


def test_url_userinfo_delimiters_and_scheme_relative():
    source = '{"u":"https://user:pass@host","e":"a@b"}'
    out = mask(source)
    parsed = json.loads(out)
    assert parsed["u"] == "https://user:" + PASSWORD + "@host"
    assert parsed["e"] == "a@b"
    assert mask(out) == out
    assert mask("https://user:pass@host;email=a@b") == (
        "https://user:" + PASSWORD + "@b"
    )
    relative = "//user:pass@host/path"
    assert mask(relative) == "//user:" + PASSWORD + "@host/path"
    assert mask(mask(relative)) == "//user:" + PASSWORD + "@host/path"


def test_url_userinfo_spoof_placeholder_does_not_suppress_kv_masking():
    for source in (
        "https://user:" + PASSWORD + "@h:password=hunter2@host",
        "https://password=hunter2:real@host",
    ):
        out = mask(source)
        assert "hunter2" not in out, source
        assert mask(out) == out, source


def test_placeholder_tail_with_delimiters_is_masked():
    for tail in (",(hunter2", '",hunter2', '"' + chr(92) + '"hunter2'):
        sample = "password=" + PASSWORD + tail
        out = mask(sample)
        assert "hunter2" not in out, sample
        assert mask(out) == out, sample
    assert mask("password=" + PASSWORD) == "password=" + PASSWORD
    assert mask("password=" + PASSWORD + ", user=alice") == (
        "password=" + PASSWORD + ", user=alice"
    )


def test_mixed_escape_quoted_kv_is_masked_and_idempotent():
    backslash = chr(92)
    forward = backslash + '"password": "hunter2"'
    out = mask(forward)
    assert "hunter2" not in out
    assert PASSWORD in out
    assert mask(out) == out
    reverse = '"password' + backslash + '": "hunter2"'
    out = mask(reverse)
    assert "hunter2" not in out
    assert PASSWORD in out
    assert mask(out) == out


def test_auth_scheme_prose_allowlist_and_credential_shape():
    from app.security.secrets import assert_clean_text

    benign = (
        "Basic Authentication",
        "Use Basic Authentication to access the API.",
        "Token Refresh",
        "Digest Algorithm: SHA-256",
        "Digest algorithm=SHA-256",
        "Token usage=5",
        "Basic authentication=true",
        "Digest SHA-256",
        "Basic authentication",
        "basic configuration",
    )
    for sample in benign:
        assert mask(sample) == sample, sample
        assert_clean_text(sample, "test_auth_prose")
    positive = (
        "Basic dTpw",
        "Basic dXNlcjpwYXNz",
        "Digest username=xyz",
        'Digest username="u", realm="r"',
        "NTLM TlRMTVNTUAAB",
        "Token abc123",
        "Token abcdef",
        "Token deadbeefcafe",
        "Basic supersecret",
        "Kerberos YIIBabcDEF123",
        "Negotiate TlRMTVNTUAAB",
    )
    for sample in positive:
        out = mask(sample)
        assert out == API_KEY, (sample, out)
        assert mask(out) == out, sample
    assert mask("WWW-Authenticate: Negotiate TlRMTVNTUAAB") == (
        "WWW-Authenticate: " + API_KEY
    )


def test_escaped_quote_scaling_is_linear_and_leak_free():
    source = (chr(92) + '"') * 8000
    started = perf_counter()
    out = mask(source)
    assert perf_counter() - started < 1.0
    assert out == source
    secret_source = source + " password=hunter2"
    out = mask(secret_source)
    assert "hunter2" not in out
    assert mask(out) == out


def test_multilayer_escaped_secret_refs_stay_byte_identical():
    backslash = chr(92)
    for ref in ("keyring://svc/token:abc", "keyring://svc/password=abc"):
        source = json.dumps({"$secret": ref})
        assert mask(source) == source
        assert mask(mask(source)) == source
    for layers in (1, 2):
        escaped = backslash * layers
        inner = (
            "{'$secret': 'keyring:"
            + escaped
            + "/"
            + escaped
            + "/svc"
            + escaped
            + "/token:abc'}"
        )
        source = json.dumps({"note": inner})
        out = mask(source)
        assert out == source, source
        assert json.loads(out) == {"note": inner}
        assert mask(out) == out
    escaped_key_source = '{"' + backslash * 2 + 'u0024secret": "keyring://svc/token:abc"}'
    assert mask(escaped_key_source) == escaped_key_source
    literal = json.dumps({"$secret": "hunter2"})
    out = mask(literal)
    assert "hunter2" not in out
    assert mask(out) == out


def test_escaped_unicode_secret_wrapper_key_with_ref_value_stays_byte_identical():
    backslash = chr(92)
    for ref in ("keyring://svc/token:abc", "keyring://svc/password=abc"):
        for layers in (1, 2):
            inner = '{"' + backslash * layers + 'u0024secret": "' + ref + '"}'
            source = json.dumps({"note": inner})
            out = mask(source)
            assert out == source, (layers, ref, out)
            assert json.loads(out) == {"note": inner}
            assert mask(out) == out
    fragment = r'\"\\u0024secret\": \"keyring://svc/token:abc\"'
    out = mask(fragment)
    assert out == fragment
    assert mask(out) == out
    wrapped_fragment = json.dumps({"note": fragment})
    out = mask(wrapped_fragment)
    assert out == wrapped_fragment, out
    assert json.loads(out) == {"note": fragment}
    assert mask(out) == out
    for blocked in ("hunter2", "env://OPENAI_API_KEY"):
        for layers in (1, 2):
            inner = '{"' + backslash * layers + 'u0024secret": "' + blocked + '"}'
            source = json.dumps({"note": inner})
            out = mask(source)
            assert blocked not in out, (layers, blocked, out)
            expected = '{"' + backslash * layers + 'u0024secret": "' + PASSWORD + '"}'
            assert json.loads(out) == {"note": expected}
            assert mask(out) == out
    single = json.dumps({"note": "{'$secret': 'keyring:\\/\\/svc\\/token:abc'}"})
    assert mask(single) == single
    assert mask(mask(single)) == single


def test_token_only_url_userinfo_is_documented_residual():
    source = "https://s3cret@host/path"
    # Residual (not changed): a token-only userinfo has no ``user:pass@``
    # delimiter; documented here, and masking stays idempotent.
    assert mask(source) == source
    assert mask(mask(source)) == source


def test_url_userinfo_password_with_every_sub_delimiter_is_masked():
    for ch in (",", ";", ")", "}", "]", ">", "<", "|", "'", '"'):
        source = "https://user:pa" + ch + "ss@host/path"
        out = mask(source)
        assert "pa" + ch + "ss" not in out, (source, out)
        assert out == "https://user:" + PASSWORD + "@host/path", (source, out)
        assert mask(out) == out, out
    placeholder_source = "https://user:" + PASSWORD + "hunter2@host/path"
    assert mask(placeholder_source) == "https://user:" + PASSWORD + "@host/path"
    assert mask("https://user:pass@host;email=a@b") == (
        "https://user:" + PASSWORD + "@b"
    )
    parsed = json.loads(mask('{"u":"https://user:pass@host","e":"a@b"}'))
    assert parsed == {"u": "https://user:" + PASSWORD + "@host", "e": "a@b"}
    assert mask("https://user:pa@ss@host/path") == (
        "https://user:" + PASSWORD + "@host/path"
    )
    assert mask("//user:pass@host/path") == "//user:" + PASSWORD + "@host/path"
    assert "hunter2" not in mask("https://password=hunter2:real@host")


def test_quoted_and_escaped_secret_value_with_glued_tail_is_masked():
    samples = [
        'password="hunter2";hunter2',
        'password="hunter2"tail',
        "password='hunter2'tail",
        'password="' + PASSWORD + '"hunter2',
        'password="' + PASSWORD + '",hunter2',
        "password='" + PASSWORD + "'hunter2",
        '\\"password\\": \\"' + PASSWORD + '\\"hunter2',
        '{"password":"' + PASSWORD + '"hunter2}',
        '\\"password\\": \\"hunter2\\"tail',
        'password="hunter2"; user=alice',
        'password="hunter2", user=alice',
    ]
    for source in samples:
        out = mask(source)
        assert "hunter2" not in out, (source, out)
        assert mask(out) == out, (source, out)
    assert json.loads(mask('{"password":"' + PASSWORD + '"hunter2}')) == {
        "password": PASSWORD
    }


def test_placeholder_token_followed_by_glued_text_is_masked():
    for source in (
        "password=" + PASSWORD + "," + API_KEY + "hunter2",
        "password=" + PASSWORD + ", " + API_KEY + " hunter2",
    ):
        out = mask(source)
        assert "hunter2" not in out, (source, out)
        assert mask(out) == out, (source, out)
    assert mask("password=" + PASSWORD + ", user=alice") == (
        "password=" + PASSWORD + ", user=alice"
    )
    assert mask("password=" + PASSWORD) == "password=" + PASSWORD


def test_nested_double_escaped_secret_ref_wrapper_key_stays_byte_identical():
    backslash = chr(92)
    key = backslash * 2 + "u0024secret"
    source = '{"' + key + '": {"' + key + '": "keyring://svc/token:abc"}}'
    assert mask(source) == source
    assert mask(mask(source)) == source
    literal = '{"' + key + '": {"' + key + '": "hunter2"}}'
    literal_out = mask(literal)
    assert "hunter2" not in literal_out
    assert mask(literal_out) == literal_out


def test_long_backslash_run_masking_is_linear():
    for length in (80000, 100000):
        source = chr(92) * length
        assert mask(source) == source
        started = perf_counter()
        assert mask(source) == source
        elapsed = perf_counter() - started
        assert elapsed < 0.5, (length, elapsed)


def test_auth_scheme_prose_allowlist_and_credential_shape_round_eight():
    from app.security.secrets import assert_clean_text

    benign = (
        "Token rotation",
        "Token expiry",
        "Token length",
        "Token format",
        "Token storage",
        "Token validation",
        "Token generation",
        "Token exchange",
        "Token endpoint",
        "Token introspection",
        "Token revocation",
        "Token binding",
        "Token signature",
        "Token lifetime",
        "Token scopes",
        "Token payload",
        "Token claims",
        "Token issuer",
        "Token audience",
        "Token manager",
        "Basic overview",
        "Basic example",
        "Basic tutorial",
        "Basic concept",
        "Basic settings",
        "Basic details",
        "Basic parameters",
        "Basic workflow",
        "Digest message",
        "Kerberos principal",
        "Kerberos ticket",
        "NTLM protocol",
        "Basic authentication",
        "Token usage",
        "Digest algorithm: SHA-256",
        "Negotiate options",
    )
    for sample in benign:
        assert mask(sample) == sample, sample
        assert mask(mask(sample)) == sample, sample
        assert_clean_text(sample, "test_auth_prose_round_eight")

    positive = (
        "Basic dTpw",
        "Basic dXNlcjpwYXNz",
        "Digest username=xyz",
        "NTLM TlRMTVNTUAAB",
        "Token abc123",
        "Token abcdef",
        "Token deadbeefcafe",
        "Basic supersecret",
        "Kerberos YIIBabcDEF123",
        "Negotiate TlRMTVNTUAAB",
        "Token ABCDEF",
        "Basic ABCDEFGH",
        "Basic Password",
        "Token Secret",
        "Basic abc",
    )
    for sample in positive:
        out = mask(sample)
        assert out == API_KEY, (sample, out)
        assert mask(out) == out, sample


def test_url_userinfo_password_with_at_and_sub_delimiter_masks_closing_at():
    # Default is fail-closed: the LAST ``@`` in the authority closes userinfo.
    for source in (
        "https://user:p@ss;word@host/path",
        "https://user:P@ss,word@host",
        "https://user:pa@ss@host,",
        '{"u":"https://user:pa@ss;x@host"}',
    ):
        out = mask(source)
        assert "ss;word" not in out, (source, out)
        assert "ss@host" not in out, (source, out)
        assert "ss,word" not in out, (source, out)
        assert "ss;x" not in out, (source, out)
        assert PASSWORD in out, (source, out)
        assert mask(out) == out, (source, out)
    has_at_param = "https://user:pa@ss;email=a@b"
    out = mask(has_at_param)
    assert "pa@ss" not in out, out
    assert "ss;email" not in out, out
    assert out == "https://user:" + PASSWORD + "@b", out
    assert mask(out) == out, out
    # Fail-closed oracle: the last ``@`` closes userinfo even after ``;key=``.
    oracle = "https://user:pass@host;email=a@b"
    assert mask(oracle) == "https://user:" + PASSWORD + "@b"
    assert mask(mask(oracle)) == "https://user:" + PASSWORD + "@b"
    parsed = json.loads(mask('{"u":"https://user:pass@host","e":"a@b"}'))
    assert parsed == {"u": "https://user:" + PASSWORD + "@host", "e": "a@b"}
    assert mask("https://user:pa@ss@host/path") == (
        "https://user:" + PASSWORD + "@host/path"
    )
    assert mask("//user:pass@host/path") == "//user:" + PASSWORD + "@host/path"


def test_url_userinfo_last_at_choice_is_linear():
    source = " ".join(
        "https://user:p@ss;word@host/path" for _ in range(2000)
    )
    started = perf_counter()
    out = mask(source)
    elapsed = perf_counter() - started
    assert "ss;word" not in out
    assert elapsed < 1.0, elapsed


def test_auth_scheme_prose_with_punctuation_and_compound_round_ten():
    from app.security.secrets import assert_clean_text

    prose = (
        "Basic authentication.",
        "Use Basic authentication.",
        "Token rotation.",
        "Basic overview.",
        "Digest message.",
        "Kerberos principal.",
        "Token rotation-based",
        "Basic syntax",
        "Token type",
        "Basic auth",
        "Token Bucket",
        "Digest value",
        "Kerberos realm",
        "Negotiate auth",
        "Basic authentication-flow",
        "Token budget",
        "Token gate",
        "Token gating",
        "Basic setup",
        "Basic OAuth",
        "Basic credentials",
        "Basic policy",
        "Basic guide",
        "Basic requirement",
        "Token utf8",
        "Token ascii",
        "Basic json",
        "Basic UTC-8",
    )
    for sample in prose:
        assert mask(sample) == sample, sample
        assert mask(mask(sample)) == sample, sample
        assert_clean_text(sample, "test_auth_prose_round_ten")

    # Under-mask fixes: all digits >= 4 and short uppercase (>= 4, non-acronym).
    positive = (
        "Token 123456",
        "Basic 123456",
        "Token ABCDE",
        "Token ABCDEF",
        "Basic ABCDEFGH",
        "Basic Password",
        "Token Secret",
        "Basic abc",
        "Basic dTpw",
        "Token abcdef",
        "Token deadbeefcafe",
        "Basic supersecret",
    )
    for sample in positive:
        out = mask(sample)
        assert out == API_KEY, (sample, out)
        assert mask(out) == out, sample

    # Acronyms stay untouched.
    for acronym in (
        "HTTP",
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
        "UTF8",
        "URL",
        "URI",
        "HTML",
        "CSS",
        "SQL",
        "DNS",
        "TCP",
        "UDP",
        "IP",
        "UUID",
        "JWT",
        "CORS",
        "CSRF",
        "MFA",
        "SSO",
        "TOTP",
        "HMAC",
        "SHA",
        "MD5",
        "AES",
        "RSA",
        "PEM",
        "DER",
        "UTC",
        "GMT",
    ):
        sample = "Token " + acronym
        assert mask(sample) == sample, sample

    # Round-8 negative/positive oracles kept byte-identical.
    for sample in (
        "Token rotation",
        "Token expiry",
        "Basic settings",
        "Basic concept",
        "Digest algorithm: SHA-256",
        "Token usage=5",
        "Basic authentication=true",
        "Digest SHA-256",
    ):
        assert mask(sample) == sample, sample
        assert_clean_text(sample, "test_auth_prose_round_ten_keep")

    # Documented residual: a lowercase token shorter than 3 chars is not masked.
    assert mask("Token ab") == "Token ab"


def test_quoted_and_escaped_value_masks_second_quoted_token():
    samples = (
        'password="hunter2" "hunter2"',
        'password="hunter2""hunter2"',
        "password='hunter2' 'hunter2'",
        'password="' + PASSWORD + '" "hunter2"',
        '{\\"password\\": \\"hunter2\\" \\"hunter2\\"}',
    )
    for source in samples:
        out = mask(source)
        assert "hunter2" not in out, (source, out)
        assert mask(out) == out, (source, out)

    # Round 11 (F10-02): no dangling quote is left after a glued tail.
    expected = {
        'password="hunter2" "hunter2"': PASSWORD,
        'password="hunter2""hunter2"': PASSWORD,
        "password='hunter2' 'hunter2'": PASSWORD,
        'password="' + PASSWORD + '" "hunter2"': PASSWORD,
        '{\\"password\\": \\"hunter2\\" \\"hunter2\\"}': (
            '{\\"password\\": \\"' + PASSWORD + '\\"}'
        ),
        '{"password":"hunter2" "hunter2"}': '{"password":"' + PASSWORD + '"}',
        '{"note": "password=\\"hunter2\\" \\"hunter2\\""}': (
            '{"note": "' + PASSWORD + '"}'
        ),
    }
    for source, expected_out in expected.items():
        out = mask(source)
        assert out == expected_out, (source, out)
        assert not out.endswith('"'), (source, out)
        assert not out.endswith("'"), (source, out)
        assert mask(out) == out, (source, out)
    assert json.loads(mask('{"password":"hunter2" "hunter2"}')) == {
        "password": PASSWORD
    }
    assert json.loads(
        mask('{"note": "password=\\"hunter2\\" \\"hunter2\\""}')
    ) == {"note": PASSWORD}


def test_url_userinfo_fail_closed_last_at_mask_is_exact_and_idempotent():
    exact = {
        "https://user:s3cr3t@tail;email=a@b": "https://user:" + PASSWORD + "@b",
        "https://user:s3cr3t@tail,email=a@b": "https://user:" + PASSWORD + "@b",
        "https://user:pa@ss;email=a@b": "https://user:" + PASSWORD + "@b",
        "https://user:p@ss;x=1@host": "https://user:" + PASSWORD + "@host",
        "https://user:pass@host;email=a@b": "https://user:" + PASSWORD + "@b",
        "https://user:pass@host;token=abc@host": (
            "https://user:" + PASSWORD + "@host"
        ),
        "https://user:pass@host;token=abc@b": "https://user:" + PASSWORD + "@b",
        "https://user:pass@host;password=hunter2@host": (
            "https://user:" + PASSWORD + "@host"
        ),
        "https://user:pa@ss;token=abc@host": (
            "https://user:" + PASSWORD + "@host"
        ),
        "https://user:pa@ss@host/path": "https://user:" + PASSWORD + "@host/path",
        "//user:pass@host/path": "//user:" + PASSWORD + "@host/path",
        "https://user:pass@host,": "https://user:" + PASSWORD + "@host,",
        "https://user:pa;ss@host/path": "https://user:" + PASSWORD + "@host/path",
    }
    for source, expected_out in exact.items():
        out = mask(source)
        assert out == expected_out, (source, out)
        assert "s3cr3t" not in out, (source, out)
        assert "pa@ss" not in out, (source, out)
        assert "tail;email" not in out, (source, out)
        assert "ss;email" not in out, (source, out)
        assert "ss;x" not in out, (source, out)
        assert "hunter2" not in out, (source, out)
        assert "abc" not in out, (source, out)
        assert mask(out) == out, (source, out)

    wrapped = '{"url": "https://user:pass@host;token=abc@host"}'
    wrapped_out = mask(wrapped)
    assert json.loads(wrapped_out) == {
        "url": "https://user:" + PASSWORD + "@host"
    }
    assert mask(wrapped_out) == wrapped_out
    value = {"url": "https://user:pass@host;token=abc@host"}
    once = mask_value(value)
    twice = mask_value(once)
    assert once == {"url": "https://user:" + PASSWORD + "@host"}
    assert twice == once
    json_keep = mask('{"u":"https://user:pass@host","e":"a@b"}')
    assert json.loads(json_keep) == {
        "u": "https://user:" + PASSWORD + "@host",
        "e": "a@b",
    }
    assert mask(json_keep) == json_keep


def test_placeholder_space_before_next_key_preserves_next_pair():
    assert mask("password=" + PASSWORD + " user=alice") == (
        "password=" + PASSWORD + " user=alice"
    )
    masked = mask("password=" + PASSWORD + " token=abc")
    assert "abc" not in masked, masked
    assert API_KEY in masked, masked
    assert masked == (
        "password=" + PASSWORD + " token=" + API_KEY
    ), masked
    assert mask(masked) == masked, masked
    assert mask(
        "password=" + PASSWORD + ", " + API_KEY + " user=alice"
    ) == ("password=" + PASSWORD + ", " + API_KEY + " user=alice")
    assert mask(
        "password=" + PASSWORD + " " + API_KEY + ", user=alice"
    ) == ("password=" + PASSWORD + " " + API_KEY + ", user=alice")
    assert mask("password=" + PASSWORD + ", user=alice") == (
        "password=" + PASSWORD + ", user=alice"
    )
    for source in (
        "password=" + PASSWORD + " hunter2",
        "password=" + PASSWORD + ", hunter2",
    ):
        out = mask(source)
        assert "hunter2" not in out, (source, out)
        assert mask(out) == out, (source, out)
