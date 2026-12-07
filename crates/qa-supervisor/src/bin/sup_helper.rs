//! Test helper process for `tests/supervisor_lifecycle.rs` (F-024).
//!
//! Not part of the public surface — a std-only process the integration tests
//! spawn as the tracked child, and (in `parent` mode) as the parent of a
//! grandchild, so tree-kill can be observed at OS level.
//!
//! Usage:
//! - `sup_helper parent <seconds> <pidfile>` — spawn a `sleep` grandchild,
//!   write the grandchild's pid to `<pidfile>`, then stay alive as long as the
//!   grandchild.
//! - `sup_helper sleep <seconds>` — sleep, then exit 0.

use std::env;
use std::process::{Command, Stdio};
use std::thread;
use std::time::Duration;

fn main() {
    let args: Vec<String> = env::args().skip(1).collect();
    match args.first().map(String::as_str) {
        Some("parent") => {
            let secs = args
                .get(1)
                .and_then(|s| s.parse::<u64>().ok())
                .unwrap_or(30);
            let pidfile = args.get(2).cloned().expect("parent mode needs <pidfile>");
            let me = env::current_exe().expect("current_exe");
            let mut child = Command::new(me)
                .args(["sleep", &secs.to_string()])
                .stdin(Stdio::null())
                .stdout(Stdio::null())
                .stderr(Stdio::null())
                .spawn()
                .expect("spawn grandchild");
            // Publish the grandchild pid so the test can probe it directly.
            std::fs::write(&pidfile, child.id().to_string())
                .expect("write grandchild pid file");
            // Stay alive as long as the grandchild: this is the "tree".
            let _ = child.wait();
        }
        Some("sleep") => {
            let secs = args
                .get(1)
                .and_then(|s| s.parse::<u64>().ok())
                .unwrap_or(30);
            thread::sleep(Duration::from_secs(secs));
        }
        _ => {
            eprintln!("usage: sup_helper <parent|sleep> [seconds] [pidfile]");
            std::process::exit(2);
        }
    }
}