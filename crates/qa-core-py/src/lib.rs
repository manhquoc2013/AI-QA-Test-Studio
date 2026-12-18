//! qa-core-py — the shared std-only IPC contract library for the AI-QA-Test-Studio
//! Rust MCP servers (F-016, module M-005).
//!
//! Zero external dependencies (frozen F-016-BR-2). Contents:
//! - [`json`]: hand-written JSON parser/serializer (RFC 8259, `\uXXXX` escapes).
//! - [`sha256`]: hand-written SHA-256 (FIPS 180-4).
//! - JSON-RPC 2.0 message types ([`McpRequest`], [`McpResponse`], [`RpcError`]).
//! - Shared tool types ([`ToolDescriptor`], [`ToolResult`]) and the tool-name
//!   constants mirroring `contracts/ipc.schema.json` (F-016-BR-3: servers
//!   reference the constants, never string literals).

pub mod json;
pub mod sha256;

use json::JsonValue;
use std::fmt;

/// Tool-name constants — the Rust side's only source of tool names.
///
/// The single source of truth is `contracts/ipc.schema.json`; `contract_shape`
/// asserts this set equals the schema's tool set exactly (AC-7). Descriptions
/// and required params stay in the schema (F-016-BR-1): servers load them from
/// there instead of restating them.
pub const TOOL_RUN_TESTS: &str = "run_tests";
pub const TOOL_COLLECT_EVIDENCE: &str = "collect_evidence";
pub const TOOL_LIST_FILES: &str = "list_files";
pub const TOOL_READ_FILE: &str = "read_file";
pub const TOOL_PREVIEW_DIFF: &str = "preview_diff";
pub const TOOL_APPLY_PATCH: &str = "apply_patch";
/// 7th tool (M-009/F-029, additive): reduced a11y tree, ≤150 nodes.
pub const TOOL_SNAPSHOT: &str = "snapshot";

/// All 7 contract tool names, in schema order.
pub const ALL_TOOL_NAMES: [&str; 7] = [
    TOOL_RUN_TESTS,
    TOOL_COLLECT_EVIDENCE,
    TOOL_LIST_FILES,
    TOOL_READ_FILE,
    TOOL_PREVIEW_DIFF,
    TOOL_APPLY_PATCH,
    TOOL_SNAPSHOT,
];

/// MCP tool descriptor shared by the two servers (F-016 entity model).
///
/// `name` references a tool-name constant; `description` and `input_schema`
/// come from the tool's entry in `contracts/ipc.schema.json`.
#[derive(Debug, Clone, PartialEq)]
pub struct ToolDescriptor {
    pub name: &'static str,
    pub description: String,
    pub input_schema: JsonValue,
}

/// Result payload of one tool execution (F-016 entity model).
///
/// `content` is the tool's result object per the schema result shapes
/// (design plan §Seams); on failure the servers put an error object there
/// and set `is_error`.
#[derive(Debug, Clone, PartialEq)]
pub struct ToolResult {
    pub content: JsonValue,
    pub is_error: bool,
}

impl ToolResult {
    pub fn ok(content: JsonValue) -> Self {
        ToolResult {
            content,
            is_error: false,
        }
    }

    pub fn error(content: JsonValue) -> Self {
        ToolResult {
            content,
            is_error: true,
        }
    }
}

/// JSON-RPC protocol version carried by every message.
pub const JSONRPC_VERSION: &str = "2.0";

/// Standard JSON-RPC 2.0 error codes (design plan §Seams).
pub const ERROR_PARSE: i64 = -32700;
pub const ERROR_INVALID_REQUEST: i64 = -32600;
pub const ERROR_METHOD_NOT_FOUND: i64 = -32601;
pub const ERROR_INVALID_PARAMS: i64 = -32602;

/// JSON-RPC request id: string or number; `Null` for an unknown/missing id.
#[derive(Debug, Clone, PartialEq)]
pub enum RequestId {
    Null,
    Number(i64),
    String(String),
}

/// JSON-RPC 2.0 error object.
#[derive(Debug, Clone, PartialEq)]
pub struct RpcError {
    pub code: i64,
    pub message: String,
    pub data: Option<JsonValue>,
}

/// JSON-RPC 2.0 request (validated by [`McpRequest::parse`]).
#[derive(Debug, Clone, PartialEq)]
pub struct McpRequest {
    pub jsonrpc: String,
    pub id: RequestId,
    pub method: String,
    pub params: Option<JsonValue>,
}

/// JSON-RPC 2.0 response: carries the request id and exactly one of
/// `result`/`error` (the xor is guaranteed by the constructors).
#[derive(Debug, Clone, PartialEq)]
pub struct McpResponse {
    pub jsonrpc: &'static str,
    pub id: RequestId,
    pub result: Option<JsonValue>,
    pub error: Option<RpcError>,
}

/// Failure while parsing or building a JSON-RPC message. Never a panic:
/// untrusted input over stdio lands here.
#[derive(Debug, Clone, PartialEq)]
pub enum McpError {
    /// The message is not a JSON object.
    NotAnObject,
    /// `jsonrpc` is absent or not "2.0".
    BadJsonrpc,
    /// `id` is absent or not a string/number/null.
    BadId,
    /// `method` is absent or not a non-empty string.
    BadMethod,
    /// `params` is present but not an object/array (JSON-RPC structured value).
    BadParams,
    /// The underlying JSON text could not be parsed.
    Json(json::JsonError),
}

impl fmt::Display for McpError {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            McpError::NotAnObject => write!(f, "JSON-RPC message is not an object"),
            McpError::BadJsonrpc => write!(f, "jsonrpc member must be \"2.0\""),
            McpError::BadId => write!(f, "id member must be a string or number"),
            McpError::BadMethod => write!(f, "method member must be a non-empty string"),
            McpError::BadParams => write!(f, "params member must be an object or array"),
            McpError::Json(e) => write!(f, "invalid JSON: {e}"),
        }
    }
}

impl std::error::Error for McpError {}

impl From<json::JsonError> for McpError {
    fn from(e: json::JsonError) -> Self {
        McpError::Json(e)
    }
}

/// Parse JSON text into a request; JSON parse errors and shape errors map to
/// [`McpError`].
pub fn parse_request(text: &str) -> Result<McpRequest, McpError> {
    McpRequest::parse(&json::parse(text)?)
}

fn parse_jsonrpc_version(entries: &[(String, JsonValue)]) -> Result<String, McpError> {
    match field(entries, "jsonrpc") {
        Some(JsonValue::String(s)) if s == JSONRPC_VERSION => Ok(s.clone()),
        _ => Err(McpError::BadJsonrpc),
    }
}

fn parse_method_and_params(
    entries: &[(String, JsonValue)],
) -> Result<(String, Option<JsonValue>), McpError> {
    let method = match field(entries, "method") {
        Some(JsonValue::String(s)) if !s.is_empty() => s.clone(),
        _ => return Err(McpError::BadMethod),
    };
    let params = match field(entries, "params") {
        None => None,
        Some(v @ JsonValue::Object(_)) | Some(v @ JsonValue::Array(_)) => Some(v.clone()),
        Some(_) => return Err(McpError::BadParams),
    };
    Ok((method, params))
}

/// Parse a JSON-RPC 2.0 notification (a Request object with no `id` member,
/// §4.1). The server MUST NOT reply to a notification, so callers use this
/// before emitting an invalid-request response for a missing id.
///
/// * `Ok(Some(request))` — no `id` member and a valid `jsonrpc`/`method`/
///   `params` shape; `request.id` is [`RequestId::Null`] (there is no id).
/// * `Ok(None)` — an `id` member is present, so this is not a notification;
///   parse it with [`McpRequest::parse`] instead.
/// * `Err(_)` — no `id` member but the object is otherwise malformed.
pub fn parse_notification(value: &JsonValue) -> Result<Option<McpRequest>, McpError> {
    let entries = match value {
        JsonValue::Object(entries) => entries,
        _ => return Err(McpError::NotAnObject),
    };
    if field(entries, "id").is_some() {
        return Ok(None);
    }
    let jsonrpc = parse_jsonrpc_version(entries)?;
    let (method, params) = parse_method_and_params(entries)?;
    Ok(Some(McpRequest {
        jsonrpc,
        id: RequestId::Null,
        method,
        params,
    }))
}

impl McpRequest {
    /// Parse a JSON-RPC 2.0 request object. Returns `Err` for jsonrpc ≠ "2.0",
    /// a missing id or method, or malformed params — never a panic (AC-6).
    pub fn parse(value: &JsonValue) -> Result<McpRequest, McpError> {
        let entries = match value {
            JsonValue::Object(entries) => entries,
            _ => return Err(McpError::NotAnObject),
        };
        let jsonrpc = parse_jsonrpc_version(entries)?;
        let id = match field(entries, "id") {
            Some(v) => id_from_value(v)?,
            None => return Err(McpError::BadId),
        };
        let (method, params) = parse_method_and_params(entries)?;
        Ok(McpRequest {
            jsonrpc,
            id,
            method,
            params,
        })
    }

    /// Serialize back to a JSON object; `parse(to_value(..))` returns an equal
    /// request (AC-6 round-trip).
    pub fn to_value(&self) -> JsonValue {
        let mut entries: Vec<(String, JsonValue)> = Vec::with_capacity(4);
        entries.push((
            "jsonrpc".to_owned(),
            JsonValue::String(self.jsonrpc.clone()),
        ));
        entries.push(("id".to_owned(), id_to_value(&self.id)));
        entries.push(("method".to_owned(), JsonValue::String(self.method.clone())));
        if let Some(params) = &self.params {
            entries.push(("params".to_owned(), params.clone()));
        }
        JsonValue::Object(entries)
    }
}

impl McpResponse {
    /// Success response: the request id plus a `result` (no `error`).
    pub fn ok(id: RequestId, result: JsonValue) -> McpResponse {
        McpResponse {
            jsonrpc: JSONRPC_VERSION,
            id,
            result: Some(result),
            error: None,
        }
    }

    /// Error response: the request id plus an `error` (no `result`).
    pub fn error(id: RequestId, error: RpcError) -> McpResponse {
        McpResponse {
            jsonrpc: JSONRPC_VERSION,
            id,
            result: None,
            error: Some(error),
        }
    }

    /// Serialize to a JSON object: `{"jsonrpc":"2.0","id":…,"result"|"error":…}`
    /// with exactly one of result/error present.
    pub fn to_value(&self) -> JsonValue {
        let mut entries: Vec<(String, JsonValue)> = Vec::with_capacity(3);
        entries.push((
            "jsonrpc".to_owned(),
            JsonValue::String(JSONRPC_VERSION.to_owned()),
        ));
        entries.push(("id".to_owned(), id_to_value(&self.id)));
        match (&self.result, &self.error) {
            (Some(result), None) => entries.push(("result".to_owned(), result.clone())),
            (None, Some(error)) => entries.push(("error".to_owned(), error_to_value(error))),
            // Constructor invariant: exactly one is Some. Defensive branch keeps
            // this total without panicking on misuse.
            _ => entries.push(("result".to_owned(), JsonValue::Null)),
        }
        JsonValue::Object(entries)
    }
}

/// Serialize a [`RequestId`] as its JSON form.
pub fn id_to_value(id: &RequestId) -> JsonValue {
    match id {
        RequestId::Null => JsonValue::Null,
        RequestId::Number(i) => JsonValue::Number(json::JsonNumber::Int(*i)),
        RequestId::String(s) => JsonValue::String(s.clone()),
    }
}

fn id_from_value(value: &JsonValue) -> Result<RequestId, McpError> {
    match value {
        JsonValue::Null => Ok(RequestId::Null),
        JsonValue::Number(json::JsonNumber::Int(i)) => Ok(RequestId::Number(*i)),
        JsonValue::String(s) => Ok(RequestId::String(s.clone())),
        _ => Err(McpError::BadId),
    }
}

/// Serialize an [`RpcError`] as its JSON-RPC object form.
pub fn error_to_value(error: &RpcError) -> JsonValue {
    let mut entries: Vec<(String, JsonValue)> = Vec::with_capacity(3);
    entries.push((
        "code".to_owned(),
        JsonValue::Number(json::JsonNumber::Int(error.code)),
    ));
    entries.push((
        "message".to_owned(),
        JsonValue::String(error.message.clone()),
    ));
    if let Some(data) = &error.data {
        entries.push(("data".to_owned(), data.clone()));
    }
    JsonValue::Object(entries)
}

fn field<'a>(entries: &'a [(String, JsonValue)], key: &str) -> Option<&'a JsonValue> {
    // Last occurrence wins, matching Python ``json.loads`` (D-10).
    entries.iter().rev().find(|(k, _)| k == key).map(|(_, v)| v)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn request_roundtrip_survives_fields() {
        let value = json::parse(
            r#"{"jsonrpc":"2.0","id":7,"method":"tools/call","params":{"name":"run_tests"}}"#,
        )
        .unwrap();
        let req = McpRequest::parse(&value).unwrap();
        assert_eq!(req.jsonrpc, "2.0");
        assert_eq!(req.id, RequestId::Number(7));
        assert_eq!(req.method, "tools/call");
        let back = McpRequest::parse(&req.to_value()).unwrap();
        assert_eq!(back, req);
    }

    #[test]
    fn request_rejects_bad_shapes() {
        for bad in [
            r#"{"jsonrpc":"1.0","id":1,"method":"m"}"#,
            r#"{"jsonrpc":"2.0","method":"m"}"#,
            r#"{"jsonrpc":"2.0","id":1}"#,
            r#"{"jsonrpc":"2.0","id":1,"method":"m","params":5}"#,
            r#"[]"#,
        ] {
            let value = json::parse(bad).unwrap();
            assert!(
                McpRequest::parse(&value).is_err(),
                "must be rejected: {bad}"
            );
        }
    }

    #[test]
    fn notification_without_id_parses_and_is_not_a_bad_id_request() {
        let value =
            json::parse(r#"{"jsonrpc":"2.0","method":"notifications/initialized"}"#).unwrap();
        // Legacy request parsing still reports a missing id as BadId (AC-6).
        assert_eq!(McpRequest::parse(&value), Err(McpError::BadId));
        let notification = parse_notification(&value)
            .expect("valid notification shape")
            .expect("missing id is a notification");
        assert_eq!(notification.jsonrpc, "2.0");
        assert_eq!(notification.method, "notifications/initialized");
        assert_eq!(notification.id, RequestId::Null);
        assert_eq!(notification.params, None);

        // An object carrying an id is never a notification.
        let with_id = json::parse(r#"{"jsonrpc":"2.0","id":1,"method":"m"}"#).unwrap();
        assert_eq!(parse_notification(&with_id), Ok(None));
        // Non-objects and malformed no-id objects are errors, not panics.
        assert_eq!(
            parse_notification(&json::parse("[]").unwrap()),
            Err(McpError::NotAnObject)
        );
        assert_eq!(
            parse_notification(&json::parse(r#"{"jsonrpc":"2.0"}"#).unwrap()),
            Err(McpError::BadMethod)
        );
    }

    #[test]
    fn response_carries_id_and_xor_payload() {
        let req = parse_request(r#"{"jsonrpc":"2.0","id":"a1","method":"tools/list"}"#).unwrap();
        let ok = McpResponse::ok(req.id.clone(), JsonValue::Object(Vec::new()));
        let ok_value = ok.to_value();
        assert!(ok_value.get("result").is_some());
        assert!(ok_value.get("error").is_none());
        assert_eq!(
            ok_value.get("id"),
            Some(&JsonValue::String("a1".to_owned()))
        );

        let err = McpResponse::error(
            req.id.clone(),
            RpcError {
                code: ERROR_METHOD_NOT_FOUND,
                message: "nope".to_owned(),
                data: None,
            },
        );
        let err_value = err.to_value();
        assert!(err_value.get("result").is_none());
        let error_obj = err_value.get("error").expect("error member present");
        assert_eq!(
            error_obj.get("code"),
            Some(&JsonValue::Number(json::JsonNumber::Int(-32601)))
        );
    }
}
