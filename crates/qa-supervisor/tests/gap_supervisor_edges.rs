//! Gap tests (full-system-review-20261217): qa-supervisor spawn-failure and concurrent-stop edges.

use std::sync::{Arc, Barrier};
use std::thread;
use std::time::{Duration, Instant};

use qa_supervisor::{StopOutcome, Supervisor, Timeout, WaitOutcome};

fn helper() -> &'static str {
    env!("CARGO_BIN_EXE_sup_helper")
}

fn sleep_spec(secs: u64) -> (String, Vec<String>) {
    (helper().to_string(), vec!["sleep".into(), secs.to_string()])
}

fn long_timeout() -> Timeout {
    Timeout::new(Duration::from_secs(600)).expect("600s timeout")
}

#[test]
fn spawn_failure_registers_nothing_and_does_not_consume_a_slot() {
    let sup = Supervisor::new();
    let missing = ("qa-supervisor-no-such-binary-xyz".to_string(), Vec::new());
    let err = sup
        .spawn(missing, Timeout::new(Duration::from_secs(1)).unwrap())
        .expect_err("missing binary must fail");
    assert_eq!(err.kind(), std::io::ErrorKind::NotFound);
    assert_eq!(sup.tracked_len(), 0, "a failed spawn must not stay tracked");
    sup.stop_all().expect("stop_all on empty registry");
    let id = sup
        .spawn(sleep_spec(30), long_timeout())
        .expect("subsequent spawn works");
    assert_eq!(sup.stop(id).expect("stop"), StopOutcome::Killed);
    assert_eq!(sup.tracked_len(), 0);
}

#[test]
fn wait_timeout_unknown_id_reports_not_found() {
    let sup = Supervisor::new();
    let err = sup
        .wait_timeout(9_999, Timeout::new(Duration::from_millis(50)).unwrap())
        .expect_err("unknown id must error");
    assert_eq!(err.kind(), std::io::ErrorKind::NotFound);
}

#[test]
fn concurrent_stop_from_two_handles_yields_one_winner() {
    let sup = Supervisor::new();
    let id = sup.spawn(sleep_spec(30), long_timeout()).expect("spawn");
    let first = sup.handle();
    let second = sup.handle();
    let barrier = Arc::new(Barrier::new(2));
    let b1 = Arc::clone(&barrier);
    let t1 = thread::spawn(move || {
        b1.wait();
        first.stop(id)
    });
    let b2 = Arc::clone(&barrier);
    let t2 = thread::spawn(move || {
        b2.wait();
        second.stop(id)
    });
    let r1 = t1.join().expect("thread1").expect("stop1");
    let r2 = t2.join().expect("thread2").expect("stop2");
    let killed = [r1, r2]
        .iter()
        .filter(|o| **o == StopOutcome::Killed)
        .count();
    let already = [r1, r2]
        .iter()
        .filter(|o| **o == StopOutcome::AlreadyExited)
        .count();
    assert_eq!(
        (killed, already),
        (1, 1),
        "exactly one stop must win, got {r1:?}/{r2:?}"
    );
    assert_eq!(sup.tracked_len(), 0);
}

#[test]
fn natural_exit_then_drop_is_clean() {
    let sup = Supervisor::new();
    let id = sup
        .spawn(sleep_spec(0), long_timeout())
        .expect("spawn short child");
    let outcome = sup
        .wait_timeout(id, Timeout::new(Duration::from_secs(5)).unwrap())
        .expect("wait");
    assert!(
        matches!(outcome, WaitOutcome::Exited(_)),
        "short child must exit normally, got {outcome:?}"
    );
    let started = Instant::now();
    drop(sup);
    assert!(
        started.elapsed() < Duration::from_secs(5),
        "drop after natural exit must not hang"
    );
}
