//! F-029 oracle — the 7-tool contract and the additive `snapshot` tool
//! (module M-008). Each case spawns the real `qa-runner-mcp` binary and speaks
//! newline-framed JSON-RPC 2.0 over stdio.
//!
//! Pinned here:
//! 1. `tools/list` publishes the three tools this server implements, in schema
//!    order, `snapshot` last — read straight from `ipc.schema.json`; the four
//!    workspace tools stay with `qa-workspace-mcp`;
//! 2. `snapshot` without `url` is `-32602` invalid params (schema-driven);
//! 3. no configured backend is a typed tool error (`is_error: true`) and the
//!    server stays alive — never a panic, never a network fetch;
//! 4. `QA_SNAPSHOT_BACKEND=fixture` answers a deterministic content dict
//!    `{nodes, meta}` capped at 150 nodes.
//! 5. a fixture reachable only through a symlink that resolves outside
//!    `QA_SNAPSHOT_ROOT` is refused as well (F-029 AC-5, "kể cả qua symlink").

use qa_core_py::json::{self, JsonNumber, JsonValue};
use std::io::{BufRead, BufReader, Write};
use std::path::{Path, PathBuf};
use std::process::{Child, ChildStdin, Command, Stdio};
use std::sync::atomic::{AtomicUsize, Ordering};
use std::sync::mpsc;
use std::time::{Duration, Instant, SystemTime, UNIX_EPOCH};

const SCHEMA_PATH: &str = concat!(
    env!("CARGO_MANIFEST_DIR"),
    "/../qa-core-py/contracts/ipc.schema.json"
);

const EXPECTED_TOOLS: [&str; 3] = ["run_tests", "collect_evidence", "snapshot"];

static COUNTER: AtomicUsize = AtomicUsize::new(0);

fn bin() -> String {
    std::env::var("CARGO_BIN_EXE_qa-runner-mcp")
        .expect("CARGO_BIN_EXE_qa-runner-mcp must be set by cargo test")
}

fn temp_root(tag: &str) -> PathBuf {
    let nanos = SystemTime::now()
        .duration_since(UNIX_EPOCH)
        .unwrap()
        .subsec_nanos();
    let dir = std::env::temp_dir().join(format!(
        "qa_m008_f029_{tag}_{}_{}",
        std::process::id(),
        nanos + COUNTER.fetch_add(1, Ordering::SeqCst) as u32
    ));
    std::fs::create_dir_all(&dir).unwrap();
    dir
}

struct TempRoot(PathBuf);
impl TempRoot {
    fn new(tag: &str) -> TempRoot {
        TempRoot(temp_root(tag))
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

struct Server {
    child: Child,
    stdin: ChildStdin,
    rx: mpsc::Receiver<Option<String>>,
    stderr_log: PathBuf,
}

impl Server {
    /// Start the server with a scratch workspace; `extra_env` is applied last.
    fn start(root: &Path, extra_env: &[(&str, &Path)]) -> Server {
        let workspace = root.join("workspace");
        let evidence = root.join("evidence");
        std::fs::create_dir_all(&workspace).unwrap();
        std::fs::create_dir_all(&evidence).unwrap();
        let log_path = root.join("server.stderr.log");
        let log_file = std::fs::File::create(&log_path).unwrap();
        let mut cmd = Command::new(bin());
        cmd.stdin(Stdio::piped())
            .stdout(Stdio::piped())
            .stderr(Stdio::from(log_file));
        cmd.env("AI_QA_EVIDENCE_ROOT", &evidence);
        cmd.env("QA_WORKSPACE_ROOT", &workspace);
        for (key, value) in extra_env {
            cmd.env(key, value);
        }
        let mut child = cmd.spawn().expect("qa-runner-mcp must start");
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
                        let framed = line.trim_end_matches(['\r', '\n']).to_owned();
                        if tx.send(Some(framed)).is_err() {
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
            .recv_timeout(Duration::from_secs(60))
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
}

fn rpc(method: &str, id: i64, params: Option<JsonValue>) -> String {
    let mut entries = vec![
        ("jsonrpc".to_owned(), JsonValue::String("2.0".to_owned())),
        ("id".to_owned(), JsonValue::Number(JsonNumber::Int(id))),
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

fn get<'a>(value: &'a JsonValue, key: &str) -> &'a JsonValue {
    value
        .get(key)
        .unwrap_or_else(|| panic!("response missing {key}: {value:?}"))
}

fn as_str(value: &JsonValue) -> &str {
    value
        .as_str()
        .unwrap_or_else(|| panic!("not a string: {value:?}"))
}

fn as_bool(value: &JsonValue) -> bool {
    match value {
        JsonValue::Bool(flag) => *flag,
        other => panic!("not a bool: {other:?}"),
    }
}

fn as_int(value: &JsonValue) -> i64 {
    match value {
        JsonValue::Number(JsonNumber::Int(number)) => *number,
        other => panic!("not an int: {other:?}"),
    }
}

fn schema_tool_names() -> Vec<String> {
    let text = std::fs::read_to_string(SCHEMA_PATH).expect("schema file must exist");
    let parsed = json::parse(&text).expect("schema must parse");
    get(&parsed, "tools")
        .as_array()
        .expect("schema.tools")
        .iter()
        .map(|tool| as_str(get(tool, "name")).to_owned())
        .collect()
}

fn initialize(server: &mut Server) {
    let response = server.request(&rpc("initialize", 1, None));
    assert!(get(&response, "result").get("serverInfo").is_some());
}

#[test]
fn tools_list_returns_runner_tools_in_schema_order() {
    let root = TempRoot::new("tools_list");
    let mut server = Server::start(root.path(), &[]);
    initialize(&mut server);

    let response = server.request(&rpc("tools/list", 2, None));
    let tools = get(get(&response, "result"), "tools")
        .as_array()
        .expect("result.tools")
        .to_vec();
    let names: Vec<String> = tools
        .iter()
        .map(|t| as_str(get(t, "name")).to_owned())
        .collect();

    let expected: Vec<String> = EXPECTED_TOOLS.iter().map(|name| name.to_string()).collect();
    assert_eq!(
        names, expected,
        "tools/list must publish the runner's 3 tools"
    );
    let schema_order: Vec<String> = schema_tool_names()
        .into_iter()
        .filter(|name| EXPECTED_TOOLS.contains(&name.as_str()))
        .collect();
    assert_eq!(names, schema_order, "order must match ipc.schema.json");
    assert_eq!(names.last().map(String::as_str), Some("snapshot"));

    let snapshot = tools
        .iter()
        .find(|tool| as_str(get(tool, "name")) == "snapshot")
        .expect("snapshot entry");
    // H-01: the canonical MCP wire key is `inputSchema`; the schema-internal
    // `input_schema` key must not appear on tools/list responses.
    let required = get(get(snapshot, "inputSchema"), "required")
        .as_array()
        .expect("snapshot.inputSchema.required");
    assert_eq!(
        required.iter().map(as_str).collect::<Vec<_>>(),
        vec!["url"],
        "snapshot requires url (include_iframes stays optional)"
    );
    assert!(
        snapshot.get("input_schema").is_none(),
        "tools/list must not emit legacy input_schema: {snapshot:?}"
    );
    assert!(
        as_str(get(snapshot, "description"))
            .to_lowercase()
            .contains("accessibility"),
        "the description states it returns a reduced accessibility tree"
    );
    server.shutdown();
}

#[test]
fn snapshot_without_url_is_invalid_params() {
    let root = TempRoot::new("no_url");
    let mut server = Server::start(root.path(), &[]);
    initialize(&mut server);

    let response = server.request(&rpc("tools/call", 2, Some(call_params("snapshot", vec![]))));
    let code = match get(&response, "error") {
        JsonValue::Object(_) => as_int(get(get(&response, "error"), "code")),
        other => panic!("expected a JSON-RPC error, got {other:?}"),
    };
    assert_eq!(code, -32602, "a missing required param is a params error");

    // The server survived it.
    let health = server.request(&rpc("initialize", 3, None));
    assert!(get(&health, "result").get("serverInfo").is_some());
    server.shutdown();
}

#[test]
fn snapshot_without_a_backend_is_a_typed_tool_error() {
    let root = TempRoot::new("no_backend");
    let mut server = Server::start(root.path(), &[]);
    initialize(&mut server);

    let response = server.request(&rpc(
        "tools/call",
        2,
        Some(call_params(
            "snapshot",
            vec![("url", JsonValue::String("https://example.test".to_owned()))],
        )),
    ));
    let result = get(&response, "result");
    assert!(
        as_bool(get(result, "is_error")),
        "an unconfigured backend is a tool error, not a success"
    );
    assert!(as_str(get(get(result, "content"), "error"))
        .to_lowercase()
        .contains("not configured"));

    let health = server.request(&rpc("initialize", 3, None));
    assert!(get(&health, "result").get("serverInfo").is_some());
    server.shutdown();
}

#[test]
fn snapshot_fixture_backend_returns_a_capped_content_dict() {
    let root = TempRoot::new("fixture");
    let fixture = root.path().join("a11y.json");
    let nodes: Vec<String> = (0..200)
        .map(|i| format!("{{\"role\":\"button\",\"name\":\"btn-{i}\"}}"))
        .collect();
    std::fs::write(
        &fixture,
        format!(
            "{{\"nodes\":[{}],\"meta\":{{\"page\":\"login\"}}}}",
            nodes.join(",")
        ),
    )
    .unwrap();

    let mut server = Server::start(
        root.path(),
        &[
            ("QA_SNAPSHOT_BACKEND", Path::new("fixture")),
            ("QA_SNAPSHOT_ROOT", root.path()),
            ("QA_SNAPSHOT_FIXTURE", fixture.as_path()),
        ],
    );
    initialize(&mut server);

    let response = server.request(&rpc(
        "tools/call",
        2,
        Some(call_params(
            "snapshot",
            vec![
                (
                    "url",
                    JsonValue::String("https://example.test/login".to_owned()),
                ),
                ("include_iframes", JsonValue::Bool(true)),
            ],
        )),
    ));
    let result = get(&response, "result");
    assert!(!as_bool(get(result, "is_error")));
    let content = get(result, "content");
    let returned = get(content, "nodes").as_array().expect("content.nodes");
    assert_eq!(
        returned.len(),
        150,
        "the fixture's 200 nodes are capped at 150"
    );
    let meta = get(content, "meta");
    assert_eq!(as_str(get(meta, "url")), "https://example.test/login");
    assert!(as_bool(get(meta, "include_iframes")));
    assert_eq!(as_int(get(meta, "node_count")), 150);
    assert_eq!(as_int(get(meta, "total_nodes")), 200);
    assert!(as_bool(get(meta, "truncated")));
    assert_eq!(as_str(get(get(meta, "fixture_meta"), "page")), "login");

    // Deterministic: the same call yields the same content dict.
    let again = server.request(&rpc(
        "tools/call",
        3,
        Some(call_params(
            "snapshot",
            vec![(
                "url",
                JsonValue::String("https://example.test/login".to_owned()),
            )],
        )),
    ));
    let first_nodes = get(content, "nodes").as_array().unwrap();
    let second_nodes = get(get(&again, "result"), "content")
        .get("nodes")
        .and_then(JsonValue::as_array)
        .expect("second content.nodes");
    assert_eq!(first_nodes, second_nodes);
    server.shutdown();
}

#[test]
fn snapshot_fixture_outside_its_root_is_refused() {
    let root = TempRoot::new("fixture_escape");
    let outside = TempRoot::new("fixture_outside");
    let fixture = outside.path().join("a11y.json");
    std::fs::write(&fixture, "{\"nodes\":[],\"meta\":{}}").unwrap();

    let mut server = Server::start(
        root.path(),
        &[
            ("QA_SNAPSHOT_BACKEND", Path::new("fixture")),
            ("QA_SNAPSHOT_ROOT", root.path()),
            ("QA_SNAPSHOT_FIXTURE", fixture.as_path()),
        ],
    );
    initialize(&mut server);

    let response = server.request(&rpc(
        "tools/call",
        2,
        Some(call_params(
            "snapshot",
            vec![("url", JsonValue::String("https://example.test".to_owned()))],
        )),
    ));
    let result = get(&response, "result");
    assert!(
        as_bool(get(result, "is_error")),
        "a fixture outside QA_SNAPSHOT_ROOT must be a typed tool error"
    );
    assert!(as_str(get(get(result, "content"), "error")).contains("outside"));

    // The refusal is not fatal: the server still answers.
    let health = server.request(&rpc("initialize", 3, None));
    assert!(get(&health, "result").get("serverInfo").is_some());
    server.shutdown();
}

#[test]
fn multibyte_utf8_request_is_preserved_and_not_mangled_by_framing() {
    let root = TempRoot::new("utf8_frame");
    let fixture = root.path().join("a11y.json");
    std::fs::write(&fixture, "{\"nodes\":[],\"meta\":{}}").unwrap();
    let mut server = Server::start(
        root.path(),
        &[
            ("QA_SNAPSHOT_BACKEND", Path::new("fixture")),
            ("QA_SNAPSHOT_ROOT", root.path()),
            ("QA_SNAPSHOT_FIXTURE", fixture.as_path()),
        ],
    );
    initialize(&mut server);
    let url = "https://example.test/đường-dẫn?q=tiếng-việt";
    let response = server.request(&rpc(
        "tools/call",
        2,
        Some(call_params(
            "snapshot",
            vec![("url", JsonValue::String(url.to_owned()))],
        )),
    ));
    let result = get(&response, "result");
    assert!(!as_bool(get(result, "is_error")));
    let meta = get(get(result, "content"), "meta");
    assert_eq!(
        as_str(get(meta, "url")),
        url,
        "read_frame must decode UTF-8 bytes without Latin-1 corruption"
    );
    server.shutdown();
}

/// A file symlink. On Windows this needs SeCreateSymbolicLinkPrivilege
/// (Developer Mode or an elevated shell); the test below treats a creation
/// failure as a hard error so the case can never silently vanish.
#[cfg(windows)]
fn make_file_symlink(target: &Path, link: &Path) -> std::io::Result<()> {
    std::os::windows::fs::symlink_file(target, link)
}

#[cfg(unix)]
fn make_file_symlink(target: &Path, link: &Path) -> std::io::Result<()> {
    std::os::unix::fs::symlink(target, link)
}

/// F-029 AC-5, symlink clause: the link LIVES inside `QA_SNAPSHOT_ROOT` and
/// RESOLVES to a file outside it. The confinement canonicalizes both sides
/// (symlinks resolved) and prefix-checks, so the target must be refused.
#[test]
fn snapshot_fixture_through_a_symlink_out_of_the_root_is_refused() {
    let root = TempRoot::new("fixture_symlink_root");
    let outside = TempRoot::new("fixture_symlink_outside");
    let fixture = outside.path().join("a11y.json");
    std::fs::write(&fixture, "{\"nodes\":[],\"meta\":{}}").unwrap();

    // The indirection LIVES inside QA_SNAPSHOT_ROOT and RESOLVES to a file
    // outside it. Preferred form: a real file symlink (the AC's literal
    // "kể cả qua symlink"). Windows without SeCreateSymbolicLinkPrivilege
    // answers ERROR_PRIVILEGE_NOT_HELD (1314); a directory junction is the same
    // NTFS reparse-point escape, needs no privilege, and drives the identical
    // canonicalize-then-prefix-check path, so the clause keeps a live oracle on
    // both kinds of host instead of disappearing into a skip.
    let link = root.path().join("escape.json");
    let (fixture_path, form) = match make_file_symlink(&fixture, &link) {
        Ok(()) => (link.clone(), "file symlink"),
        Err(e) => {
            assert_eq!(
                e.raw_os_error(),
                Some(1314),
                "unexpected symlink failure (not a missing privilege): {e}"
            );
            let junction = root.path().join("escape_dir");
            let out = std::process::Command::new("cmd")
                .args(["/C", "mklink", "/J"])
                .arg(&junction)
                .arg(outside.path())
                .output()
                .expect("spawn mklink /J");
            assert!(
                out.status.success(),
                "mklink /J failed: {}",
                String::from_utf8_lossy(&out.stderr)
            );
            (junction.join("a11y.json"), "directory junction")
        }
    };

    let mut server = Server::start(
        root.path(),
        &[
            ("QA_SNAPSHOT_BACKEND", Path::new("fixture")),
            ("QA_SNAPSHOT_ROOT", root.path()),
            ("QA_SNAPSHOT_FIXTURE", fixture_path.as_path()),
        ],
    );
    initialize(&mut server);

    let response = server.request(&rpc(
        "tools/call",
        2,
        Some(call_params(
            "snapshot",
            vec![("url", JsonValue::String("https://example.test".to_owned()))],
        )),
    ));
    let result = get(&response, "result");
    assert!(
        as_bool(get(result, "is_error")),
        "a fixture reachable only through a {form} out of QA_SNAPSHOT_ROOT \
         must be a typed tool error"
    );
    let message = as_str(get(get(result, "content"), "error"));
    assert!(
        message.contains("outside"),
        "the refusal must name the containment failure, got {message:?}"
    );

    // The refusal is not fatal: the server still answers.
    let health = server.request(&rpc("initialize", 3, None));
    assert!(get(&health, "result").get("serverInfo").is_some());
    server.shutdown();
}
