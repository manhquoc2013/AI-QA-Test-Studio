//! qa-workspace-mcp — safe workspace filesystem & diff MCP server (F-018, M-005).
//!
//! JSON-RPC 2.0 over stdio: newline-delimited request frames in, exactly one
//! single-line response out per request; stderr carries log lines only; the
//! process exits on stdin EOF and stays alive after every error. Four tools,
//! all confined to the workspace root:
//!
//! - `list_files`  `{path?}`                  → `{path, entries:[{name,is_dir}]}`
//! - `read_file`   `{path}`                   → `{path, content}`
//! - `preview_diff` `{path,new_content}`      → `{path, diff}` (never mutates)
//! - `apply_patch` `{path,patch,expected_sha256}` → `{path, applied:true}`
//!
//! Seams (design plan §Seams and contracts, WO-F018):
//! - workspace root = `QA_WORKSPACE_ROOT`, else the process cwd; canonicalized
//!   once at startup (DR-4), never re-targetable per call.
//! - confinement: reject `..` / absolute / prefix components, canonicalize the
//!   joined path, component-wise prefix-check it against the canonical root
//!   (case-insensitive on Windows), then act only on the canonical path and
//!   open it with FILE_FLAG_OPEN_REPARSE_POINT so a link swapped in between the
//!   check and the open is refused rather than followed (TM-1, BR-3).
//! - `apply_patch` opens the target ONCE (no-follow) to hash the bytes it
//!   reads, applies the patch in memory, then writes the result to a fresh
//!   temp file in the same directory, fsyncs it and renames it over the
//!   target so a reader never observes a half-written file (TM-2, DR-5, BR-2).
//! - tool names come from `qa_core_py` constants, descriptions and input
//!   schemas from `contracts/ipc.schema.json` embedded at build time, so a
//!   schema/tool drift is a build-time or test-time failure, never a silent one
//!   (F-016-BR-1/3, AC-22, TM-6).
//! - zero external dependencies (BR-2): only `qa-core-py` (workspace-local).
//!
//! Error model: protocol faults are JSON-RPC errors (-32700 parse, -32600
//! invalid request, -32601 unknown method/tool, -32602 bad params); tool faults
//! (traversal, missing path, checksum mismatch, malformed patch) are a normal
//! JSON-RPC `result` carrying `{"content":{"code","message"},"is_error":true}`.

#![forbid(unsafe_code)]

use std::fs::{File, OpenOptions};
use std::io::{self, BufRead, BufReader, Read, Write};
use std::path::{Component, Path, PathBuf};
use std::sync::atomic::{AtomicU64, Ordering};

use qa_core_py::json::{self, JsonValue};
use qa_core_py::sha256::sha256_hex;
use qa_core_py::{
    McpError, McpRequest, McpResponse, RequestId, RpcError, ToolDescriptor, ToolResult,
    ERROR_INVALID_PARAMS, ERROR_INVALID_REQUEST, ERROR_METHOD_NOT_FOUND, ERROR_PARSE,
    TOOL_APPLY_PATCH, TOOL_LIST_FILES, TOOL_PREVIEW_DIFF, TOOL_READ_FILE,
};

/// Frame cap applied BEFORE parsing (TM-5): a longer line is refused, not parsed.
const MAX_FRAME_BYTES: usize = 1024 * 1024;

/// File cap for read_file/preview_diff/apply_patch: a larger file is refused
/// with an explicit `FILE_TOO_LARGE` error instead of being read unbounded.
const MAX_FILE_BYTES: usize = 1024 * 1024;

/// Serialized response cap: a tool result larger than this is replaced by an
/// explicit `RESPONSE_TOO_LARGE` error instead of flooding the stdio frame.
const MAX_RESPONSE_BYTES: usize = 2 * 1024 * 1024;

/// `FILE_FLAG_OPEN_REPARSE_POINT`: open a reparse point itself, never its target.
#[cfg(windows)]
const FILE_FLAG_OPEN_REPARSE_POINT: u32 = 0x0020_0000;

/// `O_NOFOLLOW` (Linux/Android generic ABI): refuse to follow a symlink at the
/// final path component.
#[cfg(all(unix, any(target_os = "linux", target_os = "android")))]
const O_NOFOLLOW: i32 = 0o400000;

/// `O_NOFOLLOW` on the BSD family (macOS, iOS, FreeBSD, NetBSD, OpenBSD,
/// DragonFly).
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

static TEMP_COUNTER: AtomicU64 = AtomicU64::new(0);

/// The 4 tools this server exposes — a strict subset of the 6 shared tools.
const WORKSPACE_TOOL_NAMES: [&str; 4] = [
    TOOL_LIST_FILES,
    TOOL_READ_FILE,
    TOOL_PREVIEW_DIFF,
    TOOL_APPLY_PATCH,
];

const SERVER_NAME: &str = env!("CARGO_PKG_NAME");
const SERVER_VERSION: &str = env!("CARGO_PKG_VERSION");

/// The single source of truth for tool descriptions and input schemas, embedded
/// at build time (BR-1): editing the schema forces a rebuild, so the served
/// descriptors can never drift from it.
const IPC_SCHEMA: &str = include_str!("../../qa-core-py/contracts/ipc.schema.json");

fn main() {
    let descriptors = match load_tool_descriptors() {
        Ok(descriptors) => descriptors,
        Err(message) => {
            eprintln!("{SERVER_NAME}: contract unusable: {message}");
            std::process::exit(1);
        }
    };
    let workspace = match Workspace::from_env() {
        Ok(workspace) => workspace,
        Err(message) => {
            eprintln!("{SERVER_NAME}: workspace root unavailable: {message}");
            std::process::exit(1);
        }
    };
    eprintln!(
        "{SERVER_NAME} event=started version={SERVER_VERSION} root={:?}",
        workspace.root
    );
    serve(&workspace, &descriptors);
}

// ---------------------------------------------------------------- descriptors

/// Build the 4 tool descriptors from the embedded schema; a missing or
/// unparsable contract is a startup failure, never a silently empty list.
fn load_tool_descriptors() -> Result<Vec<ToolDescriptor>, String> {
    let schema = json::parse(IPC_SCHEMA).map_err(|error| format!("ipc.schema.json: {error}"))?;
    let tools = schema
        .get("tools")
        .and_then(JsonValue::as_array)
        .ok_or_else(|| "ipc.schema.json: missing `tools` array".to_owned())?;
    let mut descriptors = Vec::with_capacity(WORKSPACE_TOOL_NAMES.len());
    for name in WORKSPACE_TOOL_NAMES {
        let entry = tools
            .iter()
            .find(|tool| tool.get("name").and_then(JsonValue::as_str) == Some(name))
            .ok_or_else(|| format!("ipc.schema.json: tool `{name}` is not declared"))?;
        let description = entry
            .get("description")
            .and_then(JsonValue::as_str)
            .ok_or_else(|| format!("ipc.schema.json: tool `{name}` has no description"))?
            .to_owned();
        let input_schema = entry
            .get("input_schema")
            .cloned()
            .ok_or_else(|| format!("ipc.schema.json: tool `{name}` has no input_schema"))?;
        descriptors.push(ToolDescriptor {
            name,
            description,
            input_schema,
        });
    }
    Ok(descriptors)
}

// ---------------------------------------------------------------------- stdio

enum FrameRead {
    Line,
    Oversize,
    Eof,
}

/// Read one newline-delimited frame into `out`, bounded by [`MAX_FRAME_BYTES`]
/// (an over-long line is discarded without being buffered, TM-5).
fn read_frame(reader: &mut impl BufRead, out: &mut Vec<u8>) -> io::Result<FrameRead> {
    out.clear();
    let limit = (MAX_FRAME_BYTES + 1) as u64;
    let read = reader.by_ref().take(limit).read_until(b'\n', out)?;
    if read == 0 {
        return Ok(FrameRead::Eof);
    }
    if out.last() == Some(&b'\n') {
        out.pop();
        return Ok(FrameRead::Line);
    }
    if read <= MAX_FRAME_BYTES {
        // EOF reached mid-line without a trailing newline, under the cap:
        // the final frame is still a complete line.
        return Ok(FrameRead::Line);
    }
    discard_line(reader)?;
    Ok(FrameRead::Oversize)
}

fn discard_line(reader: &mut impl BufRead) -> io::Result<()> {
    loop {
        let available = reader.fill_buf()?;
        if available.is_empty() {
            return Ok(());
        }
        match available.iter().position(|byte| *byte == b'\n') {
            Some(index) => {
                reader.consume(index + 1);
                return Ok(());
            }
            None => {
                let len = available.len();
                reader.consume(len);
            }
        }
    }
}

fn serve(workspace: &Workspace, descriptors: &[ToolDescriptor]) {
    let stdin = io::stdin();
    let mut reader = BufReader::new(stdin.lock());
    let stdout = io::stdout();
    let mut out = stdout.lock();
    let mut frame: Vec<u8> = Vec::new();
    loop {
        match read_frame(&mut reader, &mut frame) {
            Ok(FrameRead::Eof) => break,
            Ok(FrameRead::Oversize) => {
                log_event(
                    "request",
                    &[("method", "-"), ("outcome", "frame_too_large")],
                );
                let response = McpResponse::error(
                    RequestId::Null,
                    rpc_error(
                        ERROR_PARSE,
                        format!("request frame exceeds {MAX_FRAME_BYTES} bytes"),
                    ),
                );
                if write_response(&mut out, &response).is_err() {
                    break;
                }
            }
            Ok(FrameRead::Line) => {
                if frame.iter().all(u8::is_ascii_whitespace) {
                    continue;
                }
                let response = match std::str::from_utf8(&frame) {
                    Ok(text) => handle_text(workspace, descriptors, text),
                    Err(_) => Some(McpResponse::error(
                        RequestId::Null,
                        rpc_error(ERROR_PARSE, "request frame is not valid UTF-8".to_owned()),
                    )),
                };
                if let Some(response) = response {
                    if write_response(&mut out, &response).is_err() {
                        break;
                    }
                }
            }
            Err(error) => {
                eprintln!("{SERVER_NAME} event=stdin_error message={error}");
                break;
            }
        }
    }
}

fn write_response(out: &mut impl Write, response: &McpResponse) -> io::Result<()> {
    let text = json::to_string(&response.to_value())
        .map_err(|error| io::Error::new(io::ErrorKind::InvalidData, error.to_string()))?;
    // json::to_string escapes every control character, so the encoded response
    // can never contain a raw newline: one frame per response by construction.
    out.write_all(text.as_bytes())?;
    out.write_all(b"\n")?;
    out.flush()
}

fn log_event(event: &str, fields: &[(&str, &str)]) {
    let mut line = String::from(SERVER_NAME);
    line.push_str(" event=");
    line.push_str(event);
    for (key, value) in fields {
        line.push(' ');
        line.push_str(key);
        line.push('=');
        line.push_str(&sanitize(value));
    }
    eprintln!("{line}");
}

fn sanitize(value: &str) -> String {
    value
        .chars()
        .take(64)
        .map(|ch| {
            if ch.is_control() || ch == ' ' {
                '_'
            } else {
                ch
            }
        })
        .collect()
}

// ------------------------------------------------------------------- dispatch

fn handle_text(
    workspace: &Workspace,
    descriptors: &[ToolDescriptor],
    text: &str,
) -> Option<McpResponse> {
    let value = match json::parse(text) {
        Ok(v) => v,
        Err(_) => {
            log_event(
                "request",
                &[
                    ("method", "-"),
                    ("outcome", "rejected"),
                    ("code", &ERROR_PARSE.to_string()),
                ],
            );
            return Some(McpResponse::error(
                RequestId::Null,
                rpc_error(ERROR_PARSE, "invalid JSON".to_owned()),
            ));
        }
    };
    let request = match McpRequest::parse(&value) {
        Ok(request) => request,
        Err(McpError::BadId) => match qa_core_py::parse_notification(&value) {
            Ok(Some(notification)) => {
                log_event(
                    "notification",
                    &[("method", &notification.method), ("outcome", "received")],
                );
                // JSON-RPC 2.0 §4.1: handle the notification, emit NO response.
                let _ = dispatch(workspace, descriptors, notification);
                return None;
            }
            Ok(None) => {
                log_event(
                    "request",
                    &[
                        ("method", "-"),
                        ("outcome", "rejected"),
                        ("code", &ERROR_INVALID_REQUEST.to_string()),
                    ],
                );
                return Some(McpResponse::error(
                    RequestId::Null,
                    rpc_error(ERROR_INVALID_REQUEST, "Invalid Request".to_owned()),
                ));
            }
            Err(_) => {
                log_event(
                    "notification",
                    &[("method", "-"), ("outcome", "invalid_notification")],
                );
                return None;
            }
        },
        Err(error) => {
            let code = match error {
                McpError::Json(_) => ERROR_PARSE,
                _ => ERROR_INVALID_REQUEST,
            };
            log_event(
                "request",
                &[
                    ("method", "-"),
                    ("outcome", "rejected"),
                    ("code", &code.to_string()),
                ],
            );
            return Some(McpResponse::error(
                RequestId::Null,
                rpc_error(code, error.to_string()),
            ));
        }
    };
    let method = request.method.clone();
    let response = dispatch(workspace, descriptors, request);
    let outcome = if response.error.is_some() {
        "error"
    } else {
        "ok"
    };
    log_event("request", &[("method", &method), ("outcome", outcome)]);
    Some(response)
}

fn dispatch(
    workspace: &Workspace,
    descriptors: &[ToolDescriptor],
    request: McpRequest,
) -> McpResponse {
    match request.method.as_str() {
        "initialize" => McpResponse::ok(request.id, initialize_result()),
        "tools/list" => McpResponse::ok(request.id, obj(vec![("tools", tools_array(descriptors))])),
        "tools/call" => call_tool(workspace, request),
        other => McpResponse::error(
            request.id,
            rpc_error(ERROR_METHOD_NOT_FOUND, format!("unknown method: {other}")),
        ),
    }
}

fn initialize_result() -> JsonValue {
    obj(vec![(
        "serverInfo",
        obj(vec![
            ("name", JsonValue::from(SERVER_NAME)),
            ("version", JsonValue::from(SERVER_VERSION)),
        ]),
    )])
}

fn tools_array(descriptors: &[ToolDescriptor]) -> JsonValue {
    JsonValue::Array(
        descriptors
            .iter()
            .map(|descriptor| {
                obj(vec![
                    ("name", JsonValue::from(descriptor.name)),
                    (
                        "description",
                        JsonValue::from(descriptor.description.as_str()),
                    ),
                    // MCP canonical wire key (H-01): clients read `inputSchema`.
                    ("inputSchema", descriptor.input_schema.clone()),
                ])
            })
            .collect(),
    )
}

fn call_tool(workspace: &Workspace, request: McpRequest) -> McpResponse {
    let params = match &request.params {
        Some(JsonValue::Object(entries)) => entries.clone(),
        Some(_) => return invalid_params(request.id, "tools/call params must be an object"),
        None => return invalid_params(request.id, "tools/call requires params {name, arguments}"),
    };
    let name = match field(&params, "name").and_then(JsonValue::as_str) {
        Some(name) => name.to_owned(),
        None => return invalid_params(request.id, "params.name must be a string"),
    };
    let arguments = match field(&params, "arguments") {
        None => Vec::new(),
        Some(JsonValue::Object(entries)) => entries.clone(),
        Some(_) => return invalid_params(request.id, "params.arguments must be an object"),
    };

    // Every required param comes from the tool's `required` list in
    // ipc.schema.json; a missing one is -32602, never a tool-level error (TM-6).
    let outcome: ToolOutcome = match name.as_str() {
        TOOL_LIST_FILES => match optional_string(&arguments, "path") {
            Ok(path) => tool_list_files(workspace, path.as_deref().unwrap_or("")),
            Err(message) => return invalid_params(request.id, &message),
        },
        TOOL_READ_FILE => match require_string(&arguments, "path") {
            Ok(path) => tool_read_file(workspace, &path),
            Err(message) => return invalid_params(request.id, &message),
        },
        TOOL_PREVIEW_DIFF => {
            let path = match require_string(&arguments, "path") {
                Ok(path) => path,
                Err(message) => return invalid_params(request.id, &message),
            };
            let new_content = match require_string(&arguments, "new_content") {
                Ok(content) => content,
                Err(message) => return invalid_params(request.id, &message),
            };
            tool_preview_diff(workspace, &path, &new_content)
        }
        TOOL_APPLY_PATCH => {
            let path = match require_string(&arguments, "path") {
                Ok(path) => path,
                Err(message) => return invalid_params(request.id, &message),
            };
            let patch = match require_string(&arguments, "patch") {
                Ok(patch) => patch,
                Err(message) => return invalid_params(request.id, &message),
            };
            let expected = match require_string(&arguments, "expected_sha256") {
                Ok(expected) => expected,
                Err(message) => return invalid_params(request.id, &message),
            };
            tool_apply_patch(workspace, &path, &patch, &expected)
        }
        other => {
            log_event("tool", &[("name", other), ("outcome", "unknown_tool")]);
            return McpResponse::error(
                request.id,
                rpc_error(ERROR_METHOD_NOT_FOUND, format!("unknown tool: {other}")),
            );
        }
    };

    let result = match outcome {
        Ok(content) => ToolResult::ok(content),
        Err(error) => {
            log_event(
                "tool",
                &[
                    ("name", &name),
                    ("outcome", "refused"),
                    ("code", error.code),
                ],
            );
            ToolResult::error(obj(vec![
                ("code", JsonValue::from(error.code)),
                ("message", JsonValue::from(error.message.as_str())),
            ]))
        }
    };
    // Response-size cap: serialize once to measure, and refuse oversized tool
    // payloads (e.g. a huge diff) with an explicit error instead of emitting an
    // unbounded stdio response.
    let encoded_len = json::to_string(&result_to_value(&result))
        .map(|encoded| encoded.len())
        .unwrap_or(usize::MAX);
    if encoded_len > MAX_RESPONSE_BYTES {
        log_event(
            "tool",
            &[
                ("name", &name),
                ("outcome", "refused"),
                ("code", "RESPONSE_TOO_LARGE"),
            ],
        );
        let message =
            format!("response for {name} exceeds the {MAX_RESPONSE_BYTES}-byte response cap");
        let error = ToolResult::error(obj(vec![
            ("code", JsonValue::from("RESPONSE_TOO_LARGE")),
            ("message", JsonValue::from(message.as_str())),
        ]));
        return McpResponse::ok(request.id, result_to_value(&error));
    }
    McpResponse::ok(request.id, result_to_value(&result))
}

fn result_to_value(result: &ToolResult) -> JsonValue {
    obj(vec![
        ("content", result.content.clone()),
        ("is_error", JsonValue::Bool(result.is_error)),
    ])
}

fn invalid_params(id: RequestId, message: &str) -> McpResponse {
    McpResponse::error(id, rpc_error(ERROR_INVALID_PARAMS, message.to_owned()))
}

fn rpc_error(code: i64, message: String) -> RpcError {
    RpcError {
        code,
        message,
        data: None,
    }
}

fn obj(entries: Vec<(&str, JsonValue)>) -> JsonValue {
    JsonValue::Object(
        entries
            .into_iter()
            .map(|(key, value)| (key.to_owned(), value))
            .collect(),
    )
}

fn field<'a>(entries: &'a [(String, JsonValue)], key: &str) -> Option<&'a JsonValue> {
    entries
        .iter()
        .rev()
        .find(|(name, _)| name == key)
        .map(|(_, value)| value)
}

fn require_string(arguments: &[(String, JsonValue)], key: &str) -> Result<String, String> {
    match field(arguments, key) {
        Some(JsonValue::String(value)) => Ok(value.clone()),
        Some(_) => Err(format!("{key} must be a string")),
        None => Err(format!("missing required param: {key}")),
    }
}

fn optional_string(arguments: &[(String, JsonValue)], key: &str) -> Result<Option<String>, String> {
    match field(arguments, key) {
        None => Ok(None),
        Some(JsonValue::String(value)) => Ok(Some(value.clone())),
        Some(_) => Err(format!("{key} must be a string")),
    }
}

// ------------------------------------------------------------------ workspace

struct Workspace {
    /// Canonical workspace root, fixed at startup (DR-4).
    root: PathBuf,
}

#[derive(Clone, Copy, PartialEq, Eq)]
enum PathSpec {
    File,
    Directory,
}

struct Resolved {
    /// Canonical absolute path — the ONLY path any tool acts on.
    full: PathBuf,
    /// Root-relative display path (`/` separators) echoed back to the caller.
    rel: String,
}

struct ToolError {
    code: &'static str,
    message: String,
}

impl ToolError {
    fn new(code: &'static str, message: String) -> ToolError {
        ToolError { code, message }
    }
}

type ToolOutcome = Result<JsonValue, ToolError>;

impl Workspace {
    fn from_env() -> Result<Workspace, String> {
        let raw = match std::env::var_os("QA_WORKSPACE_ROOT") {
            Some(value) if !value.is_empty() => PathBuf::from(value),
            _ => std::env::current_dir().map_err(|error| format!("cwd unavailable: {error}"))?,
        };
        let root = raw
            .canonicalize()
            .map_err(|error| format!("cannot canonicalize {}: {error}", raw.display()))?;
        Ok(Workspace { root })
    }

    /// Resolve a caller-supplied, root-relative path to a canonical path that
    /// provably sits inside the workspace root (TM-1, BR-3).
    fn resolve(&self, relative: &str, spec: PathSpec) -> Result<Resolved, ToolError> {
        let candidate = Path::new(relative);
        let mut has_normal_component = false;
        for component in candidate.components() {
            match component {
                Component::Normal(_) => has_normal_component = true,
                Component::CurDir => {}
                Component::ParentDir => {
                    return Err(ToolError::new(
                        "PATH_TRAVERSAL",
                        format!("path must not contain '..': {}", shorten(relative)),
                    ))
                }
                Component::RootDir | Component::Prefix(_) => {
                    return Err(ToolError::new(
                        "PATH_OUTSIDE_ROOT",
                        format!(
                            "path must be relative to the workspace root: {}",
                            shorten(relative)
                        ),
                    ))
                }
            }
        }
        if !has_normal_component {
            return match spec {
                PathSpec::Directory => Ok(Resolved {
                    full: self.root.clone(),
                    rel: String::new(),
                }),
                PathSpec::File => Err(ToolError::new(
                    "INVALID_ARGUMENT",
                    "path must name a file inside the workspace root".to_owned(),
                )),
            };
        }

        let joined = self.root.join(candidate);
        let full = joined.canonicalize().map_err(|error| match error.kind() {
            io::ErrorKind::NotFound => ToolError::new(
                "PATH_NOT_FOUND",
                format!("no such path in the workspace root: {}", shorten(relative)),
            ),
            _ => ToolError::new(
                "IO_ERROR",
                format!("cannot resolve {}: {error}", shorten(relative)),
            ),
        })?;
        if !self.contains(&full) {
            // Covers `..`-free paths that still escape via a symlink/junction.
            return Err(ToolError::new(
                "PATH_OUTSIDE_ROOT",
                format!(
                    "path resolves outside the workspace root: {}",
                    shorten(relative)
                ),
            ));
        }
        let metadata = std::fs::metadata(&full).map_err(|error| {
            ToolError::new(
                "IO_ERROR",
                format!("cannot stat {}: {error}", shorten(relative)),
            )
        })?;
        match spec {
            PathSpec::File if !metadata.is_file() => {
                return Err(ToolError::new(
                    "NOT_A_FILE",
                    format!("not a regular file: {}", shorten(relative)),
                ))
            }
            PathSpec::Directory if !metadata.is_dir() => {
                return Err(ToolError::new(
                    "NOT_A_DIRECTORY",
                    format!("not a directory: {}", shorten(relative)),
                ))
            }
            _ => {}
        }
        let rel = self.relative_display(&full);
        Ok(Resolved { full, rel })
    }

    /// Component-wise containment test (never a string prefix test, so
    /// `<root>X` is not mistaken for a child of `<root>`); case-insensitive on
    /// Windows, matching the filesystem's own semantics.
    fn contains(&self, path: &Path) -> bool {
        let root: Vec<Component> = self.root.components().collect();
        let target: Vec<Component> = path.components().collect();
        target.len() >= root.len()
            && root
                .iter()
                .zip(target.iter())
                .all(|(left, right)| components_equal(left, right))
    }

    fn relative_display(&self, full: &Path) -> String {
        let root_components = self.root.components().count();
        full.components()
            .skip(root_components)
            .map(|component| component.as_os_str().to_string_lossy().into_owned())
            .collect::<Vec<_>>()
            .join("/")
    }
}

#[cfg(windows)]
fn components_equal(left: &Component<'_>, right: &Component<'_>) -> bool {
    let left = left.as_os_str().to_string_lossy();
    let right = right.as_os_str().to_string_lossy();
    left.eq_ignore_ascii_case(right.as_ref())
}

#[cfg(not(windows))]
fn components_equal(left: &Component<'_>, right: &Component<'_>) -> bool {
    left == right
}

enum OpenFailure {
    Io(io::Error),
    Symlink,
    NotRegular,
}

/// Open a canonical path without following a symlink/reparse point (TM-1/TM-2).
///
/// On Windows FILE_FLAG_OPEN_REPARSE_POINT makes the handle refer to the link
/// itself; on Unix O_NOFOLLOW refuses a symlink at the final component. Either
/// way a path swapped after the confinement check is refused here instead of
/// being read or written through. The post-open metadata check remains as a
/// defense for platforms where no no-follow flag was set.
fn open_no_follow(path: &Path, write: bool) -> Result<File, OpenFailure> {
    let mut options = OpenOptions::new();
    options.read(true);
    if write {
        options.write(true);
    }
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
    let file = match options.open(path) {
        Ok(file) => file,
        Err(error) => {
            #[cfg(unix)]
            {
                if error.kind() == io::ErrorKind::FilesystemLoop
                    || std::fs::symlink_metadata(path)
                        .map(|metadata| metadata.file_type().is_symlink())
                        .unwrap_or(false)
                {
                    return Err(OpenFailure::Symlink);
                }
            }
            return Err(OpenFailure::Io(error));
        }
    };
    let file_type = file.metadata().map_err(OpenFailure::Io)?.file_type();
    if file_type.is_symlink() {
        return Err(OpenFailure::Symlink);
    }
    if !file_type.is_file() {
        return Err(OpenFailure::NotRegular);
    }
    Ok(file)
}

fn open_error(failure: OpenFailure, rel: &str) -> ToolError {
    match failure {
        OpenFailure::Io(error) => io_error("open", rel, &error),
        OpenFailure::Symlink => ToolError::new(
            "PATH_SYMLINK_ESCAPE",
            format!("{rel} is a symlink; refusing to follow it"),
        ),
        OpenFailure::NotRegular => {
            ToolError::new("NOT_A_FILE", format!("not a regular file: {rel}"))
        }
    }
}

fn io_error(action: &str, rel: &str, error: &io::Error) -> ToolError {
    let code = match error.kind() {
        io::ErrorKind::NotFound => "PATH_NOT_FOUND",
        _ => "IO_ERROR",
    };
    ToolError::new(code, format!("{action} {rel}: {error}"))
}

fn shorten(text: &str) -> String {
    const MAX_CHARS: usize = 160;
    if text.chars().count() <= MAX_CHARS {
        return text.to_owned();
    }
    let mut out: String = text.chars().take(MAX_CHARS).collect();
    out.push('…');
    out
}

// ---------------------------------------------------------------------- tools

fn tool_list_files(workspace: &Workspace, path: &str) -> ToolOutcome {
    let target = workspace.resolve(path, PathSpec::Directory)?;
    let mut entries: Vec<(String, bool)> = Vec::new();
    let iterator =
        std::fs::read_dir(&target.full).map_err(|error| io_error("list", &target.rel, &error))?;
    for entry in iterator {
        let entry = entry.map_err(|error| io_error("list", &target.rel, &error))?;
        let name = entry.file_name().to_string_lossy().into_owned();
        let is_dir = entry.file_type().map(|kind| kind.is_dir()).unwrap_or(false);
        entries.push((name, is_dir));
    }
    entries.sort_by(|left, right| left.0.cmp(&right.0));
    let entries = entries
        .into_iter()
        .map(|(name, is_dir)| {
            obj(vec![
                ("name", JsonValue::from(name.as_str())),
                ("is_dir", JsonValue::Bool(is_dir)),
            ])
        })
        .collect();
    Ok(obj(vec![
        ("path", JsonValue::from(target.rel.as_str())),
        ("entries", JsonValue::Array(entries)),
    ]))
}

fn tool_read_file(workspace: &Workspace, path: &str) -> ToolOutcome {
    let target = workspace.resolve(path, PathSpec::File)?;
    let content = read_utf8(&target)?;
    Ok(obj(vec![
        ("path", JsonValue::from(target.rel.as_str())),
        ("content", JsonValue::from(content.as_str())),
    ]))
}

fn tool_preview_diff(workspace: &Workspace, path: &str, new_content: &str) -> ToolOutcome {
    let target = workspace.resolve(path, PathSpec::File)?;
    let current = read_utf8(&target)?;
    let diff = unified_diff(&target.rel, &current, new_content);
    Ok(obj(vec![
        ("path", JsonValue::from(target.rel.as_str())),
        ("diff", JsonValue::from(diff.as_str())),
    ]))
}

fn tool_apply_patch(
    workspace: &Workspace,
    path: &str,
    patch: &str,
    expected_sha256: &str,
) -> ToolOutcome {
    if !is_sha256_hex(expected_sha256) {
        return Err(ToolError::new(
            "INVALID_ARGUMENT",
            "expected_sha256 must be 64 hexadecimal characters".to_owned(),
        ));
    }
    let target = workspace.resolve(path, PathSpec::File)?;

    // One no-follow open for the hash and read (TM-2): no re-canonicalize
    // between verification and patch application.
    let mut file =
        open_no_follow(&target.full, false).map_err(|failure| open_error(failure, &target.rel))?;
    let current = read_bounded(&mut file, &target.rel)?;

    let actual = sha256_hex(&current);
    if actual != expected_sha256.to_ascii_lowercase() {
        return Err(ToolError::new(
            "CHECKSUM_MISMATCH",
            format!(
                "checksum mismatch for {}: expected {expected_sha256}, current bytes hash to {actual}; no write performed",
                target.rel
            ),
        ));
    }

    let text = String::from_utf8(current).map_err(|_| {
        ToolError::new(
            "NOT_UTF8",
            format!("{} is not valid UTF-8 text", target.rel),
        )
    })?;
    let hunks = parse_patch(patch).map_err(|detail| {
        ToolError::new(
            "MALFORMED_PATCH",
            format!(
                "malformed patch for {}: {detail}; file unchanged",
                target.rel
            ),
        )
    })?;
    let updated = apply_hunks(&text, &hunks).map_err(|detail| {
        ToolError::new(
            "PATCH_APPLY_FAILED",
            format!(
                "patch does not apply to {}: {detail}; file unchanged",
                target.rel
            ),
        )
    })?;
    if updated.len() > MAX_FILE_BYTES {
        return Err(ToolError::new(
            "FILE_TOO_LARGE",
            format!(
                "patch result for {} is {} bytes, exceeding the {MAX_FILE_BYTES}-byte file cap; no write performed",
                target.rel,
                updated.len()
            ),
        ));
    }

    drop(file);
    write_atomic(&target, updated.as_bytes(), text.as_bytes())?;
    log_event("patch_applied", &[("path", &target.rel)]);
    Ok(obj(vec![
        ("path", JsonValue::from(target.rel.as_str())),
        ("applied", JsonValue::Bool(true)),
    ]))
}

/// Create a temp file next to the target and remove it if anything fails
/// before the rename succeeds.
struct TempFileGuard {
    path: Option<PathBuf>,
}

impl TempFileGuard {
    fn new(path: PathBuf) -> TempFileGuard {
        TempFileGuard { path: Some(path) }
    }

    fn disarm(&mut self) {
        self.path = None;
    }
}

impl Drop for TempFileGuard {
    fn drop(&mut self) {
        if let Some(path) = self.path.take() {
            let _ = std::fs::remove_file(path);
        }
    }
}

/// Atomically replace the target: write a fresh temp file in the same directory,
/// flush its contents to disk (fsync), revalidate that the target still holds
/// `expected_current` bytes (the bytes the patch was computed against), then
/// rename it over the target. Readers see either the old file or the complete
/// new file, never a truncated mix.
fn write_atomic(target: &Resolved, bytes: &[u8], expected_current: &[u8]) -> Result<(), ToolError> {
    let parent = target.full.parent().ok_or_else(|| {
        ToolError::new(
            "IO_ERROR",
            format!("cannot determine parent directory of {}", target.rel),
        )
    })?;
    let file_name = target
        .full
        .file_name()
        .ok_or_else(|| ToolError::new("IO_ERROR", format!("{} has no file name", target.rel)))?
        .to_string_lossy()
        .into_owned();

    let mut temp_path = PathBuf::new();
    let mut temp_file = None;
    for _ in 0..16 {
        let nonce = TEMP_COUNTER.fetch_add(1, Ordering::Relaxed);
        let candidate = parent.join(format!(".{file_name}.{}.{nonce}.tmp", std::process::id()));
        match OpenOptions::new()
            .write(true)
            .create_new(true)
            .open(&candidate)
        {
            Ok(file) => {
                temp_path = candidate;
                temp_file = Some(file);
                break;
            }
            Err(error) if error.kind() == io::ErrorKind::AlreadyExists => continue,
            Err(error) => return Err(io_error("create temp for", &target.rel, &error)),
        }
    }
    let mut temp_file = temp_file.ok_or_else(|| {
        ToolError::new(
            "IO_ERROR",
            format!("cannot create a unique temp file for {}", target.rel),
        )
    })?;
    let mut guard = TempFileGuard::new(temp_path.clone());

    #[cfg(unix)]
    {
        let permissions = std::fs::metadata(&target.full)
            .map_err(|error| io_error("stat", &target.rel, &error))?
            .permissions();
        temp_file
            .set_permissions(permissions)
            .map_err(|error| io_error("chmod", &target.rel, &error))?;
    }

    temp_file
        .write_all(bytes)
        .map_err(|error| io_error("write", &target.rel, &error))?;
    temp_file
        .sync_all()
        .map_err(|error| io_error("sync", &target.rel, &error))?;
    drop(temp_file);

    // F-104 AC-11 (OD-6): deterministic test seam. In debug builds only, the
    // env var QA_WORKSPACE_TEST_RACE_WRITE simulates a concurrent local writer
    // after the temp write + fsync and before the re-check below, so the
    // CHECKSUM_MISMATCH branch is exercised without timing luck. Compiled out
    // of release builds.
    #[cfg(debug_assertions)]
    {
        if let Ok(concurrent) = std::env::var("QA_WORKSPACE_TEST_RACE_WRITE") {
            let _ = std::fs::write(&target.full, concurrent.as_bytes());
        }
    }

    // TOCTOU close: the hash-check/read happened before the temp write, so
    // another writer could have changed the target since. Re-open the target
    // by path (no-follow) and confirm its bytes still equal the bytes the patch
    // was applied to immediately before replacing it.
    let changed = || {
        ToolError::new(
            "CHECKSUM_MISMATCH",
            format!(
                "{} changed while the patch was being applied; no write performed",
                target.rel
            ),
        )
    };
    let mut recheck = open_no_follow(&target.full, false).map_err(|_| changed())?;
    let current_now = read_bounded(&mut recheck, &target.rel).map_err(|_| changed())?;
    drop(recheck);
    if current_now != expected_current {
        return Err(changed());
    }

    // Residual R-1 (reviewed, accepted): the re-check above narrows the TOCTOU
    // window but cannot close it with std-only APIs under `forbid(unsafe_code)`
    // — an atomic compare-and-swap needs an OS file lock (LockFileEx/flock) or
    // openat/dir-fd relative ops. Exploiting the remaining gap needs a
    // concurrent local writer that already has direct write authority inside
    // the workspace. Intermediate directory components are resolved and
    // canonicalised by `resolve`; the final component is opened no-follow.
    std::fs::rename(&temp_path, &target.full)
        .map_err(|error| io_error("replace", &target.rel, &error))?;
    guard.disarm();

    // Best-effort directory fsync so the rename itself is durable on Unix.
    #[cfg(unix)]
    {
        if let Ok(directory) = File::open(parent) {
            let _ = directory.sync_all();
        }
    }
    Ok(())
}

fn read_utf8(target: &Resolved) -> Result<String, ToolError> {
    let mut file =
        open_no_follow(&target.full, false).map_err(|failure| open_error(failure, &target.rel))?;
    let bytes = read_bounded(&mut file, &target.rel)?;
    String::from_utf8(bytes).map_err(|_| {
        ToolError::new(
            "NOT_UTF8",
            format!("{} is not valid UTF-8 text", target.rel),
        )
    })
}

/// Read a whole file under [`MAX_FILE_BYTES`]. Reads at most one byte past the
/// cap so an oversize file is refused with an explicit `FILE_TOO_LARGE` error
/// instead of being read unbounded or silently truncated.
fn read_bounded(file: &mut File, rel: &str) -> Result<Vec<u8>, ToolError> {
    let mut bytes = Vec::new();
    let cap = (MAX_FILE_BYTES as u64).saturating_add(1);
    Read::take(&mut *file, cap)
        .read_to_end(&mut bytes)
        .map_err(|error| io_error("read", rel, &error))?;
    if bytes.len() > MAX_FILE_BYTES {
        return Err(ToolError::new(
            "FILE_TOO_LARGE",
            format!("{rel} exceeds the {MAX_FILE_BYTES}-byte file cap"),
        ));
    }
    Ok(bytes)
}

fn is_sha256_hex(text: &str) -> bool {
    text.len() == 64 && text.bytes().all(|byte| byte.is_ascii_hexdigit())
}

// ---------------------------------------------------------------------- diff

/// Unified diff with zero context lines between the current bytes and the
/// proposed content; the file is never touched (AC-19).
///
/// SIMPLIFICATION: one hunk per diff, trimming the common leading and trailing
/// lines only — no LCS/hunk splitting. Ceiling: an edit in the middle of a large
/// file emits the whole changed middle block in one hunk. Upgrade path: a
/// Myers/LCS diff with 3 lines of context, unchanged wire shape.
fn unified_diff(rel: &str, old: &str, new: &str) -> String {
    if old == new {
        return String::new();
    }
    let old_lines: Vec<&str> = old.split('\n').collect();
    let new_lines: Vec<&str> = new.split('\n').collect();

    let mut prefix = 0;
    while prefix < old_lines.len()
        && prefix < new_lines.len()
        && old_lines[prefix] == new_lines[prefix]
    {
        prefix += 1;
    }
    let mut suffix = 0;
    while suffix < old_lines.len() - prefix
        && suffix < new_lines.len() - prefix
        && old_lines[old_lines.len() - 1 - suffix] == new_lines[new_lines.len() - 1 - suffix]
    {
        suffix += 1;
    }

    let removed = &old_lines[prefix..old_lines.len() - suffix];
    let added = &new_lines[prefix..new_lines.len() - suffix];

    let mut out = String::new();
    out.push_str(&format!("--- a/{rel}\n+++ b/{rel}\n"));
    out.push_str(&format!(
        "@@ -{},{} +{},{} @@\n",
        prefix + 1,
        removed.len(),
        prefix + 1,
        added.len()
    ));
    for line in removed {
        out.push('-');
        out.push_str(line);
        out.push('\n');
    }
    for line in added {
        out.push('+');
        out.push_str(line);
        out.push('\n');
    }
    out
}

// --------------------------------------------------------------------- patch

struct Hunk {
    old_start: usize,
    old_len: usize,
    new_len: usize,
    /// `(' '|'-'|'+', content)` per hunk body line.
    lines: Vec<(char, String)>,
}

impl Hunk {
    fn consumed_old(&self) -> usize {
        self.lines.iter().filter(|(tag, _)| *tag != '+').count()
    }

    fn consumed_new(&self) -> usize {
        self.lines.iter().filter(|(tag, _)| *tag != '-').count()
    }

    fn complete(&self) -> bool {
        self.consumed_old() >= self.old_len && self.consumed_new() >= self.new_len
    }
}

/// Parse a unified diff for ONE file. Anything the applier cannot honour
/// exactly (truncated hunk, bad header, multi-file patch, unsupported marker)
/// is an error, so a malformed patch can never half-apply (AC-23).
fn parse_patch(patch: &str) -> Result<Vec<Hunk>, String> {
    let mut hunks: Vec<Hunk> = Vec::new();
    let mut current: Option<Hunk> = None;
    let mut seen_file_header = false;

    for raw in patch.split('\n') {
        let line = raw.strip_suffix('\r').unwrap_or(raw);
        if line.starts_with("@@") {
            if let Some(hunk) = current.take() {
                finish_hunk(hunk, &mut hunks)?;
            }
            current = Some(parse_hunk_header(line)?);
            continue;
        }
        match current.as_mut() {
            Some(hunk) => {
                // Explicit parser state: while the hunk still needs lines it
                // is open and every non-empty line is a hunk body line by its
                // tag. A removed line whose content starts with "-- " renders
                // as "--- " and MUST stay a removed line ("-- ...") here,
                // never be mistaken for a multi-file header. Only a closed
                // hunk (declared old/new counts already met) is at a header
                // boundary where "--- " starts another file.
                if !hunk.complete() {
                    if line.is_empty() {
                        // Trailing whitespace stripped by a caller: a blank
                        // line inside an open hunk is an empty context line.
                        hunk.lines.push((' ', String::new()));
                        continue;
                    }
                    match line.as_bytes()[0] {
                        b' ' => hunk.lines.push((' ', line[1..].to_owned())),
                        b'-' => hunk.lines.push(('-', line[1..].to_owned())),
                        b'+' => hunk.lines.push(('+', line[1..].to_owned())),
                        b'\\' => {
                            return Err(
                                "the '\\ No newline at end of file' marker is not supported"
                                    .to_owned(),
                            )
                        }
                        _ => {
                            return Err(format!("unexpected line inside a hunk: {}", shorten(line)))
                        }
                    }
                } else {
                    if line.is_empty() {
                        continue;
                    }
                    if line.starts_with("--- ") {
                        return Err(
                            "multi-file patches are refused (apply_patch targets one file)"
                                .to_owned(),
                        );
                    }
                    return Err(format!("unexpected line after hunk: {}", shorten(line)));
                }
            }
            None => {
                if line.is_empty() || line.starts_with("index ") || line.starts_with("diff ") {
                    continue;
                }
                if line.starts_with("--- ") {
                    if seen_file_header {
                        return Err(
                            "multi-file patches are refused (apply_patch targets one file)"
                                .to_owned(),
                        );
                    }
                    seen_file_header = true;
                    continue;
                }
                if line.starts_with("+++ ") {
                    continue;
                }
                return Err(format!("patch line outside any hunk: {}", shorten(line)));
            }
        }
    }
    if let Some(hunk) = current.take() {
        finish_hunk(hunk, &mut hunks)?;
    }
    if hunks.is_empty() {
        return Err("patch contains no hunks".to_owned());
    }
    Ok(hunks)
}

fn finish_hunk(hunk: Hunk, out: &mut Vec<Hunk>) -> Result<(), String> {
    let old = hunk.consumed_old();
    let new = hunk.consumed_new();
    if old != hunk.old_len || new != hunk.new_len {
        return Err(format!(
            "hunk at line {} declares -{old_len} +{new_len} but carries {old} removed/context and {new} added/context lines",
            hunk.old_start,
            old_len = hunk.old_len,
            new_len = hunk.new_len,
        ));
    }
    out.push(hunk);
    Ok(())
}

fn parse_hunk_header(line: &str) -> Result<Hunk, String> {
    let rest = line
        .strip_prefix("@@")
        .ok_or_else(|| format!("malformed hunk header: {}", shorten(line)))?;
    let end = rest
        .find("@@")
        .ok_or_else(|| format!("malformed hunk header: {}", shorten(line)))?;
    let mut parts = rest[..end].split_whitespace();
    let old = parts
        .next()
        .ok_or_else(|| format!("malformed hunk header: {}", shorten(line)))?;
    let new = parts
        .next()
        .ok_or_else(|| format!("malformed hunk header: {}", shorten(line)))?;
    if parts.next().is_some() {
        return Err(format!("malformed hunk header: {}", shorten(line)));
    }
    let (old_start, old_len) = parse_hunk_range(
        old.strip_prefix('-')
            .ok_or_else(|| format!("malformed hunk range: {}", shorten(old)))?,
    )?;
    let (new_start, new_len) = parse_hunk_range(
        new.strip_prefix('+')
            .ok_or_else(|| format!("malformed hunk range: {}", shorten(new)))?,
    )?;
    if old_start == 0 || (new_start == 0 && new_len > 0) {
        return Err(format!("hunk line numbers start at 1: {}", shorten(line)));
    }
    Ok(Hunk {
        old_start,
        old_len,
        new_len,
        lines: Vec::new(),
    })
}

fn parse_hunk_range(text: &str) -> Result<(usize, usize), String> {
    let mut parts = text.split(',');
    let start: usize = parts
        .next()
        .ok_or_else(|| format!("malformed hunk range: {}", shorten(text)))?
        .parse()
        .map_err(|_| format!("malformed hunk range: {}", shorten(text)))?;
    let len: usize = match parts.next() {
        Some(value) => value
            .parse()
            .map_err(|_| format!("malformed hunk range: {}", shorten(text)))?,
        None => 1,
    };
    if parts.next().is_some() {
        return Err(format!("malformed hunk range: {}", shorten(text)));
    }
    Ok((start, len))
}

/// Apply parsed hunks to the current text. Every context/removed line must
/// match the file exactly, so a patch built against different bytes fails
/// instead of producing a blended file (TM-2).
/// Decide the line ending an added line in this hunk should use from the old
/// lines the hunk covers (context and removed), so a patch to a mixed-ending
/// file preserves each region's style instead of one global guess.
fn hunk_uses_crlf(old_lines: &[&str], start: usize, hunk: &Hunk) -> bool {
    let consumed = hunk.consumed_old();
    let mut crlf = 0usize;
    let mut lf = 0usize;
    let mut first = None;
    for line in old_lines.iter().skip(start).take(consumed) {
        let is_crlf = line.ends_with('\r');
        if first.is_none() {
            first = Some(is_crlf);
        }
        if is_crlf {
            crlf += 1;
        } else {
            lf += 1;
        }
    }
    if let Some(first) = first {
        return if crlf == lf { first } else { crlf > lf };
    }
    // Pure insertion: borrow the ending from the nearest surrounding line.
    if let Some(line) = old_lines[..start.min(old_lines.len())]
        .iter()
        .rev()
        .find(|line| !line.is_empty())
    {
        return line.ends_with('\r');
    }
    old_lines
        .iter()
        .skip(start)
        .find(|line| !line.is_empty())
        .map(|line| line.ends_with('\r'))
        .unwrap_or(false)
}

fn apply_hunks(old: &str, hunks: &[Hunk]) -> Result<String, String> {
    let old_lines: Vec<&str> = old.split('\n').collect();
    let mut out: Vec<String> = Vec::with_capacity(old_lines.len());
    let mut cursor = 0usize;

    for hunk in hunks {
        let start = hunk.old_start.saturating_sub(1);
        if start < cursor {
            return Err(format!(
                "hunk starting at line {} overlaps the previous hunk",
                hunk.old_start
            ));
        }
        if start > old_lines.len() {
            return Err(format!(
                "hunk starting at line {} is past the end of the file ({} lines)",
                hunk.old_start,
                old_lines.len()
            ));
        }
        while cursor < start {
            out.push(old_lines[cursor].to_owned());
            cursor += 1;
        }
        let crlf = hunk_uses_crlf(&old_lines, start, hunk);
        for (tag, text) in &hunk.lines {
            match tag {
                ' ' => {
                    let actual = old_lines.get(cursor).ok_or_else(|| {
                        format!("context line at {} is past the end of the file", cursor + 1)
                    })?;
                    if actual.trim_end_matches('\r') != text {
                        return Err(format!(
                            "context mismatch at line {}: expected {:?}, found {:?}",
                            cursor + 1,
                            text,
                            actual
                        ));
                    }
                    out.push((*actual).to_owned());
                    cursor += 1;
                }
                '-' => {
                    let actual = old_lines.get(cursor).ok_or_else(|| {
                        format!("removed line {} is past the end of the file", cursor + 1)
                    })?;
                    if actual.trim_end_matches('\r') != text {
                        return Err(format!(
                            "removed line {} does not match the file: expected {:?}, found {:?}",
                            cursor + 1,
                            text,
                            actual
                        ));
                    }
                    cursor += 1;
                }
                _ => {
                    // Preserve the file's own line ending for added lines.
                    if crlf {
                        out.push(format!("{text}\r"));
                    } else {
                        out.push(text.clone());
                    }
                }
            }
        }
    }
    while cursor < old_lines.len() {
        out.push(old_lines[cursor].to_owned());
        cursor += 1;
    }
    Ok(out.join("\n"))
}
