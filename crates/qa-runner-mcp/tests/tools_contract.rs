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
        assert_eq!(
            t.get("input_schema"),
            Some(&entry.2),
            "input_schema of {name} must match schema"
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
