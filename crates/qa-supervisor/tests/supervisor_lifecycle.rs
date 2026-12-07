//! Integration tests for the qa-supervisor child-process lifecycle (F-024).
//!
//! Cases required by the feature brief (AC-8..AC-14):
//! 1. spawn + stop — a tracked child is killed and reaped (AC-10);
//! 2. timeout kill — the mandatory timeout kills the tree, and the
//!    grandchild dies with it (AC-11, §13 Q-05 tree-kill);
//! 3. stop_all idempotent — a second call is a safe no-op (AC-12);
//! 4. no process leak after drop — dropping the supervisor leaves no tracked
//!    or live child (§7.2, AC-13).
//!
//! Every child here is a real OS process (the crate's own `sup_helper` bin),
//! observed at OS level by pid probing — std-only, no test dependencies.

use std::path::PathBuf;
use std::process::Command;
use std::thread;
use std::time::{Duration, Instant};

use qa_supervisor::{Health, StopOutcome, Supervisor, Timeout, WaitOutcome};

/// Absolute path to the `sup_helper` bin cargo built for this test run.
fn helper() -> &'static str {
    env!("CARGO_BIN_EXE_sup_helper")
}

/// Long-running child: sleeps `secs` then exits.
fn sleep_spec(secs: u64) -> (String, Vec<String>) {
    (helper().to_string(), vec!["sleep".into(), secs.to_string()])
}

/// Child that spawns a grandchild (`sleep <secs>`) and publishes the
/// grandchild's pid to `<dir>/grandchild-<label>.pid`.
fn tree_spec(secs: u64, dir: &std::path::Path, label: &str) -> (String, Vec<String>) {
    let pidfile = dir
        .join(format!("grandchild-{label}.pid"))
        .to_string_lossy()
        .into_owned();
    (
        helper().to_string(),
        vec!["parent".into(), secs.to_string(), pidfile],
    )
}

/// Polls `probe` until it returns true or `deadline` passes.
fn wait_until<F: Fn() -> bool>(deadline: Instant, probe: F) -> bool {
    while Instant::now() < deadline {
        if probe() {
            return true;
        }
        thread::sleep(Duration::from_millis(50));
    }
    probe()
}

#[cfg(windows)]
fn pid_alive(pid: u32) -> bool {
    // taskkill without /F asks the process to exit; on a live process it
    // reports success, on a dead pid "not found" — either way the probe
    // distinguishes liveness without killing.
    let out = Command::new("taskkill")
        .args(["/PID", &pid.to_string()])
        .output()
        .expect("taskkill probe");
    let text = format!(
        "{}{}",
        String::from_utf8_lossy(&out.stdout),
        String::from_utf8_lossy(&out.stderr)
    );
    !text.contains("not found")
}

#[cfg(unix)]
fn pid_alive(pid: u32) -> bool {
    // kill(pid, 0): ESRCH (3) = gone; EPERM (1) = alive but not ours.
    let out = Command::new("kill")
        .args(["-0", &pid.to_string()])
        .output()
        .expect("kill probe");
    let text = format!(
        "{}{}",
        String::from_utf8_lossy(&out.stdout),
        String::from_utf8_lossy(&out.stderr)
    );
    !text.contains("ESRCH") && !text.contains("No such process")
}

fn scratch_dir(label: &str) -> PathBuf {
    let dir = std::env::temp_dir().join(format!("qa-supervisor-test-{label}"));
    let _ = std::fs::remove_dir_all(&dir);
    std::fs::create_dir_all(&dir).expect("create scratch dir");
    dir
}

const LONG: Duration = Duration::from_secs(600);

// ---------------------------------------------------------------------------
// 1. spawn + stop (AC-10)
// ---------------------------------------------------------------------------

#[test]
fn spawn_then_stop_kills_and_untracks_child() {
    let sup = Supervisor::new();
    let id = sup
        .spawn(sleep_spec(30), Timeout::new(LONG).unwrap())
        .expect("spawn");
    let pid = sup.pid(id).expect("pid of tracked child");
    assert_eq!(sup.healthcheck(id), Health::Running, "child must run");

    assert_eq!(
        sup.stop(id).expect("stop"),
        StopOutcome::Killed,
        "stop must report the tree was killed"
    );
    assert_eq!(sup.healthcheck(id), Health::Unknown, "stop untracks");
    let deadline = Instant::now() + Duration::from_secs(5);
    assert!(
        !wait_until(deadline, || pid_alive(pid)),
        "pid {pid} must be dead after stop"
    );
    // Idempotent per id (mutation card step 4): a repeated stop touches nothing.
    assert_eq!(sup.stop(id).expect("stop again"), StopOutcome::AlreadyExited);
    assert_eq!(sup.tracked_len(), 0);
}

// ---------------------------------------------------------------------------
// 2. mandatory timeout kills the tree, grandchild included (AC-11, Q-05)
// ---------------------------------------------------------------------------

#[test]
fn timeout_kills_tree_including_grandchild() {
    let dir = scratch_dir("timeout");
    let sup = Supervisor::new();
    let timeout = Timeout::new(Duration::from_millis(500)).unwrap();
    let id = sup
        .spawn(tree_spec(30, &dir, "timeout"), timeout)
        .expect("spawn tree parent");
    let child_pid = sup.pid(id).expect("child pid");

    // Wait for the helper to publish the grandchild pid.
    let pidfile = dir.join("grandchild-timeout.pid");
    let deadline = Instant::now() + Duration::from_secs(5);
    assert!(
        wait_until(deadline, || pidfile.exists()),
        "helper must publish the grandchild pid file"
    );
    let grandchild_pid: u32 = std::fs::read_to_string(&pidfile)
        .expect("read pidfile")
        .trim()
        .parse()
        .expect("parse grandchild pid");

    // The mandatory timeout must fire even though the child would run 30s.
    let started = Instant::now();
    let outcome = sup
        .wait_timeout(id, timeout)
        .expect("wait_timeout");
    assert!(
        matches!(outcome, WaitOutcome::TimedOut),
        "expected TimedOut, got {outcome:?}"
    );
    assert!(
        started.elapsed() < Duration::from_secs(5),
        "timeout kill must not block on the 30s sleep"
    );

    // Tree-kill evidence: BOTH the tracked child and the untracked grandchild
    // are dead at OS level (§13 Q-05: kill the whole tree, not just the child).
    let deadline = Instant::now() + Duration::from_secs(10);
    assert!(
        wait_until(deadline, || !pid_alive(child_pid)),
        "tracked child pid {child_pid} must die with the tree"
    );
    assert!(
        wait_until(deadline, || !pid_alive(grandchild_pid)),
        "grandchild pid {grandchild_pid} must die with the tree"
    );

    // The timeout itself is validated at construction (BR-1): zero is refused,
    // so "no timeout" is not representable.
    assert!(Timeout::new(Duration::ZERO).is_none());
}

// ---------------------------------------------------------------------------
// 3. stop_all idempotent (AC-12)
// ---------------------------------------------------------------------------

#[test]
fn stop_all_is_idempotent() {
    let sup = Supervisor::new();
    let a = sup
        .spawn(sleep_spec(30), Timeout::new(LONG).unwrap())
        .expect("spawn a");
    let b = sup
        .spawn(sleep_spec(30), Timeout::new(LONG).unwrap())
        .expect("spawn b");
    let pid_a = sup.pid(a).expect("pid a");
    let pid_b = sup.pid(b).expect("pid b");

    sup.stop_all().expect("first stop_all");
    assert_eq!(sup.tracked_len(), 0);

    // Second call on an empty registry: safe no-op, Ok, no panic.
    sup.stop_all().expect("second stop_all must be a no-op");
    assert_eq!(sup.tracked_len(), 0);

    // Both children died at OS level.
    let deadline = Instant::now() + Duration::from_secs(10);
    assert!(wait_until(deadline, || !pid_alive(pid_a)), "a dead");
    assert!(wait_until(deadline, || !pid_alive(pid_b)), "b dead");

    // A fresh empty supervisor also tolerates stop_all.
    Supervisor::new().stop_all().expect("empty stop_all");
}

// ---------------------------------------------------------------------------
// 4. no process leak after drop (§7.2, AC-13)
// ---------------------------------------------------------------------------

#[test]
fn drop_leaves_no_orphan_process() {
    let dir = scratch_dir("drop");
    let sup = Supervisor::new();
    let id = sup
        .spawn(tree_spec(30, &dir, "drop"), Timeout::new(LONG).unwrap())
        .expect("spawn tree");
    let child_pid = sup.pid(id).expect("child pid");
    let pidfile = dir.join("grandchild-drop.pid");
    let deadline = Instant::now() + Duration::from_secs(5);
    assert!(
        wait_until(deadline, || pidfile.exists()),
        "helper must publish the grandchild pid file"
    );
    let grandchild_pid: u32 = std::fs::read_to_string(&pidfile)
        .expect("read pidfile")
        .trim()
        .parse()
        .expect("parse grandchild pid");

    // Drop WITHOUT stop/stop_all: the guard must kill the whole tree.
    drop(sup);

    let deadline = Instant::now() + Duration::from_secs(10);
    assert!(
        wait_until(deadline, || !pid_alive(child_pid)),
        "tracked child pid {child_pid} must not survive drop (§7.2)"
    );
    assert!(
        wait_until(deadline, || !pid_alive(grandchild_pid)),
        "grandchild pid {grandchild_pid} must not survive drop (§7.2)"
    );
}