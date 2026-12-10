//! F-053 acceptance oracles — machine checks on `run_tests` (AC-38, AC-39, AC-40).
//!
//! Wave 1: authored before implementation; expected RED until `qa-runner-mcp`
//! accepts the additive `checks` argument.
//!
//! Every test spawns the REAL binary over stdio JSON-RPC and answers its HTTP
//! checks from a loopback `TcpListener` on `127.0.0.1:0` — no external network.
//!
//! Wire contract pinned here (see `qa/07-qa-report-w1.md`):
//!   checks[]         : {index:int, kind:"http_response", url:str, method:"GET",
//!                       expected_status:int, json_pointers:[{pointer:str, equals:json}]}
//!   content.check_results[] : {index, kind, source:"machine", status:"PASS"|"FAIL"|"UNSUPPORTED",
//!                              detail:str, observed_status:int?}
//! `check_results` is present only when the client sent `checks`; a malformed
//! `checks` value is a JSON-RPC invalid-params error (-32602).

use std::io::{BufRead, BufReader, Read, Write};
use std::net::TcpListener;
use std::path::{Path, PathBuf};
use std::process::{Child, ChildStdin, Command, Stdio};
use std::sync::atomic::{AtomicUsize, Ordering};
use std::sync::mpsc;
use std::sync::Arc;
use std::time::{Duration, Instant};

use qa_core_py::json::{self, JsonNumber, JsonValue};

// ---------------------------------------------------------------------------
// harness
// ---------------------------------------------------------------------------

fn bin() -> String {
    std::env::var("CARGO_BIN_EXE_qa-runner-mcp")
        .expect("qa-runner-mcp binary path (CARGO_BIN_EXE_qa-runner-mcp) must be set")
}

fn temp_root(tag: &str) -> PathBuf {
    static NEXT: AtomicUsize = AtomicUsize::new(0);
    let dir = std::env::temp_dir().join(format!(
        "qa-checks-{}-{}-{}",
        std::process::id(),
        tag,
        NEXT.fetch_add(1, Ordering::SeqCst)
    ));
    std::fs::create_dir_all(&dir).unwrap();
    dir
}

struct Server {
    child: Child,
    stdin: ChildStdin,
    rx: mpsc::Receiver<Option<String>>,
    stderr_log: PathBuf,
}

impl Server {
    fn start(workspace_root: &Path) -> Server {
        let evidence_root = workspace_root.join("evidence");
        std::fs::create_dir_all(&evidence_root).unwrap();
        let log_path = workspace_root.join("server.stderr.log");
        let log_file = std::fs::File::create(&log_path).unwrap();

        let mut cmd = Command::new(bin());
        cmd.stdin(Stdio::piped())
            .stdout(Stdio::piped())
            .stderr(Stdio::from(log_file));
        cmd.env("AI_QA_EVIDENCE_ROOT", &evidence_root);
        cmd.env("QA_WORKSPACE_ROOT", workspace_root);
        cmd.env_remove("QA_CHECKS_ALLOW_REMOTE");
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
                        let text = line.trim_end_matches(['\r', '\n']).to_owned();
                        if tx.send(Some(text)).is_err() {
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

/// One fixed HTTP answer per accepted connection; returns the port.
fn serve(responses: Vec<String>) -> (u16, Arc<AtomicUsize>) {
    let listener = TcpListener::bind("127.0.0.1:0").expect("bind loopback");
    let port = listener.local_addr().unwrap().port();
    let served = Arc::new(AtomicUsize::new(0));
    let counter = Arc::clone(&served);

    std::thread::spawn(move || {
        for response in responses {
            let (mut stream, _) = match listener.accept() {
                Ok(pair) => pair,
                Err(_) => return,
            };
            let mut sink = [0u8; 4096];
            let _ = stream.read(&mut sink);
            let _ = stream.write_all(response.as_bytes());
            let _ = stream.flush();
            counter.fetch_add(1, Ordering::SeqCst);
        }
    });
    (port, served)
}

fn http_200(body: &str) -> String {
    format!(
        "HTTP/1.1 200 OK\r\nContent-Type: application/json\r\nContent-Length: {}\r\nConnection: close\r\n\r\n{}",
        body.len(),
        body
    )
}

fn http_302(location: &str) -> String {
    format!(
        "HTTP/1.1 302 Found\r\nLocation: {location}\r\nContent-Length: 0\r\nConnection: close\r\n\r\n"
    )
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

fn strv(s: &str) -> JsonValue {
    JsonValue::String(s.to_owned())
}

fn object(fields: Vec<(&str, JsonValue)>) -> JsonValue {
    JsonValue::Object(fields.into_iter().map(|(k, v)| (k.to_owned(), v)).collect())
}

fn call_params(name: &str, args: Vec<(&str, JsonValue)>) -> JsonValue {
    object(vec![
        ("name", strv(name)),
        (
            "arguments",
            JsonValue::Object(args.into_iter().map(|(k, v)| (k.to_owned(), v)).collect()),
        ),
    ])
}

fn get<'a>(v: &'a JsonValue, k: &str) -> &'a JsonValue {
    v.get(k)
        .unwrap_or_else(|| panic!("response missing {k}: {v:?}"))
}

fn err_code(v: &JsonValue) -> i64 {
    let code = v
        .get("error")
        .and_then(|e| e.get("code"))
        .unwrap_or_else(|| panic!("expected an error response, got {v:?}"));
    match code {
        JsonValue::Number(JsonNumber::Int(i)) => *i,
        _ => panic!("non-integer error code {code:?}"),
    }
}

fn check_result(content: &JsonValue, index: usize) -> &JsonValue {
    get(content, "check_results")
        .as_array()
        .unwrap_or_else(|| panic!("check_results must be an array: {content:?}"))
        .get(index)
        .unwrap_or_else(|| panic!("check_results[{index}] missing: {content:?}"))
}

fn status_of(result: &JsonValue) -> &str {
    result
        .get("status")
        .and_then(JsonValue::as_str)
        .unwrap_or_else(|| panic!("check result has no status: {result:?}"))
}

/// A command whose real execution always succeeds on this platform.
fn ok_command() -> (String, Vec<JsonValue>) {
    if cfg!(windows) {
        ("cmd".to_owned(), vec![strv("/C"), strv("echo ok")])
    } else {
        ("sh".to_owned(), vec![strv("-c"), strv("echo ok")])
    }
}

fn run_with_checks(checks: Option<JsonValue>, extra: Vec<(&str, JsonValue)>) -> JsonValue {
    let root = temp_root("checks");
    let mut server = Server::start(&root);
    let (command, args) = ok_command();
    let mut all = vec![
        ("command", strv(&command)),
        ("args", JsonValue::Array(args)),
        ("timeout_sec", JsonValue::Number(JsonNumber::Int(30))),
    ];
    if let Some(checks) = checks {
        all.push(("checks", checks));
    }
    all.extend(extra);

    let response = server.request(&rpc("tools/call", 7, Some(call_params("run_tests", all))));
    server.shutdown();
    response
}

fn http_check(index: i64, url: &str, expected_status: i64, pointers: Vec<JsonValue>) -> JsonValue {
    let mut fields = vec![
        ("index", JsonValue::Number(JsonNumber::Int(index))),
        ("kind", strv("http_response")),
        ("url", strv(url)),
        ("method", strv("GET")),
        (
            "expected_status",
            JsonValue::Number(JsonNumber::Int(expected_status)),
        ),
    ];
    if !pointers.is_empty() {
        fields.push(("json_pointers", JsonValue::Array(pointers)));
    }
    object(fields)
}

fn pointer(path: &str, equals: JsonValue) -> JsonValue {
    object(vec![("pointer", strv(path)), ("equals", equals)])
}

// ---------------------------------------------------------------------------
// AC-38 — check_results appear only when checks are sent, always source=machine
// ---------------------------------------------------------------------------

#[test]
fn ac38_without_checks_the_response_carries_no_check_results_key() {
    let response = run_with_checks(None, vec![]);
    let content = get(&response, "result").get("content").unwrap_or_else(|| {
        panic!("tools/call result has no content: {response:?}");
    });
    assert!(
        content.get("check_results").is_none(),
        "BR-9: no checks sent means the key is absent, not an empty list: {content:?}"
    );
}

#[test]
fn ac38_one_http_check_yields_one_machine_result_with_status_and_detail() {
    let (port, served) = serve(vec![http_200(r#"{"ok":true}"#)]);
    let checks = JsonValue::Array(vec![http_check(
        0,
        &format!("http://127.0.0.1:{port}/health"),
        200,
        vec![pointer("/ok", JsonValue::Bool(true))],
    )]);

    let response = run_with_checks(Some(checks), vec![]);
    assert!(
        response.get("error").is_none(),
        "a well-formed checks list must not error: {response:?}"
    );
    let content = get(&response, "result").get("content").unwrap_or_else(|| {
        panic!("tools/call result has no content: {response:?}");
    });

    let results = get(content, "check_results")
        .as_array()
        .unwrap_or_else(|| panic!("check_results must be an array: {content:?}"));
    assert_eq!(
        results.len(),
        1,
        "one check in, one result out: {content:?}"
    );
    let first = &results[0];
    assert_eq!(
        get(first, "kind").as_str(),
        Some("http_response"),
        "kind is echoed back"
    );
    assert_eq!(
        get(first, "source").as_str(),
        Some("machine"),
        "BR-9: every check result is machine-sourced"
    );
    assert_eq!(status_of(first), "PASS");
    assert_eq!(
        get(first, "index").as_str(),
        None,
        "index is numeric: {first:?}"
    );
    assert!(
        first.get("detail").and_then(JsonValue::as_str).is_some(),
        "detail explains the outcome: {first:?}"
    );
    assert_eq!(
        served.load(Ordering::SeqCst),
        1,
        "exactly one loopback request"
    );
}

#[test]
fn ac38_wrong_json_pointer_value_is_a_fail_naming_the_pointer() {
    let (port, _served) = serve(vec![http_200(r#"{"ok":true,"items":[{"id":7}]}"#)]);
    let checks = JsonValue::Array(vec![http_check(
        0,
        &format!("http://127.0.0.1:{port}/items"),
        200,
        vec![pointer(
            "/items/0/id",
            JsonValue::Number(JsonNumber::Int(9)),
        )],
    )]);

    let response = run_with_checks(Some(checks), vec![]);
    let content = get(&response, "result").get("content").unwrap_or_else(|| {
        panic!("tools/call result has no content: {response:?}");
    });
    let first = check_result(content, 0);
    assert_eq!(status_of(first), "FAIL");
    let detail = get(first, "detail").as_str().unwrap_or_default();
    assert!(
        detail.contains("/items/0/id"),
        "the failing pointer must be named in detail: {detail:?}"
    );
}

#[test]
fn ac38_malformed_checks_is_invalid_params() {
    for bad in [
        JsonValue::String("not-an-array".to_owned()),
        JsonValue::Array(vec![object(vec![(
            "index",
            JsonValue::Number(JsonNumber::Int(0)),
        )])]),
    ] {
        let response = run_with_checks(Some(bad.clone()), vec![]);
        assert_eq!(
            err_code(&response),
            -32602,
            "BR-9: a malformed checks value is invalid params, got {response:?}"
        );
    }
}

// ---------------------------------------------------------------------------
// AC-39 — loopback only, http only, no redirect
// ---------------------------------------------------------------------------

#[test]
fn ac39_https_and_remote_hosts_are_unsupported() {
    let cases = [
        ("https://127.0.0.1:9/health".to_owned(), "TLS"),
        ("http://example.com/health".to_owned(), "remote host"),
        ("http://10.0.0.7/health".to_owned(), "non-loopback address"),
    ];
    for (url, label) in cases {
        let checks = JsonValue::Array(vec![http_check(0, &url, 200, vec![])]);
        let response = run_with_checks(Some(checks), vec![]);
        let content = get(&response, "result").get("content").unwrap_or_else(|| {
            panic!("tools/call result has no content for {label}: {response:?}");
        });
        assert_eq!(
            status_of(check_result(content, 0)),
            "UNSUPPORTED",
            "{label} ({url}) must be reported UNSUPPORTED, not attempted"
        );
    }
}

#[test]
fn ac39_redirect_is_not_followed() {
    let (port, served) = serve(vec![http_302("/next"), http_200(r#"{"ok":true}"#)]);
    let checks = JsonValue::Array(vec![http_check(
        0,
        &format!("http://127.0.0.1:{port}/start"),
        200,
        vec![],
    )]);

    let response = run_with_checks(Some(checks), vec![]);
    let content = get(&response, "result").get("content").unwrap_or_else(|| {
        panic!("tools/call result has no content: {response:?}");
    });
    let first = check_result(content, 0);
    assert_eq!(
        status_of(first),
        "FAIL",
        "a 302 against expected_status 200 is a FAIL: {first:?}"
    );
    assert_eq!(
        served.load(Ordering::SeqCst),
        1,
        "the runner must not follow the Location header"
    );
}

// ---------------------------------------------------------------------------
// AC-40 — the query string never reaches logs, evidence or the response
// ---------------------------------------------------------------------------

#[test]
fn ac40_query_string_is_not_echoed_in_the_result() {
    let (port, _served) = serve(vec![http_200(r#"{"ok":true}"#)]);
    let secret = "token=SUPERSECRET42";
    let checks = JsonValue::Array(vec![http_check(
        0,
        &format!("http://127.0.0.1:{port}/health?{secret}"),
        200,
        vec![pointer("/ok", JsonValue::Bool(true))],
    )]);

    let response = run_with_checks(Some(checks), vec![]);
    let rendered = json::to_string(&response).unwrap();
    assert!(
        !rendered.contains("SUPERSECRET42"),
        "AC-40: the query string must be stripped from the result: {rendered}"
    );
    let content = get(&response, "result").get("content").unwrap_or_else(|| {
        panic!("tools/call result has no content: {response:?}");
    });
    assert_eq!(status_of(check_result(content, 0)), "PASS");
}
