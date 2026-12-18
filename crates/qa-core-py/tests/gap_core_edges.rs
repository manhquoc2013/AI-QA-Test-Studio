//! Gap tests (full-system-review-20261217): qa-core-py JSON, JSON-RPC and SHA-256 edges.

use qa_core_py::json::{self, JsonError, JsonNumber, JsonValue};
use qa_core_py::sha256::sha256_hex;
use qa_core_py::{parse_notification, McpError, McpRequest, RequestId};

#[test]
fn json_escape_forms_decode_and_roundtrip() {
    let input = r#""\"\\\/\b\f\n\r\t\u0000\u001f\u00e9\u1F60\uD83D\uDE00""#;
    let mut expected = String::new();
    expected.push('"');
    expected.push('\\');
    expected.push('/');
    expected.push('\u{0008}');
    expected.push('\u{000C}');
    expected.push('\n');
    expected.push('\r');
    expected.push('\t');
    expected.push('\u{0000}');
    expected.push('\u{001F}');
    expected.push('\u{00E9}');
    expected.push('\u{1F60}');
    expected.push('\u{1F600}');
    let parsed = json::parse(input).expect("valid escape forms must parse");
    assert_eq!(parsed, JsonValue::String(expected.clone()));
    let text = json::to_string(&parsed).expect("serialize");
    let back = json::parse(&text).expect("re-parse");
    assert_eq!(back, JsonValue::String(expected));
}

#[test]
fn json_string_control_chars_and_bad_unicode_are_rejected() {
    let raw_control = format!("\"{}\"", '\u{0001}');
    assert!(
        matches!(
            json::parse(&raw_control),
            Err(JsonError::ControlCharInString { .. })
        ),
        "an unescaped control byte inside a string must be rejected"
    );
    for bad in [r#""\u12""#, r#""\uD83D""#, r#""\uDE00""#, r#""\uD83Dx""#] {
        assert!(json::parse(bad).is_err(), "{bad} must be rejected");
    }
    assert!(
        matches!(json::parse("\"abc\\"), Err(JsonError::UnexpectedEof)),
        "a truncated escape at EOF must be rejected"
    );
}

#[test]
fn duplicate_keys_do_not_silently_diverge_from_python_last_wins() {
    let raw = r#"{"jsonrpc":"2.0","id":1,"method":"initialize","method":"tools/call"}"#;
    let value =
        json::parse(raw).expect("duplicate-key frame must parse (last-wins), not be rejected");
    let req = McpRequest::parse(&value).expect("duplicate-key frame parses");
    assert_eq!(
        req.method, "tools/call",
        "duplicate keys must not keep the first value (Python json.loads keeps the last)"
    );
}

#[test]
fn json_depth_boundary_64_ok_65_err() {
    let ok = format!("{}{}", "[".repeat(64), "]".repeat(64));
    assert!(json::parse(&ok).is_ok(), "depth 64 must be accepted");
    let deep = format!("{}{}", "[".repeat(65), "]".repeat(65));
    assert!(
        matches!(json::parse(&deep), Err(JsonError::DepthExceeded { .. })),
        "depth 65 must be rejected with DepthExceeded"
    );
}

#[test]
fn json_number_grammar_boundaries() {
    for invalid in [
        "00",
        "01",
        "-01",
        "+1",
        ".5",
        "1.",
        "1e",
        "1e+",
        "1e999",
        "[1,]",
        "{\"a\":1,}",
    ] {
        assert!(json::parse(invalid).is_err(), "{invalid} must be rejected");
    }
    assert!(matches!(json::parse(""), Err(JsonError::UnexpectedEof)));
    assert!(matches!(json::parse("   "), Err(JsonError::UnexpectedEof)));
    assert_eq!(
        json::parse("-0").unwrap(),
        JsonValue::Number(JsonNumber::Int(0))
    );
    assert_eq!(
        json::parse("-9223372036854775808").unwrap(),
        JsonValue::Number(JsonNumber::Int(i64::MIN))
    );
    assert_eq!(
        json::parse("9223372036854775807").unwrap(),
        JsonValue::Number(JsonNumber::Int(i64::MAX))
    );
    match json::parse("9223372036854775808").unwrap() {
        JsonValue::Number(JsonNumber::Float(_)) => {}
        other => panic!("i64 overflow must fall back to Float, got {other:?}"),
    }
    assert!(matches!(
        json::parse("-0.0").unwrap(),
        JsonValue::Number(JsonNumber::Float(_))
    ));
}

#[test]
fn json_rpc_id_and_notification_edges() {
    let float_id = json::parse(r#"{"jsonrpc":"2.0","id":1.0,"method":"m"}"#).unwrap();
    assert_eq!(McpRequest::parse(&float_id), Err(McpError::BadId));
    let big = json::parse(r#"{"jsonrpc":"2.0","id":9007199254740993,"method":"m"}"#).unwrap();
    let req = McpRequest::parse(&big).unwrap();
    assert_eq!(req.id, RequestId::Number(9007199254740993));
    let null_id = json::parse(r#"{"jsonrpc":"2.0","id":null,"method":"m"}"#).unwrap();
    assert_eq!(McpRequest::parse(&null_id).unwrap().id, RequestId::Null);
    assert_eq!(parse_notification(&null_id), Ok(None));
    let note = json::parse(r#"{"jsonrpc":"2.0","method":"m","params":[1,2]}"#).unwrap();
    let parsed = parse_notification(&note).unwrap().expect("notification");
    assert_eq!(parsed.id, RequestId::Null);
    assert_eq!(
        parsed.params,
        Some(JsonValue::Array(vec![
            JsonValue::Number(JsonNumber::Int(1)),
            JsonValue::Number(JsonNumber::Int(2)),
        ]))
    );
}

#[test]
fn sha256_padding_boundary_vectors() {
    let sixty_four = sha256_hex(&[b'a'; 64]);
    assert_eq!(
        sixty_four, "ffe054fe7ae0cb6dc65c3af9b61d5209f439851db43d0ba5997337df154668eb",
        "64-byte input (extra padding block)"
    );
    let million_input = vec![b'a'; 1_000_000];
    let million = sha256_hex(million_input.as_slice());
    assert_eq!(
        million, "cdc76e5c9914fb9281a1c7e284d73e67f1809a48a497200e046d39ccc7112cd0",
        "NIST one-million-'a' vector"
    );
}

#[test]
fn large_object_with_duplicate_keys_keeps_first_position_and_last_value() {
    let count: usize = 20_000;
    let mut raw = String::from("{");
    for i in 0..count {
        if i > 0 {
            raw.push(',');
        }
        raw.push_str(&format!("\"k{i}\":{i}"));
    }
    // Duplicate early keys after the full run: last value wins in the original
    // position, matching Python json.loads.
    raw.push_str(&format!(",\"k0\":{}", count + 1));
    raw.push_str(",\"k1\":\"late\"}");
    let started = std::time::Instant::now();
    let parsed = json::parse(&raw).expect("large object with duplicates parses");
    let elapsed = started.elapsed();
    assert!(
        elapsed.as_secs_f64() < 2.0,
        "large object parse took {elapsed:?}"
    );
    let entries = parsed.as_object().expect("object");
    assert_eq!(entries.len(), count, "duplicates must not add entries");
    assert_eq!(entries[0].0, "k0");
    assert_eq!(
        entries[0].1,
        JsonValue::Number(JsonNumber::Int((count + 1) as i64))
    );
    assert_eq!(entries[1].0, "k1");
    assert_eq!(entries[1].1, JsonValue::String("late".to_string()));
    assert_eq!(entries[count - 1].0, format!("k{}", count - 1));
}
