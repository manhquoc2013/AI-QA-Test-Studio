//! AC-17..AC-23 — qa-workspace-mcp tools contract over stdio JSON-RPC
//! (QA-owned acceptance cases, wave 2). Each test spawns the real binary with
//! QA_WORKSPACE_ROOT pointed at a fresh fixture tree.

use std::io::{BufRead, BufReader, Write};
use std::path::{Path, PathBuf};
use std::process::{Child, ChildStdin, Command, Stdio};
use std::sync::atomic::{AtomicUsize, Ordering};
use std::sync::mpsc;
use std::time::{Duration, Instant, SystemTime, UNIX_EPOCH};

use qa_core_py::json::{self, JsonValue};
use qa_core_py::sha256::sha256_hex;

fn bin() -> String {
    match std::env::var("CARGO_BIN_EXE_qa-workspace-mcp") {
        Ok(path) => path,
        Err(_) => {
            let mut names: Vec<String> = std::env::vars()
                .filter(|(k, _)| k.contains("BIN_EXE"))
                .map(|(k, _)| k)
                .collect();
            names.sort();
            panic!("qa-workspace-mcp bin path not found; CARGO_BIN_EXE vars present: {names:?}")
        }
    }
}
const SCHEMA: &str = include_str!("../../qa-core-py/contracts/ipc.schema.json");

static COUNTER: AtomicUsize = AtomicUsize::new(0);

fn unique() -> String {
    let nanos = SystemTime::now()
        .duration_since(UNIX_EPOCH)
        .unwrap()
        .subsec_nanos();
    format!("{}_{}", nanos, COUNTER.fetch_add(1, Ordering::SeqCst))
}

fn temp_dir(tag: &str) -> PathBuf {
    let dir = std::env::temp_dir().join(format!(
        "qa_m005_w2_{tag}_{}_{}",
        std::process::id(),
        unique()
    ));
    std::fs::create_dir_all(&dir).unwrap();
    dir
}

struct TempRoot(PathBuf);
impl TempRoot {
    fn new(tag: &str) -> TempRoot {
        TempRoot(temp_dir(tag))
    }
    fn path(&self) -> &Path {
        &self.0
    }
}
impl Drop for TempRoot {
    fn drop(&mut self) {
        let _ = std::fs::remove_dir_all(&self.0);
    }
}

/// Fixture root: dir_a/{one.txt,two.txt}, top.txt, empty sub/.
fn fixture(tag: &str) -> TempRoot {
    let root = TempRoot::new(tag);
    std::fs::create_dir_all(root.path().join("dir_a")).unwrap();
    std::fs::write(root.path().join("dir_a/one.txt"), "alpha\n").unwrap();
    std::fs::write(root.path().join("dir_a/two.txt"), "beta\n").unwrap();
    std::fs::write(root.path().join("top.txt"), "line1\nline2\n").unwrap();
    std::fs::create_dir_all(root.path().join("sub")).unwrap();
    root
}

struct Server {
    child: Child,
    stdin: ChildStdin,
    rx: mpsc::Receiver<Option<String>>,
    stderr_log: PathBuf,
}

const RACE_ENV: &str = "QA_WORKSPACE_TEST_RACE_WRITE";

impl Server {
    fn start(workspace_root: &Path) -> Server {
        Server::start_with_race(workspace_root, None)
    }

    /// F-104 AC-11: `race_content` arms the debug-only `write_atomic` seam.
    fn start_with_race(workspace_root: &Path, race_content: Option<&str>) -> Server {
        // The diagnostic stderr log lives OUTSIDE the workspace root so the
        // root listing (AC-17) sees only fixture entries.
        let log_path = workspace_root
            .parent()
            .unwrap_or(workspace_root)
            .join(format!(
                "server-{}.stderr.log",
                workspace_root
                    .file_name()
                    .unwrap_or_default()
                    .to_string_lossy()
            ));
        let log_file = std::fs::File::create(&log_path).unwrap();
        let mut cmd = Command::new(bin());
        cmd.stdin(Stdio::piped())
            .stdout(Stdio::piped())
            .stderr(Stdio::from(log_file));
        cmd.env("QA_WORKSPACE_ROOT", workspace_root);
        cmd.env_remove(RACE_ENV);
        if let Some(content) = race_content {
            cmd.env(RACE_ENV, content);
        }
        let mut child = cmd.spawn().expect("qa-workspace-mcp must start");
        let stdin = child.stdin.take().unwrap();
        let stdout = child.stdout.take().unwrap();
        let (tx, rx) = mpsc::channel();
        std::thread::spawn(move || {
            let mut reader = BufReader::new(stdout);
            let mut line = String::new();
            loop {
                line.clear();
                match reader.read_line(&mut line) {
                    Ok(0) | Err(_) => {
                        let _ = tx.send(None);
                        break;
                    }
                    Ok(_) => {
                        let s = line.trim_end_matches(['\r', '\n']).to_owned();
                        if tx.send(Some(s)).is_err() {
                            break;
                        }
                    }
                }
            }
        });
        Server {
            child,
            stdin,
            rx,
            stderr_log: log_path,
        }
    }

    fn request(&mut self, text: &str) -> JsonValue {
        self.stdin.write_all(text.as_bytes()).unwrap();
        self.stdin.write_all(b"\n").unwrap();
        self.stdin.flush().unwrap();
        let line = self
            .rx
            .recv_timeout(Duration::from_secs(90))
            .unwrap_or_else(|_| panic!("no response (stderr log: {})", self.stderr_log.display()))
            .unwrap_or_else(|| {
                panic!(
                    "server stdout closed (stderr log: {})",
                    self.stderr_log.display()
                )
            });
        json::parse(&line).unwrap_or_else(|e| panic!("unparseable response {line:?}: {e}"))
    }

    fn shutdown(mut self) {
        drop(self.stdin);
        let deadline = Instant::now() + Duration::from_secs(5);
        loop {
            match self.child.try_wait() {
                Ok(Some(_)) => break,
                _ => {
                    if Instant::now() > deadline {
                        let _ = self.child.kill();
                        let _ = self.child.wait();
                        break;
                    }
                    std::thread::sleep(Duration::from_millis(20));
                }
            }
        }
    }

    /// Write a frame WITHOUT a trailing newline, close stdin (EOF mid-line)
    /// and return the single response the server must emit for it.
    fn request_at_eof(mut self, text: &str) -> JsonValue {
        self.stdin.write_all(text.as_bytes()).unwrap();
        self.stdin.flush().unwrap();
        drop(self.stdin);
        let line = self
            .rx
            .recv_timeout(Duration::from_secs(90))
            .unwrap_or_else(|_| panic!("no response (stderr log: {})", self.stderr_log.display()))
            .unwrap_or_else(|| {
                panic!(
                    "server stdout closed (stderr log: {})",
                    self.stderr_log.display()
                )
            });
        let deadline = Instant::now() + Duration::from_secs(5);
        loop {
            match self.child.try_wait() {
                Ok(Some(_)) => break,
                _ => {
                    if Instant::now() > deadline {
                        let _ = self.child.kill();
                        let _ = self.child.wait();
                        break;
                    }
                    std::thread::sleep(Duration::from_millis(20));
                }
            }
        }
        json::parse(&line).unwrap_or_else(|e| panic!("unparseable response {line:?}: {e}"))
    }
}

fn rpc(method: &str, id: i64, params: Option<JsonValue>) -> String {
    let mut entries = vec![
        ("jsonrpc".to_owned(), JsonValue::String("2.0".to_owned())),
        (
            "id".to_owned(),
            JsonValue::Number(qa_core_py::json::JsonNumber::Int(id)),
        ),
        ("method".to_owned(), JsonValue::String(method.to_owned())),
    ];
    if let Some(p) = params {
        entries.push(("params".to_owned(), p));
    }
    json::to_string(&JsonValue::Object(entries)).unwrap()
}

fn call_params(name: &str, args: Vec<(&str, JsonValue)>) -> JsonValue {
    JsonValue::Object(vec![
        ("name".to_owned(), JsonValue::String(name.to_owned())),
        (
            "arguments".to_owned(),
            JsonValue::Object(args.into_iter().map(|(k, v)| (k.to_owned(), v)).collect()),
        ),
    ])
}

fn strv(s: &str) -> JsonValue {
    JsonValue::String(s.to_owned())
}

fn get<'a>(v: &'a JsonValue, k: &str) -> &'a JsonValue {
    v.get(k)
        .unwrap_or_else(|| panic!("response missing {k}: {v:?}"))
}

/// The tool-level error `code` string inside `result.content` (is_error:true).
fn tool_code(v: &JsonValue) -> String {
    let content = get(get(v, "result"), "content");
    get(content, "code")
        .as_str()
        .expect("error code string")
        .to_owned()
}

#[test]
fn list_files_and_read_file_return_content_and_missing_path_errors() {
    let root = fixture("ac17");
    let mut s = Server::start(root.path());

    // list_files at the root (path omitted).
    let resp = s.request(&rpc(
        "tools/call",
        1,
        Some(call_params("list_files", vec![])),
    ));
    let result = get(&resp, "result");
    assert_eq!(get(result, "is_error"), &JsonValue::Bool(false));
    let entries = get(get(result, "content"), "entries").as_array().unwrap();
    let got: Vec<(String, bool)> = entries
        .iter()
        .map(|e| {
            let name = e
                .get("name")
                .and_then(JsonValue::as_str)
                .unwrap()
                .to_owned();
            let is_dir = match e.get("is_dir") {
                Some(JsonValue::Bool(b)) => *b,
                _ => panic!("is_dir must be bool"),
            };
            (name, is_dir)
        })
        .collect();
    assert_eq!(
        got,
        vec![
            ("dir_a".to_owned(), true),
            ("sub".to_owned(), true),
            ("top.txt".to_owned(), false),
        ],
        "root listing must be sorted name+flag"
    );

    // read_file returns exact content.
    let r = s.request(&rpc(
        "tools/call",
        2,
        Some(call_params("read_file", vec![("path", strv("top.txt"))])),
    ));
    let c2 = get(get(&r, "result"), "content");
    assert_eq!(get(c2, "path").as_str(), Some("top.txt"));
    assert_eq!(get(c2, "content").as_str(), Some("line1\nline2\n"));

    // list_files a subdirectory returns its entries.
    let r = s.request(&rpc(
        "tools/call",
        3,
        Some(call_params("list_files", vec![("path", strv("dir_a"))])),
    ));
    let names: Vec<&str> = get(get(get(&r, "result"), "content"), "entries")
        .as_array()
        .unwrap()
        .iter()
        .filter_map(|e| e.get("name").and_then(JsonValue::as_str))
        .collect();
    assert_eq!(names, vec!["one.txt", "two.txt"]);

    // Missing path → error result, never a panic.
    let r = s.request(&rpc(
        "tools/call",
        4,
        Some(call_params(
            "read_file",
            vec![("path", strv("missing.txt"))],
        )),
    ));
    assert_eq!(get(get(&r, "result"), "is_error"), &JsonValue::Bool(true));
    assert_eq!(tool_code(&r), "PATH_NOT_FOUND");

    // Reading a directory → NOT_A_FILE.
    let r = s.request(&rpc(
        "tools/call",
        5,
        Some(call_params("read_file", vec![("path", strv("dir_a"))])),
    ));
    assert_eq!(tool_code(&r), "NOT_A_FILE");

    s.shutdown();
}

#[test]
fn traversal_absolute_and_symlink_escapes_are_refused() {
    let root = fixture("ac18");
    // Junction whose target sits OUTSIDE the workspace root.
    let outside = TempRoot::new("ac18_out");
    std::fs::write(outside.path().join("secret.txt"), "secret\n").unwrap();
    let link = root.path().join("link");
    let status = Command::new("cmd")
        .args([
            "/c",
            "mklink",
            "/J",
            &link.display().to_string(),
            &outside.path().display().to_string(),
        ])
        .status();
    assert!(
        status.map(|s| s.success()).unwrap_or(false),
        "mklink /J must succeed (junction escape fixture)"
    );

    let mut s = Server::start(root.path());

    // `..` traversal → PATH_TRAVERSAL.
    let r = s.request(&rpc(
        "tools/call",
        1,
        Some(call_params(
            "read_file",
            vec![("path", strv("../outside.txt"))],
        )),
    ));
    assert_eq!(tool_code(&r), "PATH_TRAVERSAL");

    // Absolute path outside the root → PATH_OUTSIDE_ROOT.
    let r = s.request(&rpc(
        "tools/call",
        2,
        Some(call_params(
            "read_file",
            vec![("path", strv("C:\\Windows\\win.ini"))],
        )),
    ));
    assert_eq!(tool_code(&r), "PATH_OUTSIDE_ROOT");

    // Junction escaping the root (directory and file through it) → refused.
    let r = s.request(&rpc(
        "tools/call",
        3,
        Some(call_params("list_files", vec![("path", strv("link"))])),
    ));
    assert_eq!(tool_code(&r), "PATH_OUTSIDE_ROOT");
    let r = s.request(&rpc(
        "tools/call",
        4,
        Some(call_params(
            "read_file",
            vec![("path", strv("link/secret.txt"))],
        )),
    ));
    assert_eq!(tool_code(&r), "PATH_OUTSIDE_ROOT");

    s.shutdown();
}

#[test]
fn preview_diff_returns_unified_diff_without_changing_bytes() {
    let root = fixture("ac19");
    let before = std::fs::read(root.path().join("top.txt")).unwrap();
    let mut s = Server::start(root.path());

    let r = s.request(&rpc(
        "tools/call",
        1,
        Some(call_params(
            "preview_diff",
            vec![
                ("path", strv("top.txt")),
                ("new_content", strv("line1\nLINE2X\n")),
            ],
        )),
    ));
    let result = get(&r, "result");
    assert_eq!(get(result, "is_error"), &JsonValue::Bool(false));
    let diff = get(get(result, "content"), "diff").as_str().unwrap();
    assert!(
        diff.contains("--- a/top.txt"),
        "diff must name the file: {diff}"
    );
    assert!(diff.contains("+++ b/top.txt"), "diff: {diff}");
    assert!(diff.contains("@@ -2,1 +2,1 @@"), "diff hunk header: {diff}");
    assert!(
        diff.contains("-line2"),
        "diff must mark the removed line: {diff}"
    );
    assert!(
        diff.contains("+LINE2X"),
        "diff must mark the added line: {diff}"
    );

    let after = std::fs::read(root.path().join("top.txt")).unwrap();
    assert_eq!(before, after, "preview_diff must not mutate the file");
    s.shutdown();
}

#[test]
fn apply_patch_applies_when_checksum_matches() {
    let root = fixture("ac20");
    let path = "top.txt";
    let current = std::fs::read_to_string(root.path().join(path)).unwrap();
    let expected = sha256_hex(current.as_bytes());
    let patch = "@@ -2,1 +2,1 @@\n-line2\n+LINE2X\n";
    let mut s = Server::start(root.path());

    let r = s.request(&rpc(
        "tools/call",
        1,
        Some(call_params(
            "apply_patch",
            vec![
                ("path", strv(path)),
                ("patch", strv(patch)),
                ("expected_sha256", strv(&expected)),
            ],
        )),
    ));
    let result = get(&r, "result");
    assert_eq!(get(result, "is_error"), &JsonValue::Bool(false));
    assert_eq!(
        get(get(result, "content"), "applied"),
        &JsonValue::Bool(true)
    );

    // Subsequent read_file shows the new content.
    let r = s.request(&rpc(
        "tools/call",
        2,
        Some(call_params("read_file", vec![("path", strv(path))])),
    ));
    assert_eq!(
        get(get(get(&r, "result"), "content"), "content").as_str(),
        Some("line1\nLINE2X\n")
    );
    assert_eq!(
        std::fs::read_to_string(root.path().join(path)).unwrap(),
        "line1\nLINE2X\n",
        "bytes on disk must be updated"
    );
    s.shutdown();
}

#[test]
fn apply_patch_refuses_on_checksum_mismatch_and_bytes_unchanged() {
    let root = fixture("ac21");
    let path = "top.txt";
    let before = std::fs::read(root.path().join(path)).unwrap();
    let wrong = sha256_hex(b"totally different content");
    let patch = "@@ -2,1 +2,1 @@\n-line2\n+LINE2X\n";
    let mut s = Server::start(root.path());

    let r = s.request(&rpc(
        "tools/call",
        1,
        Some(call_params(
            "apply_patch",
            vec![
                ("path", strv(path)),
                ("patch", strv(patch)),
                ("expected_sha256", strv(&wrong)),
            ],
        )),
    ));
    assert_eq!(get(get(&r, "result"), "is_error"), &JsonValue::Bool(true));
    assert_eq!(tool_code(&r), "CHECKSUM_MISMATCH");

    let after = std::fs::read(root.path().join(path)).unwrap();
    assert_eq!(before, after, "checksum mismatch must not write");
    s.shutdown();
}

#[test]
fn tools_list_returns_exactly_four_schema_matching_tools() {
    let root = fixture("ac22");
    let mut s = Server::start(root.path());

    let init = s.request(&rpc("initialize", 1, None));
    assert_eq!(
        get(get(&init, "result"), "serverInfo")
            .get("name")
            .and_then(JsonValue::as_str),
        Some("qa-workspace-mcp")
    );

    let r = s.request(&rpc("tools/list", 2, None));
    let tools = get(get(&r, "result"), "tools").as_array().unwrap();
    assert_eq!(tools.len(), 4, "exactly 4 tools");
    let names: Vec<&str> = tools
        .iter()
        .filter_map(|t| t.get("name").and_then(JsonValue::as_str))
        .collect();
    assert_eq!(
        names,
        vec!["list_files", "read_file", "preview_diff", "apply_patch"]
    );

    // Names, descriptions and the canonical wire `inputSchema` match the
    // embedded schema's `input_schema` exactly (H-01).
    let schema = json::parse(SCHEMA).unwrap();
    let schema_tools = schema.get("tools").and_then(JsonValue::as_array).unwrap();
    for t in tools {
        let name = t.get("name").and_then(JsonValue::as_str).unwrap();
        let sentry = schema_tools
            .iter()
            .find(|e| e.get("name").and_then(JsonValue::as_str) == Some(name))
            .unwrap_or_else(|| panic!("schema missing tool {name}"));
        assert_eq!(
            t.get("description").and_then(JsonValue::as_str),
            sentry.get("description").and_then(JsonValue::as_str),
            "{name} description must match schema"
        );
        assert_eq!(
            t.get("inputSchema"),
            sentry.get("input_schema"),
            "{name} must expose canonical inputSchema"
        );
        assert!(
            t.get("input_schema").is_none(),
            "{name} must not emit legacy input_schema on the MCP wire"
        );
    }
    s.shutdown();
}

#[test]
fn apply_patch_malformed_patch_errors_file_unchanged_server_alive() {
    let root = fixture("ac23");
    let path = "top.txt";
    let before = std::fs::read(root.path().join(path)).unwrap();
    let expected = sha256_hex(&before);
    // Truncated hunk: header declares +2 added lines but carries only -lines.
    let malformed = "@@ -1,2 +1,2 @@\n-line1\n-line2\n";
    let mut s = Server::start(root.path());

    let r = s.request(&rpc(
        "tools/call",
        1,
        Some(call_params(
            "apply_patch",
            vec![
                ("path", strv(path)),
                ("patch", strv(malformed)),
                ("expected_sha256", strv(&expected)),
            ],
        )),
    ));
    assert_eq!(get(get(&r, "result"), "is_error"), &JsonValue::Bool(true));
    assert_eq!(tool_code(&r), "MALFORMED_PATCH");

    let after = std::fs::read(root.path().join(path)).unwrap();
    assert_eq!(before, after, "malformed patch must not write");

    // Server stays alive.
    let r = s.request(&rpc(
        "tools/call",
        2,
        Some(call_params("list_files", vec![])),
    ));
    assert_eq!(get(get(&r, "result"), "is_error"), &JsonValue::Bool(false));
    s.shutdown();
}

#[test]
fn final_json_line_at_eof_without_newline_is_parsed_as_a_line() {
    let root = fixture("eof_frame");
    let s = Server::start(root.path());
    let resp = s.request_at_eof(&rpc("initialize", 7, None));
    assert!(
        resp.get("error").is_none(),
        "EOF-terminated line must not become a parse error: {resp:?}"
    );
    assert_eq!(
        get(get(&resp, "result"), "serverInfo")
            .get("name")
            .and_then(JsonValue::as_str),
        Some("qa-workspace-mcp")
    );
}

#[test]
fn oversize_line_at_eof_without_newline_is_still_oversize() {
    let root = fixture("eof_oversize");
    let s = Server::start(root.path());
    let oversized = "x".repeat(1024 * 1024 + 64);
    let resp = s.request_at_eof(&oversized);
    let error = get(&resp, "error");
    assert_eq!(
        error.get("code"),
        Some(&JsonValue::Number(qa_core_py::json::JsonNumber::Int(
            -32700
        ))),
        "over-cap EOF line must be refused as frame too large: {resp:?}"
    );
}

#[test]
fn apply_patch_line_endings_are_chosen_per_hunk() {
    let root = fixture("crlf_hunks");
    let path = "mixed.txt";
    let content = "a\r\nb\r\nc\nd\n";
    std::fs::write(root.path().join(path), content).unwrap();
    let expected = sha256_hex(content.as_bytes());
    let patch = "@@ -1,2 +1,2 @@\n a\n-b\n+B\n@@ -3,2 +3,2 @@\n c\n-d\n+D\n";
    let mut s = Server::start(root.path());

    let r = s.request(&rpc(
        "tools/call",
        1,
        Some(call_params(
            "apply_patch",
            vec![
                ("path", strv(path)),
                ("patch", strv(patch)),
                ("expected_sha256", strv(&expected)),
            ],
        )),
    ));
    assert_eq!(
        get(get(&r, "result"), "is_error"),
        &JsonValue::Bool(false),
        "mixed-ending patch must apply: {r:?}"
    );
    assert_eq!(
        std::fs::read_to_string(root.path().join(path)).unwrap(),
        "a\r\nB\r\nc\nD\n",
        "each added line must inherit the line ending of its own hunk"
    );
    s.shutdown();
}

#[test]
fn apply_patch_replaces_atomically_without_leaving_temp_files() {
    let root = fixture("atomic_write");
    let path = "top.txt";
    let current = std::fs::read_to_string(root.path().join(path)).unwrap();
    let expected = sha256_hex(current.as_bytes());
    let patch = "@@ -2,1 +2,1 @@\n-line2\n+LINE2X\n";
    let mut s = Server::start(root.path());

    let r = s.request(&rpc(
        "tools/call",
        1,
        Some(call_params(
            "apply_patch",
            vec![
                ("path", strv(path)),
                ("patch", strv(patch)),
                ("expected_sha256", strv(&expected)),
            ],
        )),
    ));
    assert_eq!(
        get(get(&r, "result"), "is_error"),
        &JsonValue::Bool(false),
        "atomic replace must succeed over an existing file: {r:?}"
    );
    assert_eq!(
        std::fs::read_to_string(root.path().join(path)).unwrap(),
        "line1\nLINE2X\n"
    );

    let mut names: Vec<String> = std::fs::read_dir(root.path())
        .unwrap()
        .map(|entry| entry.unwrap().file_name().to_string_lossy().into_owned())
        .collect();
    names.sort();
    assert_eq!(
        names,
        vec!["dir_a".to_owned(), "sub".to_owned(), "top.txt".to_owned()],
        "temp file must not survive a successful atomic replace"
    );
    s.shutdown();
}

#[cfg(unix)]
#[test]
fn unix_symlink_outside_root_is_refused() {
    use std::os::unix::fs::symlink;

    let root = fixture("symlink_escape");
    let outside = TempRoot::new("symlink_escape_out");
    std::fs::write(outside.path().join("secret.txt"), "secret\n").unwrap();
    symlink(
        outside.path().join("secret.txt"),
        root.path().join("escape.txt"),
    )
    .unwrap();
    let mut s = Server::start(root.path());

    let r = s.request(&rpc(
        "tools/call",
        1,
        Some(call_params("read_file", vec![("path", strv("escape.txt"))])),
    ));
    assert_eq!(get(get(&r, "result"), "is_error"), &JsonValue::Bool(true));
    assert_eq!(tool_code(&r), "PATH_OUTSIDE_ROOT");
    s.shutdown();
}

const FILE_CAP: usize = 1024 * 1024;

#[test]
fn read_preview_apply_refuse_file_over_size_cap_with_explicit_error() {
    let root = fixture("size_cap");
    let path = "big.txt";
    let bytes = vec![b'a'; FILE_CAP + 1];
    std::fs::write(root.path().join(path), &bytes).unwrap();
    let sha = sha256_hex(&bytes);
    let mut s = Server::start(root.path());

    let r = s.request(&rpc(
        "tools/call",
        1,
        Some(call_params("read_file", vec![("path", strv(path))])),
    ));
    assert_eq!(
        get(get(&r, "result"), "is_error"),
        &JsonValue::Bool(true),
        "oversize read_file must error: {r:?}"
    );
    assert_eq!(tool_code(&r), "FILE_TOO_LARGE");

    let r = s.request(&rpc(
        "tools/call",
        2,
        Some(call_params(
            "preview_diff",
            vec![("path", strv(path)), ("new_content", strv("small\n"))],
        )),
    ));
    assert_eq!(get(get(&r, "result"), "is_error"), &JsonValue::Bool(true));
    assert_eq!(tool_code(&r), "FILE_TOO_LARGE");

    let r = s.request(&rpc(
        "tools/call",
        3,
        Some(call_params(
            "apply_patch",
            vec![
                ("path", strv(path)),
                ("patch", strv("@@ -1,1 +1,1 @@\n-a\n+b\n")),
                ("expected_sha256", strv(&sha)),
            ],
        )),
    ));
    assert_eq!(get(get(&r, "result"), "is_error"), &JsonValue::Bool(true));
    assert_eq!(tool_code(&r), "FILE_TOO_LARGE");
    assert_eq!(
        std::fs::metadata(root.path().join(path)).unwrap().len(),
        bytes.len() as u64,
        "oversize file must be left unchanged"
    );
    s.shutdown();
}

#[test]
fn preview_diff_refuses_response_over_size_cap_with_explicit_error() {
    let root = fixture("resp_cap");
    let path = "lines.txt";
    let old_content = "a\n".repeat(500_000);
    // One long unescaped line keeps the request frame under MAX_FRAME_BYTES
    // while the diff response (removed lines + added line) exceeds 2 MiB.
    let new_content = "b".repeat(700_000);
    std::fs::write(root.path().join(path), &old_content).unwrap();
    let mut s = Server::start(root.path());

    let r = s.request(&rpc(
        "tools/call",
        1,
        Some(call_params(
            "preview_diff",
            vec![("path", strv(path)), ("new_content", strv(&new_content))],
        )),
    ));
    assert_eq!(
        get(get(&r, "result"), "is_error"),
        &JsonValue::Bool(true),
        "oversize diff response must error: {r:?}"
    );
    assert_eq!(tool_code(&r), "RESPONSE_TOO_LARGE");
    s.shutdown();
}

#[test]
fn apply_patch_removes_line_starting_with_double_dash_after_context() {
    let root = fixture("dash_removed");
    let path = "dash.txt";
    let original = "line1\n-- removed\nline3\n";
    std::fs::write(root.path().join(path), original).unwrap();
    let sha = sha256_hex(original.as_bytes());
    let mut s = Server::start(root.path());

    // The removed line's content starts with "-- ", so its unified-diff
    // rendering is "--- removed": a valid hunk body line after context.
    let patch = "@@ -1,3 +1,2 @@\n line1\n--- removed\n line3\n";
    let r = s.request(&rpc(
        "tools/call",
        1,
        Some(call_params(
            "apply_patch",
            vec![
                ("path", strv(path)),
                ("patch", strv(patch)),
                ("expected_sha256", strv(&sha)),
            ],
        )),
    ));
    assert_eq!(
        get(get(&r, "result"), "is_error"),
        &JsonValue::Bool(false),
        "valid hunk with a '--- ' removed line must apply: {r:?}"
    );
    assert_eq!(
        std::fs::read_to_string(root.path().join(path)).unwrap(),
        "line1\nline3\n"
    );
    s.shutdown();
}

#[test]
fn preview_diff_double_dash_removed_line_roundtrips_into_apply_patch() {
    let root = fixture("dash_roundtrip");
    let path = "dash.txt";
    let original = "line1\n-- old\nline3\n";
    std::fs::write(root.path().join(path), original).unwrap();
    let sha = sha256_hex(original.as_bytes());
    let mut s = Server::start(root.path());

    let r = s.request(&rpc(
        "tools/call",
        1,
        Some(call_params(
            "preview_diff",
            vec![
                ("path", strv(path)),
                ("new_content", strv("line1\n-- new\nline3\n")),
            ],
        )),
    ));
    assert_eq!(get(get(&r, "result"), "is_error"), &JsonValue::Bool(false));
    let diff = get(get(get(&r, "result"), "content"), "diff")
        .as_str()
        .expect("preview_diff content.diff")
        .to_owned();
    assert!(
        diff.contains("\n--- old\n"),
        "preview_diff must render the removed '-- old' line as '--- old': {diff}"
    );

    let r = s.request(&rpc(
        "tools/call",
        2,
        Some(call_params(
            "apply_patch",
            vec![
                ("path", strv(path)),
                ("patch", strv(&diff)),
                ("expected_sha256", strv(&sha)),
            ],
        )),
    ));
    assert_eq!(
        get(get(&r, "result"), "is_error"),
        &JsonValue::Bool(false),
        "preview_diff output must re-apply cleanly: {r:?}"
    );
    assert_eq!(
        std::fs::read_to_string(root.path().join(path)).unwrap(),
        "line1\n-- new\nline3\n"
    );
    s.shutdown();
}

#[test]
fn multi_file_patch_is_still_refused() {
    let root = fixture("multi_file");
    let path = "top.txt";
    let original = std::fs::read_to_string(root.path().join(path)).unwrap();
    let sha = sha256_hex(original.as_bytes());
    let patch = "--- a/top.txt\n+++ b/top.txt\n@@ -1,1 +1,1 @@\n-line1\n+LINE1\n--- a/other.txt\n+++ b/other.txt\n@@ -1,1 +1,1 @@\n-line2\n+LINE2\n";
    let mut s = Server::start(root.path());
    let r = s.request(&rpc(
        "tools/call",
        1,
        Some(call_params(
            "apply_patch",
            vec![
                ("path", strv(path)),
                ("patch", strv(patch)),
                ("expected_sha256", strv(&sha)),
            ],
        )),
    ));
    assert_eq!(get(get(&r, "result"), "is_error"), &JsonValue::Bool(true));
    assert_eq!(tool_code(&r), "MALFORMED_PATCH");
    assert_eq!(
        std::fs::read_to_string(root.path().join(path)).unwrap(),
        original
    );
    s.shutdown();
}

#[cfg(debug_assertions)]
#[test]
fn write_atomic_race_seam_returns_checksum_mismatch_without_overwrite() {
    // F-104 AC-11 / OD-6: with QA_WORKSPACE_TEST_RACE_WRITE armed, the simulated
    // concurrent writer lands between the temp write and the re-check, so the
    // patch must fail CHECKSUM_MISMATCH, keep the concurrent writer's bytes,
    // and leave no temp file behind.
    let root = fixture("race_seam");
    let path = "top.txt";
    let original = std::fs::read_to_string(root.path().join(path)).unwrap();
    let sha = sha256_hex(original.as_bytes());
    let concurrent = "line1\nCONCURRENT-WRITER\n";
    let patch = "@@ -1,2 +1,2 @@\n line1\n-line2\n+LINE2X\n";
    let mut s = Server::start_with_race(root.path(), Some(concurrent));

    let r = s.request(&rpc(
        "tools/call",
        1,
        Some(call_params(
            "apply_patch",
            vec![
                ("path", strv(path)),
                ("patch", strv(patch)),
                ("expected_sha256", strv(&sha)),
            ],
        )),
    ));
    assert_eq!(get(get(&r, "result"), "is_error"), &JsonValue::Bool(true));
    assert_eq!(tool_code(&r), "CHECKSUM_MISMATCH");
    assert_eq!(
        std::fs::read_to_string(root.path().join(path)).unwrap(),
        concurrent,
        "target must keep the concurrent writer's bytes"
    );
    let mut names: Vec<String> = std::fs::read_dir(root.path())
        .unwrap()
        .map(|entry| entry.unwrap().file_name().to_string_lossy().into_owned())
        .collect();
    names.sort();
    assert_eq!(names, vec!["dir_a", "sub", "top.txt"], "no temp file left");
    s.shutdown();
}
