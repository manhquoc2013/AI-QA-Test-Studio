//! F-104 AC-11 — deterministic target-race oracle for `write_atomic` (R-1).
//!
//! Oracle seam (pinned by design OD-6):
//! `QA_WORKSPACE_TEST_RACE_WRITE=<content>` — honoured only in debug builds —
//! makes `write_atomic`, AFTER writing + fsyncing the temp file and BEFORE the
//! re-check of the target bytes, overwrite the target with the literal env
//! value (simulating a concurrent local writer deterministically, no sleeps).
//!
//! With the seam the re-check branch must return `CHECKSUM_MISMATCH`, leave the
//! target holding the concurrent writer's bytes (no overwrite, no truncation),
//! leave no temp file, and keep the server alive. Without the seam (target
//! unchanged) `write_atomic` renames atomically as before.

use std::io::{BufRead, BufReader, Write};
use std::path::{Path, PathBuf};
use std::process::{Child, ChildStdin, Command, Stdio};
use std::sync::atomic::{AtomicUsize, Ordering};
use std::sync::mpsc;
use std::time::{Duration, Instant, SystemTime, UNIX_EPOCH};

use qa_core_py::json::{self, JsonValue};
use qa_core_py::sha256::sha256_hex;

const RACE_ENV: &str = "QA_WORKSPACE_TEST_RACE_WRITE";

fn bin() -> String {
    std::env::var("CARGO_BIN_EXE_qa-workspace-mcp")
        .expect("CARGO_BIN_EXE_qa-workspace-mcp must be set by cargo test")
}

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
        "qa_m031_ac11_{tag}_{}_{}",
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

impl Server {
    fn start(workspace_root: &Path, race_content: Option<&str>) -> Server {
        let log_path = workspace_root
            .parent()
            .unwrap_or(workspace_root)
            .join(format!(
                "server-{}-{}.stderr.log",
                workspace_root
                    .file_name()
                    .unwrap_or_default()
                    .to_string_lossy(),
                unique()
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
            .recv_timeout(Duration::from_secs(30))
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

fn root_names(root: &Path) -> Vec<String> {
    let mut names: Vec<String> = std::fs::read_dir(root)
        .unwrap()
        .map(|entry| entry.unwrap().file_name().to_string_lossy().into_owned())
        .collect();
    names.sort();
    names
}

#[test]
fn r1_apply_patch_recheck_returns_checksum_mismatch_when_target_changes_before_rename() {
    let root = fixture("race");
    let concurrent = "line1\nCONCURRENT-WRITER\n";

    let original = "line1\nline2\n";
    let expected = sha256_hex(original.as_bytes());
    let mut s = Server::start(root.path(), Some(concurrent));

    let patch = "@@ -2,1 +2,1 @@\n-line2\n+LINE2X\n";
    let r = s.request(&rpc(
        "tools/call",
        1,
        Some(call_params(
            "apply_patch",
            vec![
                ("path", strv("top.txt")),
                ("patch", strv(patch)),
                ("expected_sha256", strv(&expected)),
            ],
        )),
    ));

    let result = get(&r, "result");
    assert_eq!(
        get(result, "is_error"),
        &JsonValue::Bool(true),
        "target changed before rename must be refused; response={r:?}"
    );
    let content = get(result, "content");
    assert_eq!(
        get(content, "code").as_str(),
        Some("CHECKSUM_MISMATCH"),
        "re-check branch must return CHECKSUM_MISMATCH; content={content:?}"
    );

    let on_disk = std::fs::read_to_string(root.path().join("top.txt")).unwrap();
    assert_eq!(
        on_disk, concurrent,
        "the concurrent writer's bytes must stay on disk (no overwrite, no truncation)"
    );

    let names = root_names(root.path());
    assert_eq!(
        names,
        vec!["dir_a", "sub", "top.txt"],
        "a refused atomic write must leave no temp file in the workspace root"
    );

    // The server stays alive after the mismatch: a following tool call still answers.
    let next = s.request(&rpc(
        "tools/call",
        2,
        Some(call_params("list_files", vec![])),
    ));
    assert_eq!(
        get(get(&next, "result"), "is_error"),
        &JsonValue::Bool(false)
    );
    s.shutdown();
}

#[test]
fn r1_apply_patch_replaces_atomically_when_target_is_unchanged() {
    let root = fixture("atomic");
    let original = "line1\nline2\n";
    let expected = sha256_hex(original.as_bytes());
    let mut s = Server::start(root.path(), None);

    let patch = "@@ -2,1 +2,1 @@\n-line2\n+LINE2X\n";
    let r = s.request(&rpc(
        "tools/call",
        1,
        Some(call_params(
            "apply_patch",
            vec![
                ("path", strv("top.txt")),
                ("patch", strv(patch)),
                ("expected_sha256", strv(&expected)),
            ],
        )),
    ));
    assert_eq!(
        get(get(&r, "result"), "is_error"),
        &JsonValue::Bool(false),
        "unchanged target must patch successfully; response={r:?}"
    );
    let on_disk = std::fs::read_to_string(root.path().join("top.txt")).unwrap();
    assert_eq!(on_disk, "line1\nLINE2X\n");
    assert_eq!(
        root_names(root.path()),
        vec!["dir_a", "sub", "top.txt"],
        "atomic replace must leave no temp file behind"
    );
    s.shutdown();
}
