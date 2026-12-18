//! AC-7 / AC-9..AC-16 — qa-runner-mcp tools contract over stdio JSON-RPC
//! (QA-owned acceptance cases, wave 2). Each test spawns the real binary,
//! frames one request per line, and pins the wire contract from the dev
//! summary + contracts/ipc.schema.json.

use std::io::{BufRead, BufReader, Write};
use std::path::{Path, PathBuf};
use std::process::{Child, ChildStdin, Command, Stdio};
use std::sync::atomic::{AtomicUsize, Ordering};
use std::sync::mpsc;
use std::time::{Duration, Instant, SystemTime, UNIX_EPOCH};

use qa_core_py::json::{self, JsonNumber, JsonValue};

fn bin() -> String {
    match std::env::var("CARGO_BIN_EXE_qa-runner-mcp") {
        Ok(path) => path,
        Err(_) => {
            let mut names: Vec<String> = std::env::vars()
                .filter(|(k, _)| k.contains("BIN_EXE"))
                .map(|(k, _)| k)
                .collect();
            names.sort();
            panic!("qa-runner-mcp bin path not found; CARGO_BIN_EXE vars present: {names:?}")
        }
    }
}
const SCHEMA_PATH: &str = concat!(
    env!("CARGO_MANIFEST_DIR"),
    "/../qa-core-py/contracts/ipc.schema.json"
);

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

/// Removes its directory tree on drop (best-effort).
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

struct Server {
    child: Child,
    stdin: ChildStdin,
    rx: mpsc::Receiver<Option<String>>,
    stderr_log: PathBuf,
}

impl Server {
    fn start(evidence_root: &Path, workspace_root: &Path) -> Server {
        let log_path = workspace_root.join("server.stderr.log");
        let log_file = std::fs::File::create(&log_path).unwrap();
        let mut cmd = Command::new(bin());
        cmd.stdin(Stdio::piped())
            .stdout(Stdio::piped())
            .stderr(Stdio::from(log_file));
        cmd.env("AI_QA_EVIDENCE_ROOT", evidence_root);
        cmd.env("QA_WORKSPACE_ROOT", workspace_root);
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

fn strv(s: &str) -> JsonValue {
    JsonValue::String(s.to_owned())
}

fn get<'a>(v: &'a JsonValue, k: &str) -> &'a JsonValue {
    v.get(k)
        .unwrap_or_else(|| panic!("response missing {k}: {v:?}"))
}

fn err_code(v: &JsonValue) -> i64 {
    let code = v
        .get("error")
        .and_then(|e| e.get("code"))
        .unwrap_or_else(|| panic!("expected error response, got {v:?}"));
    match code {
        JsonValue::Number(JsonNumber::Int(i)) => *i,
        _ => panic!("non-integer error code {code:?}"),
    }
}

fn load_schema() -> JsonValue {
    let text = std::fs::read_to_string(SCHEMA_PATH).expect("schema file must exist");
    json::parse(&text).expect("schema must parse")
}

/// The runner's 3 tools from the schema, as (name, description, input_schema).
fn runner_tools(schema: &JsonValue) -> Vec<(String, String, JsonValue)> {
    let tools = schema
        .get("tools")
        .and_then(JsonValue::as_array)
        .expect("schema.tools");
    tools
        .iter()
        .filter(|t| {
            matches!(
                t.get("name").and_then(JsonValue::as_str),
                Some("run_tests") | Some("collect_evidence") | Some("snapshot")
            )
        })
        .map(|t| {
            (
                t.get("name")
                    .and_then(JsonValue::as_str)
                    .unwrap()
                    .to_owned(),
                t.get("description")
                    .and_then(JsonValue::as_str)
                    .unwrap()
                    .to_owned(),
                t.get("input_schema").cloned().unwrap(),
            )
        })
        .collect()
}

fn write_batch(root: &Path, name: &str, body: &str) -> PathBuf {
    let path = root.join(name);
    std::fs::write(&path, body).unwrap();
    path
}

fn cmd_args(batch: &Path) -> JsonValue {
    JsonValue::Array(vec![strv("/c"), strv(&batch.display().to_string())])
}

fn ok_command() -> (String, Vec<JsonValue>) {
    if cfg!(windows) {
        ("cmd".to_owned(), vec![strv("/C"), strv("echo ok")])
    } else {
        ("sh".to_owned(), vec![strv("-c"), strv("echo ok")])
    }
}

fn serve_raw(response: Vec<u8>) -> (u16, std::sync::Arc<std::sync::Mutex<String>>) {
    let listener = std::net::TcpListener::bind("127.0.0.1:0").expect("bind loopback");
    let port = listener.local_addr().unwrap().port();
    let captured = std::sync::Arc::new(std::sync::Mutex::new(String::new()));
    let sink = std::sync::Arc::clone(&captured);
    std::thread::spawn(move || {
        if let Ok((mut stream, _)) = listener.accept() {
            let _ = stream.set_read_timeout(Some(Duration::from_secs(5)));
            let mut request = Vec::new();
            let mut chunk = [0u8; 4096];
            loop {
                match std::io::Read::read(&mut stream, &mut chunk) {
                    Ok(0) | Err(_) => break,
                    Ok(n) => {
                        request.extend_from_slice(&chunk[..n]);
                        if request.windows(4).any(|window| window == b"\r\n\r\n") {
                            break;
                        }
                    }
                }
            }
            *sink.lock().unwrap() = String::from_utf8_lossy(&request).into_owned();
            let _ = stream.write_all(&response);
            let _ = stream.flush();
        }
    });
    (port, captured)
}

fn http_response(body: &str) -> Vec<u8> {
    format!(
        "HTTP/1.1 200 OK\r\nContent-Type: application/json\r\nContent-Length: {}\r\nConnection: close\r\n\r\n{}",
        body.len(),
        body
    )
    .into_bytes()
}

fn json_pointer(pointer: &str, equals: JsonValue) -> JsonValue {
    JsonValue::Object(vec![
        ("pointer".to_owned(), JsonValue::String(pointer.to_owned())),
        ("equals".to_owned(), equals),
    ])
}

fn http_check_spec(
    index: i64,
    url: &str,
    expected_status: i64,
    pointers: Vec<JsonValue>,
) -> JsonValue {
    let mut fields = vec![
        (
            "index".to_owned(),
            JsonValue::Number(JsonNumber::Int(index)),
        ),
        (
            "kind".to_owned(),
            JsonValue::String("http_response".to_owned()),
        ),
        ("url".to_owned(), JsonValue::String(url.to_owned())),
        ("method".to_owned(), JsonValue::String("GET".to_owned())),
        (
            "expected_status".to_owned(),
            JsonValue::Number(JsonNumber::Int(expected_status)),
        ),
    ];
    if !pointers.is_empty() {
        fields.push(("json_pointers".to_owned(), JsonValue::Array(pointers)));
    }
    JsonValue::Object(fields)
}

fn run_tests_with_checks(checks: Vec<JsonValue>) -> JsonValue {
    let root = TempRoot::new("checks");
    let ev = root.path().join("evidence");
    let mut s = Server::start(&ev, root.path());
    let (command, args) = ok_command();
    let params = call_params(
        "run_tests",
        vec![
            ("command", strv(&command)),
            ("args", JsonValue::Array(args)),
            ("timeout_sec", JsonValue::Number(JsonNumber::Int(30))),
            ("checks", JsonValue::Array(checks)),
        ],
    );
    let resp = s.request(&rpc("tools/call", 1, Some(params)));
    s.shutdown();
    resp
}

fn check_status(result: &JsonValue) -> &str {
    result
        .get("status")
        .and_then(JsonValue::as_str)
        .unwrap_or_else(|| panic!("check result has no status: {result:?}"))
}

#[test]
fn tools_list_names_and_descriptions_match_schema() {
    let root = TempRoot::new("ac7");
    let ev = root.path().join("evidence");
    let mut s = Server::start(&ev, root.path());
    let resp = s.request(&rpc("tools/list", 1, None));
    let tools = get(&resp, "result")
        .get("tools")
        .and_then(JsonValue::as_array)
        .expect("tools array");
    let expected = runner_tools(&load_schema());
    assert_eq!(tools.len(), 3, "runner must expose exactly 3 tools");
    let mut names: Vec<String> = Vec::new();
    for t in tools {
        let name = t.get("name").and_then(JsonValue::as_str).expect("name");
        names.push(name.to_owned());
        let entry = expected
            .iter()
            .find(|e| e.0 == name)
            .unwrap_or_else(|| panic!("tool {name} is not a contract runner tool"));
        assert_eq!(
            t.get("description").and_then(JsonValue::as_str),
            Some(entry.1.as_str()),
            "description of {name} must match schema"
        );
        // H-01: canonical MCP wire field is `inputSchema`; the internal
        // `input_schema` key from ipc.schema.json must not leak to the wire.
        assert_eq!(
            t.get("inputSchema"),
            Some(&entry.2),
            "inputSchema of {name} must match schema"
        );
        assert!(
            t.get("input_schema").is_none(),
            "tools/list must not emit legacy input_schema for {name}: {t:?}"
        );
    }
    names.sort();
    assert_eq!(
        names,
        vec![
            "collect_evidence".to_owned(),
            "run_tests".to_owned(),
            "snapshot".to_owned()
        ]
    );
    s.shutdown();
}

#[test]
fn initialize_and_tools_list_match_schema() {
    let root = TempRoot::new("ac9");
    let ev = root.path().join("evidence");
    let mut s = Server::start(&ev, root.path());

    let init = s.request(&rpc("initialize", 1, None));
    assert_eq!(get(&init, "jsonrpc").as_str(), Some("2.0"));
    assert_eq!(get(&init, "id"), &JsonValue::Number(JsonNumber::Int(1)));
    let info = get(&init, "result").get("serverInfo").expect("serverInfo");
    assert_eq!(
        info.get("name").and_then(JsonValue::as_str),
        Some("qa-runner-mcp")
    );
    assert_eq!(
        info.get("version").and_then(JsonValue::as_str),
        Some("0.1.0")
    );

    let resp = s.request(&rpc("tools/list", 2, None));
    let tools = get(&resp, "result")
        .get("tools")
        .and_then(JsonValue::as_array)
        .unwrap();
    assert_eq!(
        tools.len(),
        3,
        "exactly 3 tools (run_tests, collect_evidence, snapshot) — not the 6-tool dispatch note"
    );
    let mut names: Vec<&str> = tools
        .iter()
        .filter_map(|t| t.get("name").and_then(JsonValue::as_str))
        .collect();
    names.sort();
    assert_eq!(names, vec!["collect_evidence", "run_tests", "snapshot"]);
    s.shutdown();
}

#[test]
fn unknown_method_and_unknown_tool_return_32601_and_server_stays_alive() {
    let root = TempRoot::new("ac10");
    let ev = root.path().join("evidence");
    let mut s = Server::start(&ev, root.path());

    let r1 = s.request(&rpc("frobnicate", 1, None));
    assert_eq!(err_code(&r1), -32601, "unknown method must be -32601");

    let r2 = s.request(&rpc(
        "tools/call",
        2,
        Some(call_params("no_such_tool", vec![])),
    ));
    assert_eq!(err_code(&r2), -32601, "unknown tool must be -32601");

    // Server stays alive after both errors.
    let r3 = s.request(&rpc("initialize", 3, None));
    assert!(get(&r3, "result").get("serverInfo").is_some());
    s.shutdown();
}

#[test]
fn run_tests_invalid_params_return_32602_and_server_stays_alive() {
    let root = TempRoot::new("ac11");
    let ev = root.path().join("evidence");
    let mut s = Server::start(&ev, root.path());

    // Missing required command → -32602 (schema required set, TM-6).
    let r1 = s.request(&rpc(
        "tools/call",
        1,
        Some(call_params(
            "run_tests",
            vec![("timeout_sec", JsonValue::Number(JsonNumber::Int(5)))],
        )),
    ));
    assert_eq!(err_code(&r1), -32602, "missing command must be -32602");

    // Non-integer timeout_sec (float) → -32602.
    let r2 = s.request(&rpc(
        "tools/call",
        2,
        Some(call_params(
            "run_tests",
            vec![
                ("command", strv("cmd")),
                ("timeout_sec", JsonValue::Number(JsonNumber::Float(1.5))),
            ],
        )),
    ));
    assert_eq!(err_code(&r2), -32602, "float timeout_sec must be -32602");

    // timeout_sec as string → -32602.
    let r3 = s.request(&rpc(
        "tools/call",
        3,
        Some(call_params(
            "run_tests",
            vec![("command", strv("cmd")), ("timeout_sec", strv("5"))],
        )),
    ));
    assert_eq!(err_code(&r3), -32602, "string timeout_sec must be -32602");

    // Server stays alive.
    let r4 = s.request(&rpc("initialize", 4, None));
    assert!(get(&r4, "result").get("serverInfo").is_some());
    s.shutdown();
}

#[test]
fn run_tests_reports_exit_code_counts_tails_and_evidence_dir() {
    let root = TempRoot::new("ac12");
    let ev = root.path().join("evidence");
    let batch = write_batch(
        root.path(),
        "ac12.bat",
        "@echo off\r\necho 3 passed, 1 failed\r\nexit /b 1\r\n",
    );
    let mut s = Server::start(&ev, root.path());

    let args = call_params(
        "run_tests",
        vec![
            ("command", strv("cmd")),
            ("args", cmd_args(&batch)),
            ("cwd", strv(&root.path().display().to_string())),
            ("timeout_sec", JsonValue::Number(JsonNumber::Int(30))),
            ("run_id", strv("ac12run")),
        ],
    );
    let resp = s.request(&rpc("tools/call", 1, Some(args)));
    let result = get(&resp, "result");
    assert_eq!(get(result, "is_error"), &JsonValue::Bool(false));
    let content = get(result, "content");
    assert_eq!(get(content, "timed_out"), &JsonValue::Bool(false));
    assert_eq!(
        get(content, "exit_code"),
        &JsonValue::Number(JsonNumber::Int(1))
    );
    assert_eq!(
        get(content, "passed"),
        &JsonValue::Number(JsonNumber::Int(3))
    );
    assert_eq!(
        get(content, "failed"),
        &JsonValue::Number(JsonNumber::Int(1))
    );
    let stdout_tail = get(content, "stdout_tail").as_str().expect("stdout_tail");
    assert!(
        stdout_tail.contains("3 passed, 1 failed"),
        "stdout_tail must carry the raw tail: {stdout_tail:?}"
    );

    let evidence_dir = get(content, "evidence_dir").as_str().expect("evidence_dir");
    let ed = Path::new(evidence_dir);
    assert!(
        ed.exists() && ed.is_dir(),
        "evidence_dir must exist on disk: {evidence_dir}"
    );
    assert!(
        ed.starts_with(ev.canonicalize().unwrap()),
        "evidence_dir must sit under the evidence root: {evidence_dir}"
    );
    assert!(
        ed.join("stdout.log").exists(),
        "stdout.log must be captured"
    );
    assert!(
        ed.join("stderr.log").exists(),
        "stderr.log must be captured"
    );
    s.shutdown();
}

#[test]
fn run_tests_timeout_kills_process_tree_with_zero_orphans() {
    let root = TempRoot::new("ac13");
    let ev = root.path().join("evidence");
    // Direct child = cmd running this batch; it blocks on a python grandchild
    // whose command line embeds a unique marker, so an orphan of EITHER the
    // cmd or the python survives is detectable after the tree kill.
    let marker = format!("ac13m{}", unique());
    let batch = write_batch(
        root.path(),
        &format!("child_{marker}.bat"),
        &format!(
            "@echo off\r\npython -c \"import time; {marker}_placeholder = 0; time.sleep(300)\"\r\n"
        ),
    );
    let mut s = Server::start(&ev, root.path());

    let args = call_params(
        "run_tests",
        vec![
            ("command", strv("cmd")),
            ("args", cmd_args(&batch)),
            ("timeout_sec", JsonValue::Number(JsonNumber::Int(2))),
        ],
    );
    let resp = s.request(&rpc("tools/call", 1, Some(args)));
    let content = get(get(&resp, "result"), "content");
    assert_eq!(
        get(content, "timed_out"),
        &JsonValue::Bool(true),
        "must report timeout: {resp:?}"
    );
    assert!(
        content.get("exit_code").is_none(),
        "timeout must omit exit_code"
    );
    let duration_ms = match get(content, "duration_ms") {
        JsonValue::Number(JsonNumber::Int(d)) => *d,
        other => panic!("duration_ms missing/not int: {other:?}"),
    };
    assert!(
        duration_ms >= 2000,
        "duration_ms {duration_ms} must be >= 2000"
    );

    // Zero-orphan probe: no live process names the marker.
    let orphans = orphan_pids(&marker);
    assert!(
        orphans.is_empty(),
        "orphaned processes survived the tree kill: {orphans:?}"
    );
    s.shutdown();
}

fn orphan_pids(marker: &str) -> Vec<String> {
    let script = format!(
        "(Get-CimInstance Win32_Process | Where-Object {{ $_.ProcessId -ne $PID -and $_.CommandLine -like '*{marker}*' }} | ForEach-Object {{ $_.ProcessId.ToString() + '|' + $_.Name }})"
    );
    let out = Command::new("powershell")
        .args(["-NoProfile", "-Command", &script])
        .output()
        .expect("powershell must run");
    String::from_utf8_lossy(&out.stdout)
        .lines()
        .map(|l| l.trim().to_owned())
        .filter(|l| !l.is_empty())
        .collect()
}

#[test]
fn collect_evidence_returns_artifact_paths_and_errors_on_unknown_run_id() {
    let root = TempRoot::new("ac14");
    let ev = root.path().join("evidence");
    let batch = write_batch(root.path(), "ok.bat", "@echo off\r\necho done\r\n");
    let mut s = Server::start(&ev, root.path());

    // Produce a run with a known run_id.
    let args = call_params(
        "run_tests",
        vec![
            ("command", strv("cmd")),
            ("args", cmd_args(&batch)),
            ("timeout_sec", JsonValue::Number(JsonNumber::Int(10))),
            ("run_id", strv("ac14run")),
        ],
    );
    let _ = s.request(&rpc("tools/call", 1, Some(args)));

    let resp = s.request(&rpc(
        "tools/call",
        2,
        Some(call_params(
            "collect_evidence",
            vec![("run_id", strv("ac14run"))],
        )),
    ));
    let result = get(&resp, "result");
    assert_eq!(get(result, "is_error"), &JsonValue::Bool(false));
    let content = get(result, "content");
    assert_eq!(get(content, "run_id").as_str(), Some("ac14run"));
    let paths = get(content, "artifact_paths")
        .as_array()
        .expect("artifact_paths");
    assert!(!paths.is_empty(), "must list captured artifacts");
    let ev_canon = ev.canonicalize().unwrap();
    let mut names: Vec<&str> = Vec::new();
    for p in paths {
        let pstr = p.as_str().expect("path is a string");
        assert!(
            Path::new(pstr).starts_with(&ev_canon),
            "artifact {pstr} must be under the evidence root"
        );
        names.push(Path::new(pstr).file_name().unwrap().to_str().unwrap());
    }
    assert!(names.contains(&"stdout.log") && names.contains(&"stderr.log"));

    // Unknown run_id → tool error, server stays alive.
    let bad = s.request(&rpc(
        "tools/call",
        3,
        Some(call_params(
            "collect_evidence",
            vec![("run_id", strv("nope"))],
        )),
    ));
    assert_eq!(get(get(&bad, "result"), "is_error"), &JsonValue::Bool(true));
    let err_content = get(get(&bad, "result"), "content");
    assert!(
        get(err_content, "error")
            .as_str()
            .unwrap_or("")
            .contains("unknown run_id"),
        "unknown run_id must name the cause"
    );
    s.shutdown();
}

#[test]
fn run_tests_without_count_pattern_omits_counts() {
    let root = TempRoot::new("ac15");
    let ev = root.path().join("evidence");
    let batch = write_batch(
        root.path(),
        "nocount.bat",
        "@echo off\r\necho hello world\r\n",
    );
    let mut s = Server::start(&ev, root.path());

    let args = call_params(
        "run_tests",
        vec![
            ("command", strv("cmd")),
            ("args", cmd_args(&batch)),
            ("timeout_sec", JsonValue::Number(JsonNumber::Int(10))),
        ],
    );
    let resp = s.request(&rpc("tools/call", 1, Some(args)));
    let content = get(get(&resp, "result"), "content");
    assert!(
        content.get("passed").is_none(),
        "passed must be absent with no count pattern"
    );
    assert!(
        content.get("failed").is_none(),
        "failed must be absent with no count pattern"
    );
    assert!(
        get(content, "stdout_tail")
            .as_str()
            .unwrap_or("")
            .contains("hello world"),
        "raw tail must be preserved"
    );
    s.shutdown();
}

#[test]
fn run_tests_unspawnable_command_reports_failure_and_stays_alive() {
    let root = TempRoot::new("ac16");
    let ev = root.path().join("evidence");
    let mut s = Server::start(&ev, root.path());

    let args = call_params(
        "run_tests",
        vec![
            (
                "command",
                strv(&format!("definitely_no_such_binary_{}", unique())),
            ),
            ("timeout_sec", JsonValue::Number(JsonNumber::Int(10))),
        ],
    );
    let resp = s.request(&rpc("tools/call", 1, Some(args)));
    assert_eq!(
        get(get(&resp, "result"), "is_error"),
        &JsonValue::Bool(true)
    );
    let content = get(get(&resp, "result"), "content");
    assert!(
        get(content, "error")
            .as_str()
            .unwrap_or("")
            .contains("spawn failed"),
        "spawn failure must be reported"
    );

    // Server stays alive.
    let r2 = s.request(&rpc("initialize", 2, None));
    assert!(get(&r2, "result").get("serverInfo").is_some());
    s.shutdown();
}

#[test]
fn http_checks_reject_multibyte_and_crlf_urls_without_panicking() {
    let response = run_tests_with_checks(vec![
        http_check_spec(0, "http://é.test/health", 200, vec![]),
        http_check_spec(1, "http://127.0.0.1:9/ok\r\nX-Injected: 1", 200, vec![]),
        http_check_spec(2, "http://127.0.0.1:9/ok\n", 200, vec![]),
    ]);
    let content = get(get(&response, "result"), "content");
    let results = get(content, "check_results")
        .as_array()
        .expect("check_results array");
    assert_eq!(results.len(), 3);
    for result in results {
        assert_eq!(
            check_status(result),
            "UNSUPPORTED",
            "unsafe/multibyte url must be refused, not panic: {result:?}"
        );
    }
}

#[test]
fn http_check_supports_chunked_strips_fragment_and_requires_leading_slash_pointer() {
    let chunked = b"HTTP/1.1 200 OK\r\nTransfer-Encoding: chunked\r\nContent-Type: application/json\r\nConnection: close\r\n\r\n5\r\n{\"ok\"\r\n6\r\n:true}\r\n0\r\n\r\n".to_vec();
    let (port, captured) = serve_raw(chunked);
    let url = format!("http://127.0.0.1:{port}/health?token=secret#section");
    let response = run_tests_with_checks(vec![http_check_spec(
        0,
        &url,
        200,
        vec![json_pointer("/ok", JsonValue::Bool(true))],
    )]);
    let content = get(get(&response, "result"), "content");
    assert_eq!(
        check_status(&content.get("check_results").unwrap().as_array().unwrap()[0]),
        "PASS"
    );
    let request = captured.lock().unwrap().clone();
    assert!(
        request.starts_with("GET /health?token=secret HTTP/1.1\r\n"),
        "fragment must be stripped from the request line: {request:?}"
    );
    assert!(
        !request.contains("#section"),
        "fragment must never be sent: {request:?}"
    );

    let (port, _) = serve_raw(http_response("{\"ok\":true}"));
    let bad_pointer = run_tests_with_checks(vec![http_check_spec(
        0,
        &format!("http://127.0.0.1:{port}/health"),
        200,
        vec![json_pointer("ok", JsonValue::Bool(true))],
    )]);
    let content = get(get(&bad_pointer, "result"), "content");
    let first = &content.get("check_results").unwrap().as_array().unwrap()[0];
    assert_eq!(
        check_status(first),
        "FAIL",
        "a pointer without a leading slash must not match the whole document: {first:?}"
    );
}

#[test]
fn http_check_reports_truncated_and_oversized_bodies_explicitly() {
    let truncated =
        b"HTTP/1.1 200 OK\r\nContent-Length: 100\r\nConnection: close\r\n\r\n{\"ok\":true".to_vec();
    let (port, _) = serve_raw(truncated);
    let response = run_tests_with_checks(vec![http_check_spec(
        0,
        &format!("http://127.0.0.1:{port}/health"),
        200,
        vec![json_pointer("/ok", JsonValue::Bool(true))],
    )]);
    let content = get(get(&response, "result"), "content");
    let first = &content.get("check_results").unwrap().as_array().unwrap()[0];
    assert_eq!(check_status(first), "FAIL");
    let detail = first
        .get("detail")
        .and_then(JsonValue::as_str)
        .unwrap_or("");
    assert!(
        detail.contains("truncated"),
        "truncated body must name truncation, got {detail:?}"
    );
    assert!(
        !detail.contains("body is not JSON"),
        "truncation must not be reported as non-JSON: {detail:?}"
    );

    let oversized =
        b"HTTP/1.1 200 OK\r\nContent-Length: 2000000\r\nConnection: close\r\n\r\n".to_vec();
    let (port, _) = serve_raw(oversized);
    let response = run_tests_with_checks(vec![http_check_spec(
        0,
        &format!("http://127.0.0.1:{port}/health"),
        200,
        vec![json_pointer("/ok", JsonValue::Bool(true))],
    )]);
    let content = get(get(&response, "result"), "content");
    let first = &content.get("check_results").unwrap().as_array().unwrap()[0];
    assert_eq!(check_status(first), "FAIL");
    let detail = first
        .get("detail")
        .and_then(JsonValue::as_str)
        .unwrap_or("");
    assert!(
        detail.contains("cap"),
        "oversized body must name the cap, got {detail:?}"
    );
    assert!(
        !detail.contains("body is not JSON"),
        "oversize must not be reported as non-JSON: {detail:?}"
    );
}

#[test]
fn checks_over_the_count_bound_are_invalid_params() {
    let checks: Vec<JsonValue> = (0..257)
        .map(|index| http_check_spec(index, "http://127.0.0.1:9/health", 200, vec![]))
        .collect();
    let response = run_tests_with_checks(checks);
    assert_eq!(
        err_code(&response),
        -32602,
        "more than 256 checks is invalid params: {response:?}"
    );
}

#[test]
fn invalid_utf8_frame_is_a_parse_error_and_server_survives() {
    let root = TempRoot::new("utf8_bad");
    let ev = root.path().join("evidence");
    let mut s = Server::start(&ev, root.path());
    s.stdin
        .write_all(
            b"{\"jsonrpc\":\"2.0\",\"id\":1,\"method\":\"initialize\",\"params\":\"\xff\"}\n",
        )
        .unwrap();
    s.stdin.flush().unwrap();
    let line =
        s.rx.recv_timeout(Duration::from_secs(10))
            .expect("response")
            .expect("frame");
    let response = json::parse(&line).expect("response JSON");
    assert_eq!(
        err_code(&response),
        -32700,
        "invalid UTF-8 must be a parse error: {response:?}"
    );
    let alive = s.request(&rpc("initialize", 2, None));
    assert!(get(&alive, "result").get("serverInfo").is_some());
    s.shutdown();
}

#[test]
fn final_frame_without_trailing_newline_is_processed_on_eof() {
    let root = TempRoot::new("eof_frame");
    let ev = root.path().join("evidence");
    let mut child = Command::new(bin())
        .stdin(Stdio::piped())
        .stdout(Stdio::piped())
        .stderr(Stdio::null())
        .env("AI_QA_EVIDENCE_ROOT", &ev)
        .env("QA_WORKSPACE_ROOT", root.path())
        .spawn()
        .expect("spawn server");
    let mut stdin = child.stdin.take().unwrap();
    let mut stdout = BufReader::new(child.stdout.take().unwrap());
    stdin
        .write_all(rpc("initialize", 9, None).as_bytes())
        .unwrap();
    stdin.flush().unwrap();
    drop(stdin);
    let mut line = String::new();
    stdout.read_line(&mut line).expect("read response line");
    let response = json::parse(line.trim_end_matches(['\r', '\n'])).expect("response JSON");
    assert_eq!(get(&response, "id"), &JsonValue::Number(JsonNumber::Int(9)));
    assert!(get(&response, "result").get("serverInfo").is_some());
    let status = child.wait().expect("wait server exit");
    assert!(
        status.success(),
        "server must exit cleanly after EOF: {status}"
    );
}

#[cfg(windows)]
fn try_symlink_file(target: &Path, link: &Path) -> bool {
    match std::os::windows::fs::symlink_file(target, link) {
        Ok(()) => true,
        Err(error) if error.raw_os_error() == Some(1314) => false,
        Err(error) => panic!("symlink failed: {error}"),
    }
}

#[cfg(unix)]
fn try_symlink_file(target: &Path, link: &Path) -> bool {
    std::os::unix::fs::symlink(target, link).is_ok()
}

#[test]
fn evidence_capture_refuses_symlink_or_non_regular_target() {
    let root = TempRoot::new("ev_symlink");
    let ev = root.path().join("evidence");
    let run_dir = ev.join("linkedrun");
    std::fs::create_dir_all(&run_dir).unwrap();
    let victim = root.path().join("victim.txt");
    std::fs::write(&victim, "keep me").unwrap();
    let link = run_dir.join("stdout.log");
    if !try_symlink_file(&victim, &link) {
        // No symlink privilege on this host: a non-regular target still drives
        // the same refusal branch without weakening the invariant.
        std::fs::create_dir_all(&link).unwrap();
    }
    let mut s = Server::start(&ev, root.path());
    let (command, args) = ok_command();
    let params = call_params(
        "run_tests",
        vec![
            ("command", strv(&command)),
            ("args", JsonValue::Array(args)),
            ("timeout_sec", JsonValue::Number(JsonNumber::Int(10))),
            ("run_id", strv("linkedrun")),
        ],
    );
    let response = s.request(&rpc("tools/call", 1, Some(params)));
    let result = get(&response, "result");
    assert_eq!(
        get(result, "is_error"),
        &JsonValue::Bool(true),
        "planted capture target must be refused: {response:?}"
    );
    let message = get(get(result, "content"), "error").as_str().unwrap_or("");
    assert!(
        message.contains("create stdout capture"),
        "refusal must name the capture file: {message:?}"
    );
    assert_eq!(
        std::fs::read_to_string(&victim).unwrap(),
        "keep me",
        "the symlink target must not be truncated"
    );
    let alive = s.request(&rpc("initialize", 2, None));
    assert!(get(&alive, "result").get("serverInfo").is_some());
    s.shutdown();
}

#[test]
fn run_tests_resolves_relative_cwd_against_workspace_root() {
    let root = TempRoot::new("rel_cwd");
    let ev = root.path().join("evidence");
    std::fs::create_dir_all(root.path().join("sub")).unwrap();
    let mut s = Server::start(&ev, root.path());
    let (command, args) = ok_command();
    let params = call_params(
        "run_tests",
        vec![
            ("command", strv(&command)),
            ("args", JsonValue::Array(args)),
            ("cwd", strv("sub")),
            ("timeout_sec", JsonValue::Number(JsonNumber::Int(10))),
        ],
    );
    let response = s.request(&rpc("tools/call", 1, Some(params)));
    assert_eq!(
        get(get(&response, "result"), "is_error"),
        &JsonValue::Bool(false),
        "relative cwd inside QA_WORKSPACE_ROOT must be accepted: {response:?}"
    );
    s.shutdown();
}

#[test]
fn run_tests_echoes_generated_run_id_and_collect_evidence_accepts_it() {
    let root = TempRoot::new("run_id_echo");
    let ev = root.path().join("evidence");
    let mut s = Server::start(&ev, root.path());
    let (command, args) = ok_command();
    // Caller omits run_id: the server generates one and must echo it.
    let params = call_params(
        "run_tests",
        vec![
            ("command", strv(&command)),
            ("args", JsonValue::Array(args)),
            ("timeout_sec", JsonValue::Number(JsonNumber::Int(10))),
        ],
    );
    let response = s.request(&rpc("tools/call", 1, Some(params)));
    let result = get(&response, "result");
    assert_eq!(
        get(result, "is_error"),
        &JsonValue::Bool(false),
        "run_tests must succeed: {response:?}"
    );
    let content = get(result, "content");
    let run_id = get(content, "run_id")
        .as_str()
        .unwrap_or_else(|| panic!("run_tests result must echo run_id: {content:?}"))
        .to_owned();
    assert!(!run_id.is_empty(), "echoed run_id must not be empty");

    // The echoed id addresses the written evidence in the same session.
    let collect = s.request(&rpc(
        "tools/call",
        2,
        Some(call_params(
            "collect_evidence",
            vec![("run_id", strv(&run_id))],
        )),
    ));
    let collect_result = get(&collect, "result");
    assert_eq!(
        get(collect_result, "is_error"),
        &JsonValue::Bool(false),
        "collect_evidence must accept the echoed run_id: {collect:?}"
    );
    let collected = get(collect_result, "content");
    assert_eq!(
        collected.get("run_id").and_then(JsonValue::as_str),
        Some(run_id.as_str())
    );
    assert!(
        !get(collected, "artifact_paths")
            .as_array()
            .expect("artifact_paths")
            .is_empty(),
        "evidence artifacts must exist for the echoed run_id: {collected:?}"
    );

    // Explicit run_id is echoed verbatim too.
    let (command, args) = ok_command();
    let explicit = s.request(&rpc(
        "tools/call",
        3,
        Some(call_params(
            "run_tests",
            vec![
                ("command", strv(&command)),
                ("args", JsonValue::Array(args)),
                ("timeout_sec", JsonValue::Number(JsonNumber::Int(10))),
                ("run_id", strv("explicitrun")),
            ],
        )),
    ));
    assert_eq!(
        get(get(get(&explicit, "result"), "content"), "run_id").as_str(),
        Some("explicitrun")
    );
    s.shutdown();
}

#[test]
fn jsonrpc_notification_without_id_gets_no_response() {
    let root = TempRoot::new("notification");
    let ev = root.path().join("evidence");
    let mut s = Server::start(&ev, root.path());
    // JSON-RPC 2.0 notification: no `id` member. Server MUST NOT reply.
    s.stdin
        .write_all(b"{\"jsonrpc\":\"2.0\",\"method\":\"notifications/initialized\"}\n")
        .unwrap();
    s.stdin.flush().unwrap();
    // The next response must belong to id 2, not a -32600 for the notification.
    let response = s.request(&rpc("initialize", 2, None));
    assert_eq!(
        get(&response, "id"),
        &JsonValue::Number(JsonNumber::Int(2)),
        "notification must not produce a -32600 response: {response:?}"
    );
    assert!(get(&response, "result").get("serverInfo").is_some());
    s.shutdown();
}

#[test]
fn json_pointer_array_index_accepts_only_canonical_rfc6901_tokens() {
    let body = "{\"items\":[\"a\",\"b\",\"c\"]}";
    // A non-canonical token must not resolve, so the check FAILs even though
    // the token would parse with usize::from_str (leading zero / plus sign).
    for bad in [
        "/items/01",
        "/items/+1",
        "/items/-1",
        "/items/-",
        "/items/ 1",
    ] {
        let (port, _) = serve_raw(http_response(body));
        let response = run_tests_with_checks(vec![http_check_spec(
            0,
            &format!("http://127.0.0.1:{port}/health"),
            200,
            vec![json_pointer(bad, JsonValue::String("b".to_owned()))],
        )]);
        let content = get(get(&response, "result"), "content");
        let first = &content.get("check_results").unwrap().as_array().unwrap()[0];
        assert_eq!(
            check_status(first),
            "FAIL",
            "non-canonical array index {bad:?} must not resolve: {first:?}"
        );
    }
    // Canonical index resolves.
    let (port, _) = serve_raw(http_response(body));
    let response = run_tests_with_checks(vec![http_check_spec(
        0,
        &format!("http://127.0.0.1:{port}/health"),
        200,
        vec![json_pointer("/items/1", JsonValue::String("b".to_owned()))],
    )]);
    let content = get(get(&response, "result"), "content");
    let first = &content.get("check_results").unwrap().as_array().unwrap()[0];
    assert_eq!(
        check_status(first),
        "PASS",
        "canonical array index /items/1 must resolve: {first:?}"
    );
}

#[test]
fn json_semantic_eq_keeps_exact_integer_precision_above_2_53() {
    // Body has a float that is exactly 9007199254740992.0; the expected
    // integer 9007199254740993 rounds to the same f64, but must NOT be equal.
    let (port, _) = serve_raw(http_response("{\"n\":9007199254740992.0}"));
    let response = run_tests_with_checks(vec![http_check_spec(
        0,
        &format!("http://127.0.0.1:{port}/health"),
        200,
        vec![json_pointer(
            "/n",
            JsonValue::Number(JsonNumber::Int(9_007_199_254_740_993)),
        )],
    )]);
    let content = get(get(&response, "result"), "content");
    let first = &content.get("check_results").unwrap().as_array().unwrap()[0];
    assert_eq!(
        check_status(first),
        "FAIL",
        "9007199254740992.0 must not equal 9007199254740993: {first:?}"
    );

    // The exact same value as both int and float still matches.
    let (port, _) = serve_raw(http_response("{\"n\":9007199254740992.0}"));
    let response = run_tests_with_checks(vec![http_check_spec(
        0,
        &format!("http://127.0.0.1:{port}/health"),
        200,
        vec![json_pointer(
            "/n",
            JsonValue::Number(JsonNumber::Int(9_007_199_254_740_992)),
        )],
    )]);
    let content = get(get(&response, "result"), "content");
    let first = &content.get("check_results").unwrap().as_array().unwrap()[0];
    assert_eq!(check_status(first), "PASS");

    // Large integer-vs-integer comparison stays exact (no f64 rounding).
    let (port, _) = serve_raw(http_response("{\"n\":9007199254740993}"));
    let response = run_tests_with_checks(vec![http_check_spec(
        0,
        &format!("http://127.0.0.1:{port}/health"),
        200,
        vec![json_pointer(
            "/n",
            JsonValue::Number(JsonNumber::Int(9_007_199_254_740_993)),
        )],
    )]);
    let content = get(get(&response, "result"), "content");
    let first = &content.get("check_results").unwrap().as_array().unwrap()[0];
    assert_eq!(check_status(first), "PASS");
}

#[test]
fn reusing_a_run_id_is_refused_and_preserves_earlier_evidence() {
    let root = TempRoot::new("run_id_reuse");
    let ev = root.path().join("evidence");
    let mut s = Server::start(&ev, root.path());
    let (command, args) = ok_command();
    let params = call_params(
        "run_tests",
        vec![
            ("command", strv(&command)),
            ("args", JsonValue::Array(args)),
            ("timeout_sec", JsonValue::Number(JsonNumber::Int(10))),
            ("run_id", strv("reusedrun")),
        ],
    );
    let first = s.request(&rpc("tools/call", 1, Some(params.clone())));
    let first_result = get(&first, "result");
    assert_eq!(
        get(first_result, "is_error"),
        &JsonValue::Bool(false),
        "first run must succeed: {first:?}"
    );
    let evidence_dir = PathBuf::from(
        get(get(first_result, "content"), "evidence_dir")
            .as_str()
            .expect("evidence_dir"),
    );
    let stdout_path = evidence_dir.join("stdout.log");
    let original = std::fs::read(&stdout_path).expect("first stdout.log");
    assert!(!original.is_empty(), "first run must write stdout evidence");

    // Same server session: duplicate run_id refused before any write.
    let second = s.request(&rpc("tools/call", 2, Some(params.clone())));
    let second_result = get(&second, "result");
    assert_eq!(
        get(second_result, "is_error"),
        &JsonValue::Bool(true),
        "reused run_id must be refused with a tool error: {second:?}"
    );
    let message = get(get(second_result, "content"), "error")
        .as_str()
        .unwrap_or("");
    assert!(
        message.contains("run_id already used"),
        "refusal must name the reused run_id: {message:?}"
    );
    assert_eq!(
        std::fs::read(&stdout_path).expect("stdout.log must still exist"),
        original,
        "reusing a run_id must not overwrite earlier evidence"
    );
    s.shutdown();

    // Fresh server, same evidence root: the on-disk create_new guard refuses
    // too, so a duplicate is not silently overwritten across restarts.
    let mut s = Server::start(&ev, root.path());
    let third = s.request(&rpc("tools/call", 1, Some(params)));
    let third_result = get(&third, "result");
    assert_eq!(
        get(third_result, "is_error"),
        &JsonValue::Bool(true),
        "existing evidence dir must refuse a reused run_id across restarts: {third:?}"
    );
    let third_message = get(get(third_result, "content"), "error")
        .as_str()
        .unwrap_or("");
    assert!(
        third_message.contains("already exists") && third_message.contains("run_id"),
        "on-disk refusal must name the existing evidence: {third_message:?}"
    );
    assert_eq!(
        std::fs::read(&stdout_path).expect("stdout.log must still exist"),
        original,
        "earlier evidence must survive a duplicate across restarts"
    );
    s.shutdown();
}
