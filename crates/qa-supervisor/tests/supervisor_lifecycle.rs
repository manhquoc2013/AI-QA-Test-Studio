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
use std::sync::mpsc;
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
    assert_eq!(
        sup.stop(id).expect("stop again"),
        StopOutcome::AlreadyExited
    );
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
    let outcome = sup.wait_timeout(id, timeout).expect("wait_timeout");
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

// ---------------------------------------------------------------------------
// 4b. review regressions: arc-handle drop, reaped-pid stop, lock-free wait,
//     timeout overflow, failed-status placeholder
// ---------------------------------------------------------------------------

#[test]
fn dropping_cloned_handle_does_not_kill_child() {
    let sup = Supervisor::new();
    let id = sup
        .spawn(sleep_spec(30), Timeout::new(LONG).unwrap())
        .expect("spawn");
    let pid = sup.pid(id).expect("pid");
    let clone = sup.handle();
    drop(clone);
    // Give a wrongly-placed teardown time to fire before asserting liveness.
    thread::sleep(Duration::from_millis(200));
    assert_eq!(
        sup.tracked_len(),
        1,
        "dropping a cloned handle must not drain the registry"
    );
    assert_eq!(
        sup.healthcheck(id),
        Health::Running,
        "child must keep running"
    );
    assert!(
        pid_alive(pid),
        "pid {pid} must survive dropping a cloned handle"
    );
    assert_eq!(sup.stop(id).expect("stop"), StopOutcome::Killed);
}

#[test]
fn dropping_original_while_clone_lives_keeps_child_alive() {
    let sup = Supervisor::new();
    let id = sup
        .spawn(sleep_spec(30), Timeout::new(LONG).unwrap())
        .expect("spawn");
    let pid = sup.pid(id).expect("pid");
    let clone = sup.handle();
    drop(sup);
    thread::sleep(Duration::from_millis(200));
    assert_eq!(clone.tracked_len(), 1);
    assert!(
        pid_alive(pid),
        "last handle still alive: pid {pid} must not be torn down yet"
    );
    assert_eq!(clone.stop(id).expect("stop"), StopOutcome::Killed);
    let deadline = Instant::now() + Duration::from_secs(5);
    while Instant::now() < deadline && pid_alive(pid) {
        thread::sleep(Duration::from_millis(50));
    }
    assert!(
        !pid_alive(pid),
        "child must die when stopped through the last handle"
    );
}

#[test]
fn stop_on_exited_child_is_noop_and_does_not_touch_reaped_pid() {
    let sup = Supervisor::new();
    let id = sup
        .spawn(
            (helper().to_string(), vec!["sleep".into(), "0".into()]),
            Timeout::new(LONG).unwrap(),
        )
        .expect("spawn short child");
    let pid = sup.pid(id).expect("pid");
    let deadline = Instant::now() + Duration::from_secs(5);
    assert!(
        wait_until(deadline, || sup.healthcheck(id) == Health::Exited),
        "short child must exit and be reaped by healthcheck"
    );
    // The child is already reaped: stop must report AlreadyExited and must
    // not issue a tree-kill against the (possibly reused) pid.
    assert_eq!(
        sup.stop(id).expect("stop on exited child"),
        StopOutcome::AlreadyExited
    );
    assert_eq!(sup.tracked_len(), 0);
    assert!(!pid_alive(pid), "reaped pid {pid} must stay dead");
}

#[test]
fn stop_all_on_exited_children_is_noop() {
    let sup = Supervisor::new();
    let id = sup
        .spawn(
            (helper().to_string(), vec!["sleep".into(), "0".into()]),
            Timeout::new(LONG).unwrap(),
        )
        .expect("spawn short child");
    let deadline = Instant::now() + Duration::from_secs(5);
    assert!(
        wait_until(deadline, || sup.healthcheck(id) == Health::Exited),
        "short child must exit and be reaped"
    );
    sup.stop_all()
        .expect("stop_all on exited child must be a no-op");
    assert_eq!(sup.tracked_len(), 0);
}

#[test]
fn wait_timeout_does_not_block_stop() {
    let sup = Supervisor::new();
    let id = sup
        .spawn(sleep_spec(30), Timeout::new(LONG).unwrap())
        .expect("spawn");
    let pid = sup.pid(id).expect("pid");
    let waiter = sup.handle();
    let (tx, rx) = mpsc::channel();
    let waiter_thread = thread::spawn(move || {
        let res = waiter.wait_timeout(id, Timeout::new(Duration::from_secs(3)).unwrap());
        let _ = tx.send(res.is_ok());
    });
    // Let the waiter enter its polling loop while the child keeps running.
    thread::sleep(Duration::from_millis(150));
    let started = Instant::now();
    let outcome = sup.stop(id).expect("stop while wait_timeout is waiting");
    let elapsed = started.elapsed();
    assert_eq!(outcome, StopOutcome::Killed);
    assert!(
        elapsed < Duration::from_secs(2),
        "stop blocked for {elapsed:?} behind wait_timeout's polling"
    );
    // The waiter must notice the untracked child and return promptly.
    assert!(
        rx.recv_timeout(Duration::from_secs(2)).is_ok(),
        "wait_timeout must return once the child is stopped"
    );
    waiter_thread.join().expect("wait thread");
    let deadline = Instant::now() + Duration::from_secs(5);
    while Instant::now() < deadline && pid_alive(pid) {
        thread::sleep(Duration::from_millis(50));
    }
    assert!(!pid_alive(pid), "child dead after stop");
}

#[test]
fn timeout_rejects_overflow_and_huge_timeout_does_not_panic() {
    assert!(Timeout::new(Duration::MAX).is_none());
    let huge = Timeout::new(Duration::from_millis(u64::MAX)).expect("u64::MAX ms is the limit");
    let sup = Supervisor::new();
    let id = sup
        .spawn(
            (helper().to_string(), vec!["sleep".into(), "0".into()]),
            huge,
        )
        .expect("spawn short child");
    // checked_add(deadline) must either accept it (child exits normally) or
    // reject it cleanly — never panic on Instant + Duration.
    match sup.wait_timeout(id, huge) {
        Ok(_) => {}
        Err(err) if err.kind() == std::io::ErrorKind::InvalidInput => {}
        Err(err) => panic!("unexpected wait_timeout error for huge timeout: {err}"),
    }
}

#[test]
fn timed_out_child_is_exited_non_success_and_stop_skips_kill() {
    let sup = Supervisor::new();
    let id = sup
        .spawn(sleep_spec(30), Timeout::new(LONG).unwrap())
        .expect("spawn");
    let timeout = Timeout::new(Duration::from_millis(200)).unwrap();
    assert!(
        matches!(
            sup.wait_timeout(id, timeout).expect("wait_timeout"),
            WaitOutcome::TimedOut
        ),
        "expected TimedOut"
    );
    // The child stays tracked with its exit cached; a second wait reports the
    // reaped status and it must not look like a successful exit.
    match sup.wait_timeout(id, Timeout::new(Duration::from_secs(5)).unwrap()) {
        Ok(WaitOutcome::Exited(status)) => {
            assert!(!status.success(), "killed child must not report success");
        }
        other => panic!("expected cached Exited status, got {other:?}"),
    }
    // Already reaped: stop must not tree-kill the reaped pid.
    assert_eq!(
        sup.stop(id).expect("stop after timeout"),
        StopOutcome::AlreadyExited
    );
}

#[test]
fn spawn_timeout_is_enforced_even_when_wait_timeout_is_longer() {
    let sup = Supervisor::new();
    let spawn_timeout = Timeout::new(Duration::from_millis(250)).unwrap();
    let id = sup.spawn(sleep_spec(30), spawn_timeout).expect("spawn");
    let pid = sup.pid(id).expect("pid");

    let started = Instant::now();
    let longer_wait = Timeout::new(Duration::from_millis(1500)).unwrap();
    let outcome = sup.wait_timeout(id, longer_wait).expect("wait_timeout");
    let elapsed = started.elapsed();
    assert!(
        matches!(outcome, WaitOutcome::TimedOut),
        "stored spawn timeout must fire, got {outcome:?}"
    );
    assert!(
        elapsed < Duration::from_millis(900),
        "spawn timeout (250ms) must cap the longer wait_timeout (1500ms); waited {elapsed:?}"
    );

    let deadline = Instant::now() + Duration::from_secs(5);
    while Instant::now() < deadline && pid_alive(pid) {
        thread::sleep(Duration::from_millis(50));
    }
    assert!(!pid_alive(pid), "child dead after enforced spawn timeout");
}

#[test]
fn healthcheck_on_live_child_reports_running_and_keeps_it_killable() {
    let sup = Supervisor::new();
    let id = sup
        .spawn(sleep_spec(30), Timeout::new(LONG).unwrap())
        .expect("spawn");
    let pid = sup.pid(id).expect("pid");
    for _ in 0..3 {
        assert_eq!(
            sup.healthcheck(id),
            Health::Running,
            "live child must stay Running across polls"
        );
    }
    assert_eq!(
        sup.stop(id).expect("stop"),
        StopOutcome::Killed,
        "healthcheck must leave the live child killable"
    );
    assert_eq!(sup.healthcheck(id), Health::Unknown, "stop untracks");
    let deadline = Instant::now() + Duration::from_secs(5);
    while Instant::now() < deadline && pid_alive(pid) {
        thread::sleep(Duration::from_millis(50));
    }
    assert!(!pid_alive(pid), "child dead after stop");
}

// ---------------------------------------------------------------------------
// 5. workspace contract (AC-8): workspace member, std-only, full API surface
// ---------------------------------------------------------------------------

/// Pins the manifest facts the `cargo check --workspace --all-targets` gate
/// consumes (AC-8): qa-supervisor is a workspace member, its manifest declares
/// no dependency section (std-only, F-024-BR-4), and lib.rs exposes the four
/// lifecycle functions. The exit-0 half of AC-8 is proven by executing that
/// command itself (wave-2 gate receipt); this test turns red when a member,
/// dependency declaration or API name drifts — the M-005 workspace-contract
/// pattern (crates/qa-core-py/tests/workspace_contract.rs).
#[test]
fn supervisor_is_workspace_member_std_only_with_full_api() {
    let read = |rel: &str| {
        std::fs::read_to_string(
            std::path::Path::new(env!("CARGO_MANIFEST_DIR"))
                .join("..")
                .join("..")
                .join(rel),
        )
        .unwrap_or_else(|e| panic!("must read {rel}: {e}"))
    };

    // Workspace membership: the root manifest lists "crates/qa-supervisor".
    let root = read("Cargo.toml");
    assert!(
        root.contains("\"crates/qa-supervisor\""),
        "root Cargo.toml must list \"crates/qa-supervisor\" as a workspace member"
    );

    // Std-only (F-024-BR-4): no [dependencies] / [dev-dependencies] section
    // declared as a manifest section (comments mentioning the names do not count).
    let manifest = read("crates/qa-supervisor/Cargo.toml");
    for section in ["[dependencies]", "[dev-dependencies]"] {
        let declared = manifest
            .lines()
            .any(|l| l.trim_start().starts_with(section));
        assert!(
            !declared,
            "qa-supervisor must stay std-only ({section} is declared)"
        );
    }

    // API surface: lib.rs exposes spawn / healthcheck / stop / stop_all.
    let lib = read("crates/qa-supervisor/src/lib.rs");
    for name in [
        "pub fn spawn(",
        "pub fn healthcheck(",
        "pub fn stop(",
        "pub fn stop_all(",
    ] {
        assert!(lib.contains(name), "lib.rs must expose {name}");
    }
}

// ---------------------------------------------------------------------------
// 6. suite coverage (AC-14): the four required lifecycle cases are defined
// ---------------------------------------------------------------------------

/// AC-14: the supervisor_lifecycle suite must cover at least spawn+stop,
/// timeout kill, `stop_all` idempotence and no-leak-after-drop. This test pins
/// that coverage in the source of the suite itself; the suite-pass half of
/// AC-14 is the wave-2 gate receipt
/// (`cargo test --manifest-path crates/qa-supervisor/Cargo.toml --test supervisor_lifecycle`).
#[test]
fn lifecycle_suite_covers_spawn_stop_timeout_stop_all_drop() {
    let src = std::fs::read_to_string(
        std::path::Path::new(env!("CARGO_MANIFEST_DIR"))
            .join("tests")
            .join("supervisor_lifecycle.rs"),
    )
    .expect("read supervisor_lifecycle.rs");
    for (case, why) in [
        (
            "spawn_then_stop_kills_and_untracks_child",
            "spawn + stop (AC-10)",
        ),
        (
            "timeout_kills_tree_including_grandchild",
            "timeout tree kill (AC-11)",
        ),
        ("stop_all_is_idempotent", "stop_all idempotence (AC-12)"),
        (
            "drop_leaves_no_orphan_process",
            "no process leak after drop (AC-13)",
        ),
    ] {
        assert!(
            src.contains(&format!("fn {case}()")),
            "suite must define the required case `{case}` ({why})"
        );
    }
}
