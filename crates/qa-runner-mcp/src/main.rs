//! qa-runner-mcp — test-execution & evidence MCP server (F-017, module M-005).
//!
//! JSON-RPC 2.0 over stdio, newline-delimited frames, std only (F-016-BR-2).
//! Methods: `initialize`, `tools/list`, `tools/call`. Tools: `run_tests`
//! (literal-argv spawn with a hard timeout and Windows process-tree kill) and
//! `collect_evidence` (artifact paths per run under the Q-07 evidence root).
//! Tool names, descriptions, input schemas and required params are read from
//! `qa-core-py`'s `contracts/ipc.schema.json` (CARGO_MANIFEST_DIR-relative) —
//! never string literals (F-017-BR-3).
//!
//! SIMPLIFICATION (Q-05/GĐ4): on non-Windows the timeout monitor's
//! `child.kill()` SIGKILLs the direct child only — there is no process-TREE
//! kill. Ceiling: detached grandchildren may survive on macOS/Linux. Upgrade
//! path: the GĐ4 supervisor implements the per-platform tree kill inside the
//! isolated `kill_tree` seam (DR-6).
//!
//! SIMPLIFICATION (TM-4): after `taskkill /T /F` the only std-only tree
//! verification is taskkill's own exit status; detached grandchildren are out
//! of /T scope (documented in the threat model). Upgrade path: Job Objects on
//! Windows (rejected for now — not std-only, DR-6).

use qa_core_py::json::{self, JsonNumber, JsonValue};
use qa_core_py::{
    parse_notification, McpError, McpRequest, McpResponse, RequestId, RpcError,
    ERROR_INVALID_PARAMS, ERROR_INVALID_REQUEST, ERROR_METHOD_NOT_FOUND, ERROR_PARSE,
    TOOL_COLLECT_EVIDENCE, TOOL_RUN_TESTS, TOOL_SNAPSHOT,
};
use std::fs;
use std::io::{Read, Seek, SeekFrom, Write};
use std::path::{Path, PathBuf};
use std::process::{Command, Stdio};
use std::sync::atomic::{AtomicBool, Ordering};
use std::sync::{Arc, Mutex};
use std::time::{Duration, Instant, SystemTime, UNIX_EPOCH};

/// Reserved JSON-RPC "internal error" code used when the pinned schema cannot
/// be loaded (the server stays alive either way — design:23).
const ERROR_INTERNAL: i64 = -32603;

const SERVER_NAME: &str = "qa-runner-mcp";
const SERVER_VERSION: &str = env!("CARGO_PKG_VERSION");

/// Single source of tool names/descriptions/required params (F-016-BR-1),
/// CARGO_MANIFEST_DIR-relative (design:31). A runtime read, so a schema edit
/// is honored without recompiling this crate.
const SCHEMA_PATH: &str = concat!(
    env!("CARGO_MANIFEST_DIR"),
    "/../qa-core-py/contracts/ipc.schema.json"
);

/// Framing caps (design:23, TM-5): one request = one line, ≤ ~1 MiB.
const MAX_FRAME_BYTES: usize = 1 << 20;
/// Bounded output tails (TM-3): the last 64 KiB of each stream.
const MAX_TAIL_BYTES: u64 = 64 * 1024;
/// Upper cap on timeout_sec beyond the schema's `minimum: 1` (TM-3).
const MAX_TIMEOUT_SEC: u64 = 3600;
/// Id-segment charset [A-Za-z0-9._-]{1,64} (TM-7).
const MAX_ID_SEGMENT_LEN: usize = 64;
/// Poll cadence while a run executes (DR-6 poll try_wait).
const WAIT_POLL_MS: u64 = 20;
/// `snapshot` ceiling (M-009/F-029): at most 150 reduced nodes per call.
const MAX_SNAPSHOT_NODES: usize = 150;
/// Machine checks per `run_tests` call (F-053) — bounded request fan-out.
const MAX_CHECKS: usize = 256;
/// Hard cap on one HTTP check response (headers + body) and a total request
/// deadline covering connect, write and every read (not just one read).
const MAX_HTTP_RESPONSE_BYTES: usize = 1_048_576;
const MAX_HTTP_BODY_BYTES: usize = 1_048_576;
const CHECK_DEADLINE: Duration = Duration::from_secs(10);

/// One tool entry of `ipc.schema.json` (name/description/input_schema/required).
struct SchemaEntry {
    name: String,
    description: String,
    input_schema: JsonValue,
    required: Vec<String>,
}

/// The tools this server implements (F-017). The four workspace tools belong
/// to qa-workspace-mcp, so `tools/list` must never advertise them here.
fn is_runner_tool(name: &str) -> bool {
    name == TOOL_RUN_TESTS || name == TOOL_COLLECT_EVIDENCE || name == TOOL_SNAPSHOT
}

fn main() {
    let stdin = std::io::stdin();
    let stdout = std::io::stdout();
    let mut input = stdin.lock();
    let mut output = stdout.lock();

    // Config fixed at startup (DR-4): QA_WORKSPACE_ROOT gates cwd confinement;
    // the evidence root comes from AI_QA_EVIDENCE_ROOT or the Q-07 app-data
    // default (DR-1). Created on demand by build_evidence_dir.
    let workspace_root = std::env::var_os("QA_WORKSPACE_ROOT").map(PathBuf::from);
    let evidence_root = evidence_root_path();
    let schema = load_schema();
    match &schema {
        Ok(_) => {}
        Err(e) => log_event("schema", SCHEMA_PATH, &format!("load_failed_{e}")),
    }

    // Session registry run_id → evidence_dir (DR-3); in-memory by design.
    let mut runs: Vec<(String, PathBuf)> = Vec::new();

    let mut frame = String::new();
    loop {
        frame.clear();
        match read_frame(&mut input, &mut frame) {
            Frame::Eof => break, // stdin EOF → exit (design:23)
            Frame::TooLarge => {
                log_event("frame", "stdin", "too_large");
                emit(
                    &mut output,
                    &rpc_error(RequestId::Null, ERROR_PARSE, "frame exceeds 1 MiB cap"),
                );
                continue;
            }
            Frame::InvalidUtf8 => {
                log_event("frame", "stdin", "invalid_utf8");
                emit(
                    &mut output,
                    &rpc_error(RequestId::Null, ERROR_PARSE, "frame is not valid UTF-8"),
                );
                continue;
            }
            Frame::Ok => {}
        }
        // Windows CRLF: the framing separator is \n (design:23).
        if frame.ends_with('\r') {
            frame.pop();
        }
        if frame.trim().is_empty() {
            continue;
        }
        let value = match json::parse(&frame) {
            Ok(v) => v,
            Err(e) => {
                log_event("parse", "", &format!("error_{e}"));
                emit(
                    &mut output,
                    &rpc_error(RequestId::Null, ERROR_PARSE, "invalid JSON"),
                );
                continue;
            }
        };
        let req = match McpRequest::parse(&value) {
            Ok(r) => r,
            Err(McpError::BadId) => {
                // JSON-RPC 2.0 §4.1: an object with no `id` member is a
                // Notification and the server MUST NOT reply to it (not even
                // -32600). `parse_notification` returns Ok(None) only when an
                // `id` member is present, i.e. a genuinely bad id.
                match parse_notification(&value) {
                    Ok(Some(notification)) => {
                        log_event("notification", &notification.method, "received");
                        // Handle the notification, but emit no response.
                        let _ = dispatch(
                            &notification,
                            &schema,
                            &workspace_root,
                            &evidence_root,
                            &mut runs,
                        );
                        continue;
                    }
                    Ok(None) => {
                        log_event("request", "", "invalid_request_BadId");
                        emit(
                            &mut output,
                            &rpc_error(RequestId::Null, ERROR_INVALID_REQUEST, "Invalid Request"),
                        );
                        continue;
                    }
                    Err(e) => {
                        // No id member at all: still never reply to it.
                        log_event("notification", "", &format!("invalid_notification_{e}"));
                        continue;
                    }
                }
            }
            Err(McpError::Json(e)) => {
                log_event("request", "", &format!("json_error_{e}"));
                emit(
                    &mut output,
                    &rpc_error(RequestId::Null, ERROR_PARSE, "invalid JSON"),
                );
                continue;
            }
            Err(e) => {
                // Shape errors (incl. top-level arrays = banned batches, TM-5)
                // are -32600 Invalid Request, never dispatched.
                log_event("request", "", &format!("invalid_request_{e}"));
                emit(
                    &mut output,
                    &rpc_error(RequestId::Null, ERROR_INVALID_REQUEST, "Invalid Request"),
                );
                continue;
            }
        };
        log_event(
            "request",
            &format!("{} {}", id_label(&req.id), req.method),
            "received",
        );
        let response = dispatch(&req, &schema, &workspace_root, &evidence_root, &mut runs);
        emit(&mut output, &response);
    }
}

/// Read one \n-delimited frame with a hard byte cap (TM-5). On overflow the
/// rest of the line is drained so the next request parses cleanly. Bytes are
/// collected raw and decoded as UTF-8 once, so multibyte characters survive
/// the frame intact and invalid UTF-8 is rejected instead of corrupted.
fn read_frame(input: &mut std::io::StdinLock<'static>, frame: &mut String) -> Frame {
    frame.clear();
    let mut bytes: Vec<u8> = Vec::new();
    let mut byte = [0u8; 1];
    loop {
        match input.read(&mut byte) {
            Ok(0) => {
                // Final frame without a trailing newline: process it when it
                // carries bytes, otherwise stdin is exhausted.
                if bytes.is_empty() {
                    return Frame::Eof;
                }
                return finish_frame(bytes, frame);
            }
            Ok(_) => {
                if byte[0] == b'\n' {
                    return finish_frame(bytes, frame);
                }
                if bytes.len() >= MAX_FRAME_BYTES {
                    loop {
                        match input.read(&mut byte) {
                            Ok(0) => return Frame::TooLarge,
                            Ok(_) => {
                                if byte[0] == b'\n' {
                                    return Frame::TooLarge;
                                }
                            }
                            Err(_) => return Frame::TooLarge,
                        }
                    }
                }
                bytes.push(byte[0]);
            }
            Err(_) => return Frame::Eof,
        }
    }
}

fn finish_frame(bytes: Vec<u8>, frame: &mut String) -> Frame {
    match String::from_utf8(bytes) {
        Ok(text) => {
            *frame = text;
            Frame::Ok
        }
        Err(_) => Frame::InvalidUtf8,
    }
}

enum Frame {
    Ok,
    Eof,
    TooLarge,
    InvalidUtf8,
}

/// Method dispatch. Every path returns a response; nothing here panics.
fn dispatch(
    req: &McpRequest,
    schema: &Result<Vec<SchemaEntry>, String>,
    workspace_root: &Option<PathBuf>,
    evidence_root: &Path,
    runs: &mut Vec<(String, PathBuf)>,
) -> McpResponse {
    match req.method.as_str() {
        "initialize" => {
            let info = JsonValue::Object(vec![
                ("name".to_owned(), JsonValue::String(SERVER_NAME.to_owned())),
                (
                    "version".to_owned(),
                    JsonValue::String(SERVER_VERSION.to_owned()),
                ),
            ]);
            McpResponse::ok(
                req.id.clone(),
                JsonValue::Object(vec![("serverInfo".to_owned(), info)]),
            )
        }
        "tools/list" => {
            let entries = match schema {
                Ok(entries) => entries,
                Err(e) => {
                    return rpc_error(
                        req.id.clone(),
                        ERROR_INTERNAL,
                        &format!("schema unavailable: {e}"),
                    )
                }
            };
            // Names/descriptions/order come from the schema (F-017-BR-3), but a
            // server advertises only the tools it implements: the runner serves
            // run_tests, collect_evidence and the additive snapshot tool
            // (M-009/F-029); the four workspace tools stay with qa-workspace-mcp.
            // A workspace tool name stays -32601 (AC-10).
            let tools = entries
                .iter()
                .filter(|entry| is_runner_tool(&entry.name))
                .map(entry_to_json)
                .collect();
            McpResponse::ok(
                req.id.clone(),
                JsonValue::Object(vec![("tools".to_owned(), JsonValue::Array(tools))]),
            )
        }
        "tools/call" => call_tool(req, schema, workspace_root, evidence_root, runs),
        _ => rpc_error(req.id.clone(), ERROR_METHOD_NOT_FOUND, "Method not found"),
    }
}

fn call_tool(
    req: &McpRequest,
    schema: &Result<Vec<SchemaEntry>, String>,
    workspace_root: &Option<PathBuf>,
    evidence_root: &Path,
    runs: &mut Vec<(String, PathBuf)>,
) -> McpResponse {
    let params = match &req.params {
        Some(JsonValue::Object(entries)) => entries,
        _ => {
            return rpc_error(
                req.id.clone(),
                ERROR_INVALID_PARAMS,
                "tools/call requires object params {name, arguments}",
            )
        }
    };
    let name = match as_str_field(params, "name") {
        Some(n) if !n.is_empty() => n,
        _ => {
            return rpc_error(
                req.id.clone(),
                ERROR_INVALID_PARAMS,
                "tools/call requires a non-empty string name",
            )
        }
    };
    let arguments = match get_field(params, "arguments") {
        Some(JsonValue::Object(entries)) => entries,
        _ => {
            return rpc_error(
                req.id.clone(),
                ERROR_INVALID_PARAMS,
                "tools/call requires an object arguments",
            )
        }
    };
    let entry = match schema {
        Ok(entries) => entries.iter().find(|e| e.name == name),
        Err(e) => {
            return rpc_error(
                req.id.clone(),
                ERROR_INTERNAL,
                &format!("schema unavailable: {e}"),
            )
        }
    };
    let entry = match entry {
        // Unknown tool name — including the 4 workspace tools this server does
        // not implement — is -32601 Method not found (AC-10).
        None => {
            return rpc_error(
                req.id.clone(),
                ERROR_METHOD_NOT_FOUND,
                &format!("Unknown tool: {name}"),
            )
        }
        Some(e) => e,
    };
    // TM-6: every required param is enforced from the schema → -32602 on
    // absence, for BOTH runner tools (not just run_tests).
    for required in &entry.required {
        if get_field(arguments, required).is_none() {
            return rpc_error(
                req.id.clone(),
                ERROR_INVALID_PARAMS,
                &format!("Missing required parameter: {required}"),
            );
        }
    }
    match name {
        TOOL_RUN_TESTS => run_tests(req, arguments, workspace_root, evidence_root, runs),
        TOOL_COLLECT_EVIDENCE => collect_evidence(req, arguments, evidence_root, runs),
        TOOL_SNAPSHOT => snapshot(req, arguments),
        _ => rpc_error(
            req.id.clone(),
            ERROR_METHOD_NOT_FOUND,
            &format!("Unknown tool: {name}"),
        ),
    }
}

/// Browser backend seam for `snapshot` (M-009/F-029). The server never fetches
/// a network page itself: a backend decides how a URL becomes a reduced tree,
/// and "no backend configured" is a typed tool error — never a panic, never raw
/// HTML (ADR-003: the LLM only ever sees the reduced tree).
trait BrowserBackend {
    fn snapshot(&self, url: &str, include_iframes: bool) -> Result<JsonValue, String>;
}

/// Deterministic backend for tests and the desktop demo: a JSON fixture
/// `{"nodes": [...], "meta": {...}}` on disk, truncated to the 150-node cap.
struct FixtureBackend {
    path: PathBuf,
}

impl BrowserBackend for FixtureBackend {
    fn snapshot(&self, url: &str, include_iframes: bool) -> Result<JsonValue, String> {
        let text = fs::read_to_string(&self.path)
            .map_err(|e| format!("snapshot fixture unreadable: {e}"))?;
        let parsed =
            json::parse(&text).map_err(|e| format!("snapshot fixture is not JSON: {e}"))?;
        let nodes = parsed
            .get("nodes")
            .and_then(JsonValue::as_array)
            .ok_or_else(|| "snapshot fixture needs a nodes array".to_owned())?;
        let total = nodes.len();
        let kept: Vec<JsonValue> = nodes.iter().take(MAX_SNAPSHOT_NODES).cloned().collect();
        let fixture_meta = parsed
            .get("meta")
            .cloned()
            .unwrap_or(JsonValue::Object(Vec::new()));
        log_event("snapshot", "fixture", "ok");
        Ok(JsonValue::Object(vec![
            ("nodes".to_owned(), JsonValue::Array(kept)),
            (
                "meta".to_owned(),
                JsonValue::Object(vec![
                    ("url".to_owned(), JsonValue::String(url.to_owned())),
                    (
                        "include_iframes".to_owned(),
                        JsonValue::Bool(include_iframes),
                    ),
                    (
                        "node_count".to_owned(),
                        JsonValue::Number(JsonNumber::Int(total.min(MAX_SNAPSHOT_NODES) as i64)),
                    ),
                    (
                        "total_nodes".to_owned(),
                        JsonValue::Number(JsonNumber::Int(total as i64)),
                    ),
                    (
                        "truncated".to_owned(),
                        JsonValue::Bool(total > MAX_SNAPSHOT_NODES),
                    ),
                    (
                        "backend".to_owned(),
                        JsonValue::String("fixture".to_owned()),
                    ),
                    ("fixture_meta".to_owned(), fixture_meta),
                ]),
            ),
        ]))
    }
}

/// Resolve the backend per call from the environment: tests spawn one server
/// per scenario, so nothing is cached at process start.
fn snapshot_backend() -> Result<Box<dyn BrowserBackend>, String> {
    match std::env::var("QA_SNAPSHOT_BACKEND").ok().as_deref() {
        Some("fixture") => {
            let path = std::env::var("QA_SNAPSHOT_FIXTURE").map_err(|_| {
                "QA_SNAPSHOT_BACKEND=fixture requires QA_SNAPSHOT_FIXTURE".to_owned()
            })?;
            if path.is_empty() {
                return Err("QA_SNAPSHOT_FIXTURE is empty".to_owned());
            }
            // The fixture is a file the operator points at, so confine it to a
            // declared root: canonicalize both sides (symlinks resolved) and
            // prefix-check, the same containment the evidence helpers use.
            let root = std::env::var("QA_SNAPSHOT_ROOT").map_err(|_| {
                "QA_SNAPSHOT_BACKEND=fixture requires QA_SNAPSHOT_ROOT (the fixture must \
                 live inside that directory)"
                    .to_owned()
            })?;
            let canonical_root = fs::canonicalize(&root)
                .map_err(|e| format!("QA_SNAPSHOT_ROOT does not exist: {e}"))?;
            let canonical = fs::canonicalize(&path)
                .map_err(|e| format!("QA_SNAPSHOT_FIXTURE does not exist: {e}"))?;
            if !path_is_within(&canonical, &canonical_root) {
                return Err("QA_SNAPSHOT_FIXTURE resolves outside QA_SNAPSHOT_ROOT".to_owned());
            }
            if !canonical.is_file() {
                return Err("QA_SNAPSHOT_FIXTURE is not a regular file".to_owned());
            }
            Ok(Box::new(FixtureBackend { path: canonical }))
        }
        Some(other) => Err(format!("unknown QA_SNAPSHOT_BACKEND {other:?}")),
        None => Err(
            "snapshot backend not configured: set QA_SNAPSHOT_BACKEND=fixture and \
             QA_SNAPSHOT_FIXTURE=<path> (no network snapshot is attempted)"
                .to_owned(),
        ),
    }
}

/// `snapshot` (M-009/F-029): reduced a11y tree for one URL, ≤150 nodes.
fn snapshot(req: &McpRequest, arguments: &[(String, JsonValue)]) -> McpResponse {
    let url = match as_str_field(arguments, "url") {
        Some(url) if !url.trim().is_empty() => url,
        _ => {
            return rpc_error(
                req.id.clone(),
                ERROR_INVALID_PARAMS,
                "snapshot requires a non-empty string url",
            )
        }
    };
    let include_iframes = match get_field(arguments, "include_iframes") {
        Some(JsonValue::Bool(flag)) => *flag,
        Some(_) => {
            return rpc_error(
                req.id.clone(),
                ERROR_INVALID_PARAMS,
                "include_iframes must be a boolean",
            )
        }
        None => false,
    };
    let backend = match snapshot_backend() {
        Ok(backend) => backend,
        Err(e) => {
            log_event("snapshot", "snapshot", "refused");
            return tool_error(req, &e);
        }
    };
    match backend.snapshot(url, include_iframes) {
        Ok(content) => tool_ok(req, content),
        Err(e) => {
            log_event("snapshot", "snapshot", "error");
            tool_error(req, &e)
        }
    }
}

fn run_tests(
    req: &McpRequest,
    arguments: &[(String, JsonValue)],
    workspace_root: &Option<PathBuf>,
    evidence_root: &Path,
    runs: &mut Vec<(String, PathBuf)>,
) -> McpResponse {
    let id = req.id.clone();
    // Boundary/schema validation — every shape violation is -32602 (AC-11).
    let command = match as_str_field(arguments, "command") {
        Some(c) if !c.is_empty() => c,
        _ => {
            return rpc_error(
                id,
                ERROR_INVALID_PARAMS,
                "command must be a non-empty string",
            )
        }
    };
    let timeout_sec = match get_field(arguments, "timeout_sec").and_then(as_i64) {
        Some(t) if t > 0 && (t as u64) <= MAX_TIMEOUT_SEC => t as u64,
        Some(_) => {
            return rpc_error(
                id,
                ERROR_INVALID_PARAMS,
                &format!("timeout_sec must be an integer in 1..={MAX_TIMEOUT_SEC}"),
            )
        }
        None => return rpc_error(id, ERROR_INVALID_PARAMS, "timeout_sec must be an integer"),
    };
    let args: Vec<String> = match get_field(arguments, "args") {
        None => Vec::new(),
        Some(JsonValue::Array(items)) => {
            let mut out = Vec::with_capacity(items.len());
            for item in items {
                match item.as_str() {
                    Some(s) => out.push(s.to_owned()),
                    None => {
                        return rpc_error(
                            id,
                            ERROR_INVALID_PARAMS,
                            "args must contain only strings",
                        )
                    }
                }
            }
            out
        }
        Some(_) => return rpc_error(id, ERROR_INVALID_PARAMS, "args must be an array of strings"),
    };
    // Additive machine checks (F-053). A malformed shape is -32602 BEFORE any
    // spawn, so a bad request never starts a child.
    let checks = match parse_checks(arguments) {
        Ok(value) => value,
        Err(message) => return rpc_error(id, ERROR_INVALID_PARAMS, &message),
    };
    // cwd confinement (TM-3): must exist, be a dir, and stay inside
    // QA_WORKSPACE_ROOT when the spawner set it (DR-4).
    let cwd: Option<PathBuf> = match get_field(arguments, "cwd") {
        None => None,
        Some(JsonValue::String(s)) => match confine_cwd(Path::new(s), workspace_root) {
            Ok(p) => Some(p),
            Err(e) => return rpc_error(id, ERROR_INVALID_PARAMS, &e),
        },
        Some(_) => return rpc_error(id, ERROR_INVALID_PARAMS, "cwd must be a string"),
    };
    // Id segments (TM-7): charset-validated BEFORE any filesystem work.
    let project_id = match opt_id_segment(arguments, "project_id") {
        Ok(v) => v,
        Err(e) => return rpc_error(id, ERROR_INVALID_PARAMS, &e),
    };
    let run_id = match opt_id_segment(arguments, "run_id") {
        Ok(v) => v,
        Err(e) => return rpc_error(id, ERROR_INVALID_PARAMS, &e),
    };
    let case_id = match opt_id_segment(arguments, "case_id") {
        Ok(v) => v,
        Err(e) => return rpc_error(id, ERROR_INVALID_PARAMS, &e),
    };
    let run_id = run_id.unwrap_or_else(generate_run_id);

    // Reusing a run_id must not overwrite earlier evidence (M-34): refuse a
    // duplicate already registered in this session with an explicit error.
    if runs.iter().any(|(existing, _)| existing == &run_id) {
        log_event("run_tests", &run_id, "duplicate_run_id");
        return tool_error(req, &format!("run_id already used: {run_id}"));
    }

    // Evidence dir: root + supplied segments in order (DR-3); run_id is
    // always present, project_id/case_id optional.
    let mut segments: Vec<&str> = Vec::with_capacity(3);
    if let Some(p) = &project_id {
        segments.push(p);
    }
    segments.push(&run_id);
    if let Some(c) = &case_id {
        segments.push(c);
    }
    let evidence_dir = match build_evidence_dir(evidence_root, &segments) {
        Ok(p) => p,
        // Filesystem-level refusal (planted symlink, IO failure) is a tool
        // error, not a params error: the caller's shape was already accepted.
        Err(e) => return tool_error(req, &format!("evidence dir refused: {e}")),
    };

    let start = Instant::now();
    let stdout_path = evidence_dir.join("stdout.log");
    let stderr_path = evidence_dir.join("stderr.log");
    // Atomic no-follow creation (M-32): create_new + OPEN_REPARSE_POINT /
    // O_NOFOLLOW closes the stat-then-create TOCTOU window and refuses any
    // pre-existing symlink, directory or earlier evidence file without
    // truncating its target.
    let stdout_file = match create_capture_file(&stdout_path) {
        Ok(f) => f,
        Err(e) => return tool_error(req, &format!("create stdout capture: {e}")),
    };
    let stderr_file = match create_capture_file(&stderr_path) {
        Ok(f) => f,
        Err(e) => return tool_error(req, &format!("create stderr capture: {e}")),
    };

    // Literal argv, no shell (TM-3): Command::new never interprets `&&`, `|`,
    // metacharacters — they reach the child as plain arguments.
    let mut cmd = Command::new(command);
    // F-1: the case child starts from a cleared environment. Only the names the
    // child needs to resolve its own program get through — never a parent token
    // or credential.
    cmd.env_clear();
    for name in [
        "PATH",
        "SystemRoot",
        "SystemDrive",
        "PATHEXT",
        "COMSPEC",
        "TEMP",
        "TMP",
        "HOME",
        "USERPROFILE",
        "LANG",
        "LC_ALL",
        "PYTHONIOENCODING",
    ] {
        if let Ok(value) = std::env::var(name) {
            cmd.env(name, value);
        }
    }
    cmd.args(&args)
        .stdin(Stdio::null())
        .stdout(Stdio::from(stdout_file))
        .stderr(Stdio::from(stderr_file));
    if let Some(cwd) = &cwd {
        cmd.current_dir(cwd);
    }
    let child = match cmd.spawn() {
        Ok(c) => c,
        Err(e) => {
            log_event("run_tests", command, "spawn_failed");
            // Do not leave empty capture files behind: they would poison a
            // retry with the same run_id (create_new refuses an existing file).
            let _ = std::fs::remove_file(&stdout_path);
            let _ = std::fs::remove_file(&stderr_path);
            return tool_error(req, &format!("spawn failed: {e}"));
        }
    };

    // Registry entry (DR-3) so collect_evidence can find this run. The capture
    // files exist from spawn on, so timed-out runs are collectable too.
    runs.push((run_id.clone(), evidence_dir.clone()));

    let child = Arc::new(Mutex::new(child));
    let timed_out = Arc::new(AtomicBool::new(false));
    let finished = Arc::new(AtomicBool::new(false));
    let monitor_child = Arc::clone(&child);
    let monitor_flag = Arc::clone(&timed_out);
    let monitor_finished = Arc::clone(&finished);
    let deadline = Duration::from_secs(timeout_sec);

    // Timeout monitor (dispatch: thread + child.kill(); DR-6 poll try_wait):
    // sleeps to the deadline WITHOUT holding the lock, then checks liveness
    // and kills. Main polls try_wait() — the Some(status) it gets IS the
    // reap, so no zombie survives (TM-4).
    let monitor = std::thread::spawn(move || {
        // Wake as soon as the main loop reaps the child. Sleeping the whole
        // deadline here would block join() below for that long, stretching a
        // millisecond run to its full timeout (a 50-case campaign would then
        // take 50 * timeout_sec).
        let step = Duration::from_millis(50);
        let mut waited = Duration::ZERO;
        while waited < deadline {
            if monitor_finished.load(Ordering::SeqCst) {
                return;
            }
            std::thread::sleep(step);
            waited += step;
        }
        let mut guard = match monitor_child.lock() {
            Ok(g) => g,
            Err(_) => return,
        };
        if guard.try_wait().ok().flatten().is_none() {
            kill_tree(guard.id());
            let _ = guard.kill();
            monitor_flag.store(true, Ordering::SeqCst);
        }
    });

    let status = loop {
        {
            let mut guard = match child.lock() {
                Ok(g) => g,
                Err(_) => break None,
            };
            if let Ok(Some(status)) = guard.try_wait() {
                break Some(status);
            }
        }
        std::thread::sleep(Duration::from_millis(WAIT_POLL_MS));
    };
    finished.store(true, Ordering::SeqCst);
    let _ = monitor.join(); // taskkill (when run) completes before we report
    let was_timeout = timed_out.load(Ordering::SeqCst);
    let duration_ms = start.elapsed().as_millis();

    let stdout_tail = read_tail(&stdout_path);
    let stderr_tail = read_tail(&stderr_path);
    // Counts only when the output parses "N passed, M failed" (AC-15).
    let counts = parse_counts(&stdout_tail).or_else(|| parse_counts(&stderr_tail));

    let mut fields: Vec<(String, JsonValue)> = Vec::with_capacity(9);
    // M-32: echo the effective run_id (supplied or server-generated) so a
    // caller that omitted it can still address the written evidence.
    fields.push(("run_id".to_owned(), JsonValue::String(run_id.clone())));
    fields.push(("timed_out".to_owned(), JsonValue::Bool(was_timeout)));
    fields.push((
        "duration_ms".to_owned(),
        JsonValue::Number(JsonNumber::Int(duration_ms as i64)),
    ));
    fields.push(("stdout_tail".to_owned(), JsonValue::String(stdout_tail)));
    fields.push(("stderr_tail".to_owned(), JsonValue::String(stderr_tail)));
    fields.push((
        "evidence_dir".to_owned(),
        JsonValue::String(evidence_dir.display().to_string()),
    ));
    if !was_timeout {
        // Design:25 — a timeout reports no exit_code.
        if let Some(code) = status.and_then(|s| s.code()) {
            fields.push((
                "exit_code".to_owned(),
                JsonValue::Number(JsonNumber::Int(code as i64)),
            ));
        }
    }
    if let Some((passed, failed)) = counts {
        fields.push((
            "passed".to_owned(),
            JsonValue::Number(JsonNumber::Int(passed as i64)),
        ));
        fields.push((
            "failed".to_owned(),
            JsonValue::Number(JsonNumber::Int(failed as i64)),
        ));
    }
    if let Some(specs) = &checks {
        fields.push((
            "check_results".to_owned(),
            JsonValue::Array(run_checks(specs)),
        ));
    }
    log_event(
        "run_tests",
        command,
        if was_timeout { "timeout" } else { "ok" },
    );
    tool_ok(req, JsonValue::Object(fields))
}

// -- F-053 machine checks (AC-38..AC-41) --------------------------------------
// A check is an HTTP request against a loopback endpoint; the answer is PASS /
// FAIL / UNSUPPORTED. Remote hosts, non-loopback addresses and TLS are refused
// before a socket is opened, redirects are never followed, and the query string
// never enters the result.

struct CheckSpec {
    index: i64,
    url: String,
    expected_status: i64,
    pointers: Vec<(String, JsonValue)>,
}

fn object_field<'a>(fields: &'a [(String, JsonValue)], name: &str) -> Option<&'a JsonValue> {
    fields
        .iter()
        .rev()
        .find(|(key, _)| key == name)
        .map(|(_, value)| value)
}

fn json_as_str(value: &JsonValue) -> Option<&str> {
    match value {
        JsonValue::String(text) => Some(text.as_str()),
        _ => None,
    }
}

fn parse_checks(arguments: &[(String, JsonValue)]) -> Result<Option<Vec<CheckSpec>>, String> {
    let raw = match get_field(arguments, "checks") {
        None => return Ok(None),
        Some(JsonValue::Array(items)) => items,
        Some(_) => return Err("checks must be an array".to_owned()),
    };
    if raw.len() > MAX_CHECKS {
        return Err(format!(
            "checks exceeds the maximum of {MAX_CHECKS} entries"
        ));
    }
    let mut specs = Vec::with_capacity(raw.len());
    for item in raw {
        let fields = match item {
            JsonValue::Object(fields) => fields,
            _ => return Err("each check must be an object".to_owned()),
        };
        let index = object_field(fields, "index")
            .and_then(as_i64)
            .ok_or_else(|| "check.index must be an integer".to_owned())?;
        let kind = object_field(fields, "kind")
            .and_then(json_as_str)
            .ok_or_else(|| "check.kind is required".to_owned())?;
        if kind != "http_response" {
            return Err("check.kind must be http_response".to_owned());
        }
        let url = object_field(fields, "url")
            .and_then(json_as_str)
            .ok_or_else(|| "check.url must be a string".to_owned())?;
        if url.is_empty() {
            return Err("check.url must not be empty".to_owned());
        }
        let method = object_field(fields, "method")
            .and_then(json_as_str)
            .ok_or_else(|| "check.method is required".to_owned())?;
        if method != "GET" {
            return Err("check.method must be GET".to_owned());
        }
        let expected_status = object_field(fields, "expected_status")
            .and_then(as_i64)
            .ok_or_else(|| "check.expected_status must be an integer".to_owned())?;
        let mut pointers = Vec::new();
        if let Some(value) = object_field(fields, "json_pointers") {
            let list = match value {
                JsonValue::Array(list) => list,
                _ => return Err("check.json_pointers must be an array".to_owned()),
            };
            for pointer_value in list {
                let pointer_fields = match pointer_value {
                    JsonValue::Object(fields) => fields,
                    _ => return Err("json pointer entries must be objects".to_owned()),
                };
                let pointer = object_field(pointer_fields, "pointer")
                    .and_then(json_as_str)
                    .ok_or_else(|| "json pointer.pointer must be a string".to_owned())?;
                let equals = object_field(pointer_fields, "equals")
                    .ok_or_else(|| "json pointer.equals is required".to_owned())?;
                pointers.push((pointer.to_owned(), equals.clone()));
            }
        }
        specs.push(CheckSpec {
            index,
            url: url.to_owned(),
            expected_status,
            pointers,
        });
    }
    Ok(Some(specs))
}

fn run_checks(specs: &[CheckSpec]) -> Vec<JsonValue> {
    specs.iter().map(check_result).collect()
}

fn check_result(spec: &CheckSpec) -> JsonValue {
    let (status, detail, observed) = evaluate_http(spec);
    let mut fields = vec![
        (
            "index".to_owned(),
            JsonValue::Number(JsonNumber::Int(spec.index)),
        ),
        (
            "kind".to_owned(),
            JsonValue::String("http_response".to_owned()),
        ),
        ("source".to_owned(), JsonValue::String("machine".to_owned())),
        ("status".to_owned(), JsonValue::String(status.to_owned())),
        ("detail".to_owned(), JsonValue::String(detail)),
    ];
    if let Some(code) = observed {
        fields.push((
            "observed_status".to_owned(),
            JsonValue::Number(JsonNumber::Int(code as i64)),
        ));
    }
    JsonValue::Object(fields)
}

fn find_bytes(haystack: &[u8], needle: &[u8]) -> Option<usize> {
    if needle.is_empty() {
        return Some(0);
    }
    haystack
        .windows(needle.len())
        .position(|window| window == needle)
}

enum StreamEvent {
    Data,
    Eof,
    Deadline,
    Error(String),
    Cap,
}

fn read_more(
    stream: &mut std::net::TcpStream,
    deadline: Instant,
    buffer: &mut Vec<u8>,
    limit: usize,
) -> StreamEvent {
    let now = Instant::now();
    if now >= deadline {
        return StreamEvent::Deadline;
    }
    let remaining = deadline.saturating_duration_since(now);
    if stream.set_read_timeout(Some(remaining)).is_err() {
        return StreamEvent::Error("cannot set read timeout".to_owned());
    }
    let mut chunk = [0u8; 8192];
    match stream.read(&mut chunk) {
        Ok(0) => StreamEvent::Eof,
        Ok(n) => {
            if buffer.len().saturating_add(n) > limit {
                let room = limit.saturating_sub(buffer.len());
                buffer.extend_from_slice(&chunk[..room]);
                StreamEvent::Cap
            } else {
                buffer.extend_from_slice(&chunk[..n]);
                StreamEvent::Data
            }
        }
        Err(error) => match error.kind() {
            std::io::ErrorKind::WouldBlock | std::io::ErrorKind::TimedOut => StreamEvent::Deadline,
            _ => StreamEvent::Error(error.to_string()),
        },
    }
}

enum ChunkedBody {
    Complete(Vec<u8>),
    Incomplete,
    Invalid(String),
}

fn decode_chunked(mut data: &[u8]) -> ChunkedBody {
    let mut out: Vec<u8> = Vec::new();
    loop {
        let line_end = match find_bytes(data, b"\r\n") {
            Some(index) => index,
            None => return ChunkedBody::Incomplete,
        };
        let line = &data[..line_end];
        let size_text = line.split(|&b| b == b';').next().unwrap_or(&[]);
        let size_text = match std::str::from_utf8(size_text) {
            Ok(text) => text.trim(),
            Err(_) => return ChunkedBody::Invalid("invalid chunk size".to_owned()),
        };
        let size = match usize::from_str_radix(size_text, 16) {
            Ok(size) => size,
            Err(_) => return ChunkedBody::Invalid("invalid chunk size".to_owned()),
        };
        data = &data[line_end + 2..];
        if size == 0 {
            if data.starts_with(b"\r\n") || find_bytes(data, b"\r\n\r\n").is_some() {
                return ChunkedBody::Complete(out);
            }
            return ChunkedBody::Incomplete;
        }
        if size > MAX_HTTP_BODY_BYTES.saturating_sub(out.len()) {
            return ChunkedBody::Invalid("response body exceeds 1 MiB cap".to_owned());
        }
        if data.len() < size.saturating_add(2) {
            return ChunkedBody::Incomplete;
        }
        out.extend_from_slice(&data[..size]);
        if &data[size..size + 2] != b"\r\n" {
            return ChunkedBody::Invalid("malformed chunk terminator".to_owned());
        }
        data = &data[size + 2..];
    }
}

fn read_http_response(
    stream: &mut std::net::TcpStream,
    deadline: Instant,
) -> (Option<u16>, Result<Vec<u8>, String>) {
    let mut buffer: Vec<u8> = Vec::new();
    let header_end = loop {
        if let Some(position) = find_bytes(&buffer, b"\r\n\r\n") {
            break position;
        }
        match read_more(stream, deadline, &mut buffer, MAX_HTTP_RESPONSE_BYTES) {
            StreamEvent::Data => continue,
            StreamEvent::Eof => {
                return (
                    None,
                    Err("connection closed before HTTP headers completed".to_owned()),
                )
            }
            StreamEvent::Deadline => return (None, Err("request deadline exceeded".to_owned())),
            StreamEvent::Error(error) => {
                return (None, Err(format!("response read failed: {error}")))
            }
            StreamEvent::Cap => return (None, Err("response headers exceed 1 MiB cap".to_owned())),
        }
    };
    let head = String::from_utf8_lossy(&buffer[..header_end]);
    let mut lines = head.split("\r\n");
    let status_line = lines.next().unwrap_or("");
    let status = status_line
        .split_whitespace()
        .nth(1)
        .and_then(|code| code.parse::<u16>().ok());
    let status = match status {
        Some(code) => code,
        None => return (None, Err("malformed HTTP status line".to_owned())),
    };
    let mut content_length: Option<usize> = None;
    let mut chunked = false;
    for line in lines {
        if line.is_empty() {
            continue;
        }
        let (name, value) = match line.split_once(':') {
            Some(pair) => pair,
            None => return (Some(status), Err("malformed HTTP header".to_owned())),
        };
        let name = name.trim();
        let value = value.trim();
        if name.eq_ignore_ascii_case("content-length") {
            let parsed = match value.parse::<usize>() {
                Ok(parsed) => parsed,
                Err(_) => {
                    return (
                        Some(status),
                        Err("invalid Content-Length header".to_owned()),
                    )
                }
            };
            if let Some(previous) = content_length {
                if previous != parsed {
                    return (
                        Some(status),
                        Err("conflicting Content-Length headers".to_owned()),
                    );
                }
            }
            content_length = Some(parsed);
        } else if name.eq_ignore_ascii_case("transfer-encoding")
            && value
                .split(',')
                .any(|coding| coding.trim().eq_ignore_ascii_case("chunked"))
        {
            chunked = true;
        }
    }
    let body_start = header_end + 4;
    if chunked {
        loop {
            match decode_chunked(&buffer[body_start..]) {
                ChunkedBody::Complete(body) => return (Some(status), Ok(body)),
                ChunkedBody::Invalid(reason) => return (Some(status), Err(reason)),
                ChunkedBody::Incomplete => {
                    match read_more(stream, deadline, &mut buffer, MAX_HTTP_RESPONSE_BYTES) {
                        StreamEvent::Data => continue,
                        StreamEvent::Eof => {
                            return (
                                Some(status),
                                Err("chunked response body truncated".to_owned()),
                            )
                        }
                        StreamEvent::Deadline => {
                            return (Some(status), Err("request deadline exceeded".to_owned()))
                        }
                        StreamEvent::Error(error) => {
                            return (Some(status), Err(format!("response read failed: {error}")))
                        }
                        StreamEvent::Cap => {
                            return (Some(status), Err("response exceeds 1 MiB cap".to_owned()))
                        }
                    }
                }
            }
        }
    }
    if let Some(length) = content_length {
        if length > MAX_HTTP_BODY_BYTES
            || body_start.saturating_add(length) > MAX_HTTP_RESPONSE_BYTES
        {
            return (
                Some(status),
                Err("response body exceeds 1 MiB cap".to_owned()),
            );
        }
        let total = body_start + length;
        loop {
            if buffer.len() >= total {
                return (Some(status), Ok(buffer[body_start..total].to_vec()));
            }
            match read_more(stream, deadline, &mut buffer, MAX_HTTP_RESPONSE_BYTES) {
                StreamEvent::Data => continue,
                StreamEvent::Eof => {
                    let got = buffer.len().saturating_sub(body_start);
                    return (
                        Some(status),
                        Err(format!("response body truncated ({got} of {length} bytes)")),
                    );
                }
                StreamEvent::Deadline => {
                    return (Some(status), Err("request deadline exceeded".to_owned()))
                }
                StreamEvent::Error(error) => {
                    return (Some(status), Err(format!("response read failed: {error}")))
                }
                StreamEvent::Cap => {
                    return (Some(status), Err("response exceeds 1 MiB cap".to_owned()))
                }
            }
        }
    }
    loop {
        match read_more(stream, deadline, &mut buffer, MAX_HTTP_RESPONSE_BYTES) {
            StreamEvent::Data => continue,
            StreamEvent::Eof => return (Some(status), Ok(buffer[body_start..].to_vec())),
            StreamEvent::Deadline => {
                return (Some(status), Err("request deadline exceeded".to_owned()))
            }
            StreamEvent::Error(error) => {
                return (Some(status), Err(format!("response read failed: {error}")))
            }
            StreamEvent::Cap => {
                return (Some(status), Err("response exceeds 1 MiB cap".to_owned()))
            }
        }
    }
}

fn evaluate_http(spec: &CheckSpec) -> (&'static str, String, Option<u16>) {
    use std::net::{TcpStream, ToSocketAddrs};

    let (host, port, path_with_query, path_only) = match parse_http_url(&spec.url) {
        Ok(parts) => parts,
        Err(reason) => return ("UNSUPPORTED", reason, None),
    };
    let deadline = Instant::now() + CHECK_DEADLINE;
    let addrs: Vec<_> = match (host.as_str(), port).to_socket_addrs() {
        Ok(iter) => iter.collect(),
        Err(error) => return ("FAIL", format!("resolve failed: {error}"), None),
    };
    if addrs.is_empty() || !addrs.iter().all(|addr| addr.ip().is_loopback()) {
        return ("UNSUPPORTED", "non-loopback address".to_owned(), None);
    }
    let mut stream =
        match TcpStream::connect_timeout(&addrs[0], Duration::from_secs(5).min(CHECK_DEADLINE)) {
            Ok(stream) => stream,
            Err(error) => return ("FAIL", format!("connect failed: {error}"), None),
        };
    let host_header = if host.contains(':') && !host.starts_with('[') {
        format!("[{host}]")
    } else {
        host.clone()
    };
    let request = format!(
        "GET {path_with_query} HTTP/1.1\r\nHost: {host_header}\r\nConnection: close\r\nAccept: */*\r\n\r\n"
    );
    let write_result = {
        let remaining = deadline.saturating_duration_since(Instant::now());
        if remaining.is_zero() {
            Err(std::io::Error::new(
                std::io::ErrorKind::TimedOut,
                "request deadline exceeded",
            ))
        } else {
            let _ = stream.set_write_timeout(Some(remaining));
            stream.write_all(request.as_bytes())
        }
    };
    if let Err(error) = write_result {
        return ("FAIL", format!("request write failed: {error}"), None);
    }
    let (observed_status, body_result) = read_http_response(&mut stream, deadline);
    let observed = match observed_status {
        Some(code) => code,
        None => {
            let reason = body_result
                .err()
                .unwrap_or_else(|| "malformed HTTP response".to_owned());
            return (
                "FAIL",
                format!("GET {path_only} returned no HTTP status: {reason}"),
                None,
            );
        }
    };
    if i64::from(observed) != spec.expected_status {
        return (
            "FAIL",
            format!(
                "GET {path_only} -> {observed}, expected {}",
                spec.expected_status
            ),
            Some(observed),
        );
    }
    let body = match body_result {
        Ok(body) => body,
        Err(reason) => {
            return (
                "FAIL",
                format!("GET {path_only} response incomplete: {reason}"),
                Some(observed),
            )
        }
    };
    if !spec.pointers.is_empty() {
        let body_text = match std::str::from_utf8(&body) {
            Ok(text) => text,
            Err(_) => {
                return (
                    "FAIL",
                    format!("GET {path_only} body is not UTF-8"),
                    Some(observed),
                )
            }
        };
        let document = match json::parse(body_text) {
            Ok(value) => value,
            Err(error) => {
                return (
                    "FAIL",
                    format!("GET {path_only} body is not JSON: {error}"),
                    Some(observed),
                )
            }
        };
        for (pointer, expected) in &spec.pointers {
            let actual = resolve_pointer(&document, pointer);
            if !actual.is_some_and(|value| json_semantic_eq(value, expected)) {
                return (
                    "FAIL",
                    format!("json pointer {pointer} did not equal the expected value"),
                    Some(observed),
                );
            }
        }
    }
    (
        "PASS",
        format!("GET {path_only} -> {observed}"),
        Some(observed),
    )
}

/// Split an ``http://`` URL into (host, port, path+query, path-only). Returns
/// the UNSUPPORTED detail when the scheme, host or address is out of scope.
fn parse_http_url(url: &str) -> Result<(String, u16, String, String), String> {
    if url
        .get(..8)
        .is_some_and(|prefix| prefix.eq_ignore_ascii_case("https://"))
    {
        return Err("TLS (https) is unsupported by the loopback-only check".to_owned());
    }
    let rest = match url.get(..7) {
        Some(prefix) if prefix.eq_ignore_ascii_case("http://") => &url[7..],
        _ => return Err("url must use http://".to_owned()),
    };
    if url.chars().any(|c| c.is_control() || c == ' ') {
        return Err("url contains control characters or spaces".to_owned());
    }
    let split = rest.find(['/', '?', '#']);
    let (authority, tail) = match split {
        Some(index) => (&rest[..index], &rest[index..]),
        None => (rest, ""),
    };
    if authority.contains('@') {
        return Err("userinfo is not allowed in a check url".to_owned());
    }
    let (host, port) = split_host_port(authority)?;
    if !is_loopback_host(&host) {
        let reason = if host.parse::<std::net::Ipv4Addr>().is_ok() {
            "non-loopback address"
        } else {
            "remote host"
        };
        return Err(reason.to_owned());
    }
    // RFC 3986: the fragment is client-side only and never sent on the wire.
    let tail = match tail.find('#') {
        Some(index) => &tail[..index],
        None => tail,
    };
    let path_with_query = if tail.is_empty() {
        "/".to_owned()
    } else if tail.starts_with('/') {
        tail.to_owned()
    } else {
        format!("/{tail}")
    };
    let path_only = path_with_query.split('?').next().unwrap_or("/");
    let path_only = if path_only.is_empty() {
        "/".to_owned()
    } else {
        path_only.to_owned()
    };
    Ok((host, port, path_with_query, path_only))
}

fn split_host_port(authority: &str) -> Result<(String, u16), String> {
    if let Some(rest) = authority.strip_prefix('[') {
        let end = rest
            .find(']')
            .ok_or_else(|| "malformed IPv6 host".to_owned())?;
        let host = rest[..end].to_owned();
        let after = &rest[end + 1..];
        let port = if let Some(numbers) = after.strip_prefix(':') {
            numbers.parse::<u16>().map_err(|_| "bad port".to_owned())?
        } else if after.is_empty() {
            80
        } else {
            return Err("malformed authority".to_owned());
        };
        return Ok((host, port));
    }
    if let Some(index) = authority.rfind(':') {
        let (host, port_text) = authority.split_at(index);
        let numbers = port_text.strip_prefix(':').unwrap_or("");
        if !numbers.is_empty() && numbers.chars().all(|c| c.is_ascii_digit()) {
            return Ok((
                host.to_owned(),
                numbers.parse::<u16>().map_err(|_| "bad port".to_owned())?,
            ));
        }
    }
    Ok((authority.to_owned(), 80))
}

fn is_loopback_host(host: &str) -> bool {
    if host.eq_ignore_ascii_case("localhost") || host == "::1" {
        return true;
    }
    match host.parse::<std::net::Ipv4Addr>() {
        Ok(address) => address.is_loopback(),
        Err(_) => false,
    }
}

fn resolve_pointer<'a>(document: &'a JsonValue, pointer: &str) -> Option<&'a JsonValue> {
    if pointer.is_empty() {
        return Some(document);
    }
    if !pointer.starts_with('/') {
        return None;
    }
    let mut current = document;
    for token in pointer.split('/').skip(1) {
        let token = decode_pointer_token(token)?;
        current = match current {
            JsonValue::Object(fields) => &fields.iter().rev().find(|(key, _)| key == &token)?.1,
            JsonValue::Array(items) => items.get(parse_array_index(&token)?)?,
            _ => return None,
        };
    }
    Some(current)
}

/// RFC 6901 §4: `~1` → `/`, `~0` → `~`, in one pass; any other `~` escape or a
/// trailing `~` is invalid.
fn decode_pointer_token(token: &str) -> Option<String> {
    if !token.contains('~') {
        return Some(token.to_owned());
    }
    let mut out = String::with_capacity(token.len());
    let mut chars = token.chars();
    while let Some(ch) = chars.next() {
        if ch == '~' {
            match chars.next()? {
                '0' => out.push('~'),
                '1' => out.push('/'),
                _ => return None,
            }
        } else {
            out.push(ch);
        }
    }
    Some(out)
}

/// RFC 6901 §4 array index: `"0"` or a non-zero digit followed by digits.
/// Rejects leading zeros (`01`), signs (`+1`, `-1`) and `-`.
fn parse_array_index(token: &str) -> Option<usize> {
    let bytes = token.as_bytes();
    if bytes.is_empty() || !bytes.iter().all(|b| b.is_ascii_digit()) {
        return None;
    }
    if bytes.len() > 1 && bytes[0] == b'0' {
        return None;
    }
    token.parse::<usize>().ok()
}

fn json_semantic_eq(left: &JsonValue, right: &JsonValue) -> bool {
    match (left, right) {
        (JsonValue::Null, JsonValue::Null) => true,
        (JsonValue::Bool(a), JsonValue::Bool(b)) => a == b,
        (JsonValue::String(a), JsonValue::String(b)) => a == b,
        (JsonValue::Number(a), JsonValue::Number(b)) => match (a, b) {
            (JsonNumber::Int(x), JsonNumber::Int(y)) => x == y,
            (JsonNumber::Float(x), JsonNumber::Float(y)) => x == y,
            (JsonNumber::Int(x), JsonNumber::Float(y))
            | (JsonNumber::Float(y), JsonNumber::Int(x)) => {
                // Keep exact integer precision above 2^53: casting `x` to f64
                // would round it and accept a different integer. Only a
                // finite, integral float inside i64 range whose exact i64 cast
                // equals `x` is equal.
                const MIN_I64_F64: f64 = -9_223_372_036_854_775_808.0;
                const MAX_I64_EXCLUSIVE_F64: f64 = 9_223_372_036_854_775_808.0;
                y.is_finite()
                    && y.fract() == 0.0
                    && *y >= MIN_I64_F64
                    && *y < MAX_I64_EXCLUSIVE_F64
                    && (*y as i64) == *x
            }
        },
        (JsonValue::Array(a), JsonValue::Array(b)) => {
            a.len() == b.len() && a.iter().zip(b.iter()).all(|(x, y)| json_semantic_eq(x, y))
        }
        (JsonValue::Object(a), JsonValue::Object(b)) => {
            a.len() == b.len()
                && a.iter().all(|(key, value)| {
                    b.iter()
                        .rev()
                        .find(|(other, _)| other == key)
                        .is_some_and(|(_, other_value)| json_semantic_eq(value, other_value))
                })
        }
        _ => false,
    }
}

fn collect_evidence(
    req: &McpRequest,
    arguments: &[(String, JsonValue)],
    evidence_root: &Path,
    runs: &[(String, PathBuf)],
) -> McpResponse {
    let id = req.id.clone();
    let run_id = match as_str_field(arguments, "run_id") {
        Some(s) if valid_id_segment(s) => s.to_owned(),
        Some(_) => {
            return rpc_error(
                id,
                ERROR_INVALID_PARAMS,
                "run_id must match [A-Za-z0-9._-]{1,64} and not be . or ..",
            )
        }
        None => return rpc_error(id, ERROR_INVALID_PARAMS, "run_id must be a string"),
    };
    let evidence_dir = match runs.iter().rev().find(|(r, _)| r == &run_id) {
        Some((_, d)) => d.clone(),
        None => return tool_error(req, &format!("unknown run_id: {run_id}")),
    };
    // TM-7: confine every returned path to the canonical evidence root.
    let canonical_root = match fs::canonicalize(evidence_root) {
        Ok(p) => p,
        Err(_) => return tool_error(req, "evidence root is not accessible"),
    };
    let canonical_dir = match fs::canonicalize(&evidence_dir) {
        Ok(p) => p,
        Err(_) => return tool_error(req, "evidence dir is not accessible"),
    };
    if !path_is_within(&canonical_dir, &canonical_root) {
        return tool_error(req, "evidence dir is outside the evidence root");
    }
    let mut paths = Vec::new();
    if let Err(e) = collect_files_rec(&canonical_dir, &canonical_root, &mut paths) {
        return tool_error(req, &format!("listing evidence failed: {e}"));
    }
    paths.sort();
    if paths.is_empty() {
        return tool_error(req, &format!("no artifacts for run_id: {run_id}"));
    }
    let artifacts = paths
        .into_iter()
        .map(|p| JsonValue::String(p.display().to_string()))
        .collect();
    log_event("collect_evidence", &run_id, "ok");
    tool_ok(
        req,
        JsonValue::Object(vec![
            ("run_id".to_owned(), JsonValue::String(run_id)),
            ("artifact_paths".to_owned(), JsonValue::Array(artifacts)),
        ]),
    )
}

/// Kill the whole process tree on Windows via the full-path taskkill
/// (TM-4: %SystemRoot%\System32\taskkill.exe, never a bare PATH-resolved
/// name). Non-Windows is a no-op here — the monitor's child.kill() is the
/// only kill (see the SIMPLIFICATION note at the crate top).
fn kill_tree(pid: u32) {
    #[cfg(windows)]
    {
        let system_root = std::env::var("SystemRoot").unwrap_or_else(|_| "C:\\Windows".to_owned());
        let taskkill = Path::new(&system_root)
            .join("System32")
            .join("taskkill.exe");
        let pid_arg = pid.to_string();
        let killed = Command::new(taskkill)
            .args(["/PID", pid_arg.as_str(), "/T", "/F"])
            .stdin(Stdio::null())
            .stdout(Stdio::null())
            .stderr(Stdio::null())
            .status();
        // Tree-verification signal: taskkill's exit status is the only
        // std-only probe available (TM-4: report residuals).
        match killed {
            Ok(status) if status.success() => log_event("kill_tree", &pid.to_string(), "ok"),
            Ok(status) => log_event(
                "kill_tree",
                &pid.to_string(),
                &format!("taskkill_exit_{status}"),
            ),
            Err(e) => log_event(
                "kill_tree",
                &pid.to_string(),
                &format!("taskkill_error_{e}"),
            ),
        }
    }
    #[cfg(not(windows))]
    {
        let _ = pid;
    }
}

/// Load the 6-tool schema (F-016-BR-1 single source) from the
/// CARGO_MANIFEST_DIR-relative path.
fn load_schema() -> Result<Vec<SchemaEntry>, String> {
    let text = fs::read_to_string(SCHEMA_PATH).map_err(|e| format!("read {SCHEMA_PATH}: {e}"))?;
    let root = json::parse(&text).map_err(|e| format!("parse schema: {e}"))?;
    let tools = root
        .get("tools")
        .and_then(JsonValue::as_array)
        .ok_or("schema.tools is not an array")?;
    let mut entries = Vec::with_capacity(tools.len());
    for tool in tools {
        let name = tool
            .get("name")
            .and_then(JsonValue::as_str)
            .ok_or("tool missing string name")?
            .to_owned();
        let description = tool
            .get("description")
            .and_then(JsonValue::as_str)
            .ok_or("tool missing string description")?
            .to_owned();
        let input_schema = tool
            .get("input_schema")
            .cloned()
            .ok_or("tool missing input_schema")?;
        let required = match input_schema.get("required") {
            None => Vec::new(),
            Some(JsonValue::Array(arr)) => {
                let mut reqs = Vec::with_capacity(arr.len());
                for item in arr {
                    match item.as_str() {
                        Some(s) => reqs.push(s.to_owned()),
                        None => {
                            return Err(format!(
                                "schema.required of tool {name} contains a non-string"
                            ))
                        }
                    }
                }
                reqs
            }
            Some(_) => return Err(format!("schema.required of tool {name} is not an array")),
        };
        entries.push(SchemaEntry {
            name,
            description,
            input_schema,
            required,
        });
    }
    Ok(entries)
}

fn entry_to_json(entry: &SchemaEntry) -> JsonValue {
    // H-01: `ipc.schema.json` keeps the internal `input_schema` key, but the
    // MCP wire contract (and Python tool_calling) requires `inputSchema`.
    JsonValue::Object(vec![
        ("name".to_owned(), JsonValue::String(entry.name.clone())),
        (
            "description".to_owned(),
            JsonValue::String(entry.description.clone()),
        ),
        ("inputSchema".to_owned(), entry.input_schema.clone()),
    ])
}

/// Canonicalize cwd and confine it (TM-3): must exist, be a directory, and
/// stay inside QA_WORKSPACE_ROOT when the spawner configured one (DR-4).
fn confine_cwd(cwd: &Path, workspace_root: &Option<PathBuf>) -> Result<PathBuf, String> {
    let resolved = if cwd.is_relative() {
        match workspace_root {
            Some(root) => root.join(cwd),
            None => cwd.to_path_buf(),
        }
    } else {
        cwd.to_path_buf()
    };
    let canonical = fs::canonicalize(&resolved).map_err(|e| format!("cwd does not exist: {e}"))?;
    if !canonical.is_dir() {
        return Err("cwd is not a directory".to_owned());
    }
    if let Some(root) = workspace_root {
        let canonical_root =
            fs::canonicalize(root).map_err(|e| format!("QA_WORKSPACE_ROOT does not exist: {e}"))?;
        if !path_is_within(&canonical, &canonical_root) {
            return Err("cwd is outside QA_WORKSPACE_ROOT".to_owned());
        }
    }
    Ok(canonical)
}

/// `FILE_FLAG_OPEN_REPARSE_POINT`: open a reparse point itself, never its target.
#[cfg(windows)]
const FILE_FLAG_OPEN_REPARSE_POINT: u32 = 0x0020_0000;
/// `O_NOFOLLOW` (Linux/Android generic ABI): refuse to follow a symlink.
#[cfg(all(unix, any(target_os = "linux", target_os = "android")))]
const O_NOFOLLOW: i32 = 0o400000;
/// `O_NOFOLLOW` on the BSD family (macOS, iOS, FreeBSD, NetBSD, OpenBSD, DragonFly).
#[cfg(all(
    unix,
    any(
        target_os = "macos",
        target_os = "ios",
        target_os = "freebsd",
        target_os = "netbsd",
        target_os = "openbsd",
        target_os = "dragonfly"
    )
))]
const O_NOFOLLOW: i32 = 0x0100;

/// Create a brand-new capture log without following a symlink/reparse point
/// and without a stat-then-create race (M-32).
///
/// `create_new(true)` maps to `O_CREAT|O_EXCL` / `CREATE_NEW`, so the
/// existence check is atomic with creation: a planted symlink, reparse point,
/// directory, or earlier evidence file at `path` fails the open instead of
/// being followed or truncated. `FILE_FLAG_OPEN_REPARSE_POINT` (Windows) and
/// `O_NOFOLLOW` (Unix) are set in the same open; the handle's own metadata is
/// then checked so a non-regular or reparse handle is rejected.
fn create_capture_file(path: &Path) -> Result<fs::File, String> {
    // R-2: the parent was canonicalised by build_evidence_dir; re-canonicalise it
    // immediately before the open so a component swapped for a link/junction in
    // the gap is refused instead of followed.
    if let Some(parent) = path.parent() {
        let canonical_parent = fs::canonicalize(parent)
            .map_err(|e| format!("canonicalize capture dir {}: {e}", parent.display()))?;
        if !path_is_within(&canonical_parent, parent) || !path_is_within(parent, &canonical_parent)
        {
            return Err(format!(
                "capture directory resolves elsewhere: {}",
                parent.display()
            ));
        }
    }
    let mut options = fs::OpenOptions::new();
    options.write(true).create_new(true);
    #[cfg(windows)]
    {
        use std::os::windows::fs::OpenOptionsExt;
        options.custom_flags(FILE_FLAG_OPEN_REPARSE_POINT);
    }
    #[cfg(all(
        unix,
        any(
            target_os = "linux",
            target_os = "android",
            target_os = "macos",
            target_os = "ios",
            target_os = "freebsd",
            target_os = "netbsd",
            target_os = "openbsd",
            target_os = "dragonfly"
        )
    ))]
    {
        use std::os::unix::fs::OpenOptionsExt;
        options.custom_flags(O_NOFOLLOW);
    }
    let file = options.open(path).map_err(|e| {
        if e.kind() == std::io::ErrorKind::AlreadyExists {
            format!(
                "{} already exists; evidence for this run already exists (use a fresh run_id): {e}",
                path.display()
            )
        } else {
            format!("open {}: {e}", path.display())
        }
    })?;
    let md = file
        .metadata()
        .map_err(|e| format!("inspect {}: {e}", path.display()))?;
    if md.file_type().is_symlink() || metadata_is_reparse_point(&md) {
        return Err(format!(
            "symlink or reparse target refused: {}",
            path.display()
        ));
    }
    if !md.is_file() {
        return Err(format!(
            "capture target is not a regular file: {}",
            path.display()
        ));
    }
    Ok(file)
}

#[cfg(windows)]
fn metadata_is_reparse_point(md: &fs::Metadata) -> bool {
    use std::os::windows::fs::MetadataExt;
    const FILE_ATTRIBUTE_REPARSE_POINT: u32 = 0x400;
    md.file_attributes() & FILE_ATTRIBUTE_REPARSE_POINT != 0
}

#[cfg(not(windows))]
fn metadata_is_reparse_point(_md: &fs::Metadata) -> bool {
    false
}

/// Build `<root>/<segments...>/` with TM-7 containment: canonicalize the
/// root, walk every segment refusing symlink/non-directory components BEFORE
/// creating anything, then canonicalize the result and prefix-check it.
fn build_evidence_dir(root: &Path, segments: &[&str]) -> Result<PathBuf, String> {
    fs::create_dir_all(root).map_err(|e| format!("create evidence root: {e}"))?;
    let canonical_root =
        fs::canonicalize(root).map_err(|e| format!("canonicalize evidence root: {e}"))?;
    let mut cur = canonical_root.clone();
    for seg in segments {
        cur.push(seg);
        match fs::symlink_metadata(&cur) {
            Ok(md) if md.file_type().is_symlink() => {
                return Err(format!("symlink component refused: {seg}"))
            }
            Ok(md) if !md.is_dir() => return Err(format!("non-directory component: {seg}")),
            Ok(_) => {}
            Err(e) if e.kind() == std::io::ErrorKind::NotFound => {}
            Err(e) => return Err(format!("inspect segment {seg}: {e}")),
        }
    }
    fs::create_dir_all(&cur).map_err(|e| format!("create evidence dir: {e}"))?;
    let canonical =
        fs::canonicalize(&cur).map_err(|e| format!("canonicalize evidence dir: {e}"))?;
    if !path_is_within(&canonical, &canonical_root) {
        return Err("evidence dir resolves outside the evidence root".to_owned());
    }
    Ok(canonical)
}

/// Recursively collect regular files under `dir`, confined to `root`.
/// Symlinked entries are skipped (TM-7); every returned path is canonicalized
/// and prefix-checked.
fn collect_files_rec(dir: &Path, root: &Path, out: &mut Vec<PathBuf>) -> std::io::Result<()> {
    for entry in fs::read_dir(dir)? {
        let entry = entry?;
        let file_type = entry.file_type()?;
        if file_type.is_symlink() {
            continue;
        }
        let path = entry.path();
        if file_type.is_dir() {
            collect_files_rec(&path, root, out)?;
        } else if file_type.is_file() {
            let canonical = fs::canonicalize(&path)?;
            if path_is_within(&canonical, root) {
                out.push(canonical);
            }
        }
    }
    Ok(())
}

/// Component-wise prefix check; case-insensitive on Windows (TM-1/TM-7).
fn path_is_within(child: &Path, root: &Path) -> bool {
    let mut child_components = child.components();
    for root_component in root.components() {
        match child_components.next() {
            Some(c) => {
                if cfg!(windows) {
                    if !c
                        .as_os_str()
                        .to_string_lossy()
                        .eq_ignore_ascii_case(&root_component.as_os_str().to_string_lossy())
                    {
                        return false;
                    }
                } else if c.as_os_str() != root_component.as_os_str() {
                    return false;
                }
            }
            None => return false,
        }
    }
    true
}

/// Id-segment charset [A-Za-z0-9._-]{1,64}; `.` and `..` refused explicitly
/// (TM-7). Slashes, backslashes and drive forms fall outside the charset.
fn valid_id_segment(s: &str) -> bool {
    if s.is_empty() || s.len() > MAX_ID_SEGMENT_LEN {
        return false;
    }
    if s == "." || s == ".." {
        return false;
    }
    s.bytes()
        .all(|b| b.is_ascii_alphanumeric() || b == b'.' || b == b'_' || b == b'-')
}

fn opt_id_segment(arguments: &[(String, JsonValue)], key: &str) -> Result<Option<String>, String> {
    match get_field(arguments, key) {
        None => Ok(None),
        Some(JsonValue::String(s)) => {
            if valid_id_segment(s) {
                Ok(Some(s.clone()))
            } else {
                Err(format!(
                    "{key} must match [A-Za-z0-9._-]{{1,64}} and not be . or .."
                ))
            }
        }
        Some(_) => Err(format!("{key} must be a string")),
    }
}

/// Generated run_id (DR-3): timestamp-based, charset-safe, unique per call.
fn generate_run_id() -> String {
    let now = SystemTime::now()
        .duration_since(UNIX_EPOCH)
        .unwrap_or_default();
    format!("run_{}_{}", now.as_secs(), now.subsec_nanos())
}

/// Open a regular file for reading without following a symlink/reparse point
/// (R-3: a capture file swapped for a link after the child exits must not leak
/// another file's bytes into the evidence tail).
fn open_regular_no_follow(path: &Path) -> Option<fs::File> {
    let mut options = fs::OpenOptions::new();
    options.read(true);
    #[cfg(windows)]
    {
        use std::os::windows::fs::OpenOptionsExt;
        options.custom_flags(FILE_FLAG_OPEN_REPARSE_POINT);
    }
    #[cfg(all(
        unix,
        any(
            target_os = "linux",
            target_os = "android",
            target_os = "macos",
            target_os = "ios",
            target_os = "freebsd",
            target_os = "netbsd",
            target_os = "openbsd",
            target_os = "dragonfly"
        )
    ))]
    {
        use std::os::unix::fs::OpenOptionsExt;
        options.custom_flags(O_NOFOLLOW);
    }
    let file = options.open(path).ok()?;
    let md = file.metadata().ok()?;
    if md.file_type().is_symlink() || metadata_is_reparse_point(&md) || !md.is_file() {
        return None;
    }
    Some(file)
}

/// Read the LAST 64 KiB of a capture file (TM-3 bounded tails). Lossy
/// conversion keeps a mid-codepoint cut diagnosable without ever panicking.
fn read_tail(path: &Path) -> String {
    let mut file = match open_regular_no_follow(path) {
        Some(f) => f,
        None => return String::new(),
    };
    let len = file.metadata().map(|m| m.len()).unwrap_or(0);
    if len > MAX_TAIL_BYTES {
        let _ = file.seek(SeekFrom::Start(len - MAX_TAIL_BYTES));
    }
    let mut buf = Vec::new();
    let _ = file.read_to_end(&mut buf);
    String::from_utf8_lossy(&buf).into_owned()
}

/// Parse the LAST "N passed, M failed" occurrence in `text`. Absent pattern →
/// None, so counts are never fabricated (AC-15).
fn parse_counts(text: &str) -> Option<(u64, u64)> {
    const MARKER: &[u8] = b" passed, ";
    const FAILED: &[u8] = b" failed";
    let bytes = text.as_bytes();
    let mut best: Option<(u64, u64)> = None;
    let mut i = 0usize;
    while i + MARKER.len() <= bytes.len() {
        if &bytes[i..i + MARKER.len()] == MARKER {
            let mut start = i;
            while start > 0 && bytes[start - 1].is_ascii_digit() {
                start -= 1;
            }
            if start == i {
                i += MARKER.len();
                continue;
            }
            let passed = match text[start..i].parse::<u64>() {
                Ok(p) => p,
                Err(_) => {
                    i += MARKER.len();
                    continue;
                }
            };
            let mut j = i + MARKER.len();
            while j < bytes.len() && bytes[j].is_ascii_digit() {
                j += 1;
            }
            if j == i + MARKER.len()
                || j + FAILED.len() > bytes.len()
                || &bytes[j..j + FAILED.len()] != FAILED
            {
                i += MARKER.len();
                continue;
            }
            let failed = match text[i + MARKER.len()..j].parse::<u64>() {
                Ok(f) => f,
                Err(_) => {
                    i += MARKER.len();
                    continue;
                }
            };
            best = Some((passed, failed));
            i = j + FAILED.len();
        } else {
            i += 1;
        }
    }
    best
}

/// Q-07 evidence root (DR-1): env override AI_QA_EVIDENCE_ROOT (the seam for
/// `projects.evidence_root_dir`), else the platform app-data dir + /evidence.
fn evidence_root_path() -> PathBuf {
    if let Some(root) = std::env::var_os("AI_QA_EVIDENCE_ROOT") {
        if !root.is_empty() {
            return PathBuf::from(root);
        }
    }
    app_data_dir().join("evidence")
}

fn app_data_dir() -> PathBuf {
    #[cfg(windows)]
    {
        if let Ok(appdata) = std::env::var("APPDATA") {
            return PathBuf::from(appdata).join("ai-qa-test-studio");
        }
    }
    #[cfg(target_os = "macos")]
    {
        if let Ok(home) = std::env::var("HOME") {
            return PathBuf::from(home)
                .join("Library")
                .join("Application Support")
                .join("ai-qa-test-studio");
        }
    }
    #[cfg(not(any(windows, target_os = "macos")))]
    {
        if let Ok(xdg) = std::env::var("XDG_DATA_HOME") {
            if !xdg.is_empty() {
                return PathBuf::from(xdg).join("ai-qa-test-studio");
            }
        }
        if let Ok(home) = std::env::var("HOME") {
            return PathBuf::from(home)
                .join(".local")
                .join("share")
                .join("ai-qa-test-studio");
        }
    }
    // Last resort: a local dir; AI_QA_EVIDENCE_ROOT is the supported seam.
    PathBuf::from(".ai-qa-test-studio")
}

fn as_str_field<'a>(obj: &'a [(String, JsonValue)], key: &str) -> Option<&'a str> {
    get_field(obj, key).and_then(JsonValue::as_str)
}

fn get_field<'a>(obj: &'a [(String, JsonValue)], key: &str) -> Option<&'a JsonValue> {
    obj.iter().rev().find(|(k, _)| k == key).map(|(_, v)| v)
}

fn as_i64(v: &JsonValue) -> Option<i64> {
    match v {
        JsonValue::Number(JsonNumber::Int(i)) => Some(*i),
        _ => None,
    }
}

fn id_label(id: &RequestId) -> String {
    match id {
        RequestId::Null => "null".to_owned(),
        RequestId::Number(n) => n.to_string(),
        RequestId::String(s) => s.clone(),
    }
}

/// JSON-RPC 2.0 error response (result xor error — guaranteed by the lib).
fn rpc_error(id: RequestId, code: i64, message: &str) -> McpResponse {
    McpResponse::error(
        id,
        RpcError {
            code,
            message: message.to_owned(),
            data: None,
        },
    )
}

/// Successful tool execution: F-016 ToolResult shape {content, is_error:false}.
fn tool_ok(req: &McpRequest, content: JsonValue) -> McpResponse {
    McpResponse::ok(
        req.id.clone(),
        JsonValue::Object(vec![
            ("content".to_owned(), content),
            ("is_error".to_owned(), JsonValue::Bool(false)),
        ]),
    )
}

/// Tool-level failure: a successful JSON-RPC response whose content is an
/// error object {content:{error:..}, is_error:true}; the server stays alive.
fn tool_error(req: &McpRequest, message: &str) -> McpResponse {
    McpResponse::ok(
        req.id.clone(),
        JsonValue::Object(vec![
            (
                "content".to_owned(),
                JsonValue::Object(vec![(
                    "error".to_owned(),
                    JsonValue::String(message.to_owned()),
                )]),
            ),
            ("is_error".to_owned(), JsonValue::Bool(true)),
        ]),
    )
}

/// One response per state change, single-line on stderr=logs (design:23);
/// carries the correlation id and never secrets, tails or personal fields.
fn log_event(event: &str, detail: &str, outcome: &str) {
    let value = JsonValue::Object(vec![
        ("event".to_owned(), JsonValue::String(event.to_owned())),
        ("detail".to_owned(), JsonValue::String(detail.to_owned())),
        ("outcome".to_owned(), JsonValue::String(outcome.to_owned())),
    ]);
    if let Ok(text) = json::to_string(&value) {
        eprintln!("{text}");
    }
}

/// Write one response as a single escaped line + flush (design:23 framing —
/// json::to_string escapes every raw \n inside strings).
fn emit(out: &mut impl Write, resp: &McpResponse) {
    let text = match json::to_string(&resp.to_value()) {
        Ok(text) => text,
        Err(error) => {
            log_event("emit", "response", &format!("serialize_failed_{error}"));
            let fallback = rpc_error(
                resp.id.clone(),
                ERROR_INTERNAL,
                "response serialization failed",
            );
            json::to_string(&fallback.to_value()).unwrap_or_else(|_| {
                "{\"jsonrpc\":\"2.0\",\"id\":null,\"error\":{\"code\":-32603,\"message\":\"response serialization failed\"}}".to_owned()
            })
        }
    };
    if let Err(error) = out
        .write_all(text.as_bytes())
        .and_then(|_| out.write_all(b"\n"))
        .and_then(|_| out.flush())
    {
        log_event("emit", "stdout", &format!("write_failed_{error}"));
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn read_tail_reads_a_regular_file_and_refuses_a_directory() {
        let dir = std::env::temp_dir().join(format!(
            "qa_runner_read_tail_{}_{}",
            std::process::id(),
            generate_run_id()
        ));
        fs::create_dir_all(&dir).expect("temp dir");
        let file = dir.join("stdout.log");
        fs::write(&file, "hello tail").expect("write capture");
        assert_eq!(read_tail(&file), "hello tail");
        // A directory (or any non-regular target) yields an empty tail, never a read error panic.
        assert_eq!(read_tail(&dir), "");
        let _ = fs::remove_dir_all(&dir);
    }

    #[cfg(unix)]
    #[test]
    fn read_tail_refuses_a_symlink_target() {
        let dir = std::env::temp_dir().join(format!(
            "qa_runner_read_tail_link_{}_{}",
            std::process::id(),
            generate_run_id()
        ));
        fs::create_dir_all(&dir).expect("temp dir");
        let secret = dir.join("secret.txt");
        fs::write(&secret, "TOP SECRET").expect("write secret");
        let link = dir.join("stdout.log");
        std::os::unix::fs::symlink(&secret, &link).expect("symlink");
        assert_eq!(
            read_tail(&link),
            "",
            "a symlinked capture must not be followed"
        );
        let _ = fs::remove_dir_all(&dir);
    }
}
