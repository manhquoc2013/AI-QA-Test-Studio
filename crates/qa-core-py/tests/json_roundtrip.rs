//! AC-2 / AC-3 / AC-6 — qa-core-py JSON round-trip, malformed-input rejection
//! and JSON-RPC message contract (QA-owned acceptance cases, wave 2).

use qa_core_py::json::{self, JsonError, JsonNumber, JsonValue};
use qa_core_py::{McpError, McpRequest, McpResponse, RpcError, ERROR_METHOD_NOT_FOUND};

fn obj(entries: Vec<(&str, JsonValue)>) -> JsonValue {
    JsonValue::Object(
        entries
            .into_iter()
            .map(|(k, v)| (k.to_owned(), v))
            .collect(),
    )
}

#[test]
fn json_roundtrip_preserves_values_and_escapes() {
    // AC-2: a value whose strings force every pinned escape form, plus numbers,
    // bool, null and nested structures.
    let value = obj(vec![
        ("quote", JsonValue::String("he said \"hi\"".to_owned())),
        ("backslash", JsonValue::String("a\\b".to_owned())),
        ("newline", JsonValue::String("line1\nline2".to_owned())),
        ("tab", JsonValue::String("col1\tcol2".to_owned())),
        ("unicode", JsonValue::String("tiếng Việt 😀".to_owned())),
        ("int", JsonValue::Number(JsonNumber::Int(-42))),
        ("float", JsonValue::Number(JsonNumber::Float(3.5))),
        ("bool", JsonValue::Bool(true)),
        ("null", JsonValue::Null),
        (
            "nested",
            JsonValue::Array(vec![
                JsonValue::Number(JsonNumber::Int(1)),
                obj(vec![("k", JsonValue::String("v".to_owned()))]),
            ]),
        ),
    ]);

    let text = json::to_string(&value).expect("serialize must succeed");
    // The serialized text carries the escaped forms for the four control chars;
    // the non-ASCII text is preserved raw UTF-8 and survives the trip.
    assert!(text.contains("\\\""), "quote must escape to \\\": {text}");
    assert!(
        text.contains("\\\\"),
        "backslash must escape to \\\\: {text}"
    );
    assert!(text.contains("\\n"), "newline must escape to \\n: {text}");
    assert!(text.contains("\\t"), "tab must escape to \\t: {text}");
    assert!(
        text.contains("tiếng Việt 😀"),
        "non-ASCII must be preserved raw UTF-8: {text}"
    );

    let back = json::parse(&text).expect("round-trip parse must succeed");
    assert_eq!(back, value, "round-trip must preserve the value exactly");
}

#[test]
fn json_malformed_inputs_error_never_panic() {
    // AC-3: each malformed input yields the pinned error VARIANT (failure mode),
    // never a panic and never a partial value.
    assert!(
        matches!(json::parse("\"abc"), Err(JsonError::UnexpectedEof)),
        "unterminated string must be UnexpectedEof"
    );
    assert!(
        matches!(
            json::parse("{\"a\":1} trailing"),
            Err(JsonError::TrailingData)
        ),
        "trailing garbage must be TrailingData"
    );
    assert!(
        matches!(json::parse("\"\\q\""), Err(JsonError::InvalidEscape { .. })),
        "invalid escape must be InvalidEscape"
    );
    assert!(
        matches!(
            json::parse("\"\\uZZZZ\""),
            Err(JsonError::InvalidUnicodeEscape { .. })
        ),
        "\\u non-hex must be InvalidUnicodeEscape"
    );

    // Depth > MAX_DEPTH(64) is refused, never a stack overflow.
    let deep = format!("{}{}", "[".repeat(65), "]".repeat(65));
    assert!(
        matches!(json::parse(&deep), Err(JsonError::DepthExceeded { .. })),
        "nesting past 64 must be DepthExceeded"
    );
}

#[test]
fn mcp_request_roundtrip_and_bad_jsonrpc_rejected() {
    // AC-6: every request field survives a serialize→parse round trip.
    let text = r#"{"jsonrpc":"2.0","id":"req-1","method":"tools/call","params":{"name":"run_tests","arguments":{"command":"cmd"}}}"#;
    let req = qa_core_py::parse_request(text).expect("valid request must parse");
    assert_eq!(req.jsonrpc, "2.0");
    assert_eq!(req.method, "tools/call");
    let back = McpRequest::parse(&req.to_value()).expect("round-trip parse must succeed");
    assert_eq!(back, req, "round-trip must preserve every field");

    // Rejections: jsonrpc ≠ "2.0", missing id, missing method, scalar params.
    assert_eq!(
        qa_core_py::parse_request(r#"{"jsonrpc":"1.0","id":1,"method":"m"}"#),
        Err(McpError::BadJsonrpc)
    );
    assert_eq!(
        qa_core_py::parse_request(r#"{"jsonrpc":"2.0","method":"m"}"#),
        Err(McpError::BadId)
    );
    assert_eq!(
        qa_core_py::parse_request(r#"{"jsonrpc":"2.0","id":1}"#),
        Err(McpError::BadMethod)
    );
    assert_eq!(
        qa_core_py::parse_request(r#"{"jsonrpc":"2.0","id":1,"method":"m","params":5}"#),
        Err(McpError::BadParams)
    );

    // A McpResponse carries the request id and exactly one of result/error.
    let ok = McpResponse::ok(req.id.clone(), JsonValue::Object(Vec::new()));
    let ok_v = ok.to_value();
    assert!(ok_v.get("result").is_some(), "ok response carries result");
    assert!(ok_v.get("error").is_none(), "ok response carries no error");

    let err = McpResponse::error(
        req.id.clone(),
        RpcError {
            code: ERROR_METHOD_NOT_FOUND,
            message: "nope".to_owned(),
            data: None,
        },
    );
    let err_v = err.to_value();
    assert!(
        err_v.get("result").is_none(),
        "error response carries no result"
    );
    assert_eq!(
        err_v.get("error").and_then(|e| e.get("code")),
        Some(&JsonValue::Number(JsonNumber::Int(-32601))),
        "error code must be -32601"
    );
}
