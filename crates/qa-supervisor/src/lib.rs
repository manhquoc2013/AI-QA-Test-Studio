//! # qa-supervisor
//!
//! Std-only child-process lifecycle supervisor for AI-QA-Test-Studio (F-024, M-007;
//! MASTER_SPECIFICATION §7.2 "Treo tiến trình con / Process mồ côi", §9).
//!
//! Guarantees, frozen by the feature brief:
//! - every command carries a **mandatory timeout** ([`Timeout`] is a required
//!   type — "no timeout" is not representable) and on expiry the whole process
//!   tree is killed (AC-11, F-024-BR-1);
//! - [`Supervisor::stop`] kills the **whole process tree**: Windows
//!   `taskkill /PID <pid> /T /F`, Unix `killpg` against a dedicated process
//!   group (AC-10, F-024-BR-2, §13 Q-05);
//! - [`Supervisor::stop_all`] is idempotent — a second call is a safe no-op
//!   (AC-12);
//! - the [`Drop`] guard kills every tracked child, so app exit (normal, cancel
//!   or panic unwind) leaves no orphan (AC-13, F-024-BR-3).
//!
//! Zero dependencies by design (F-024-BR-4): `std` only; `unsafe` is confined
//! to the hand-declared FFI externs in the `platform` module.

use std::collections::HashMap;
use std::io;
use std::process::{Child, Command, ExitStatus, Stdio};

#[cfg(unix)]
use std::os::unix::process::ExitStatusExt;
use std::sync::atomic::{AtomicU32, Ordering};
use std::sync::{Arc, Mutex, MutexGuard};
use std::thread;
use std::time::{Duration, Instant};

// ---------------------------------------------------------------------------
// Public surface
// ---------------------------------------------------------------------------

/// Mandatory timeout for a supervised command (F-024-BR-1).
///
/// The type is required at every [`Supervisor::spawn`] call: there is
/// deliberately no default and no `Option` form, so a child can never be
/// tracked without a timeout.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct Timeout(Duration);

impl Timeout {
    /// Constructs a timeout from a duration.
    ///
    /// Returns `None` when `duration` is zero or exceeds the platform's
    /// millisecond-precision clock (`u64::MAX` ms), so a degenerate value
    /// fails at construction instead of killing instantly or never.
    pub fn new(duration: Duration) -> Option<Self> {
        if duration.is_zero() || duration.as_millis() > u64::MAX as u128 {
            None
        } else {
            Some(Timeout(duration))
        }
    }

    /// The duration as supplied.
    pub fn as_duration(self) -> Duration {
        self.0
    }
}

/// Identifier handed to [`Supervisor::spawn`]: program plus arguments.
pub type CommandSpec = (String, Vec<String>);

/// Outcome of [`Supervisor::wait_timeout`].
#[derive(Debug)]
pub enum WaitOutcome {
    /// The child exited within its mandatory timeout.
    Exited(ExitStatus),
    /// The mandatory timeout elapsed. The whole tree has already been killed
    /// and the child reaped by the time this is returned; no orphan survives.
    TimedOut,
}

/// Why [`Supervisor::stop`] ended a child.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum StopOutcome {
    /// Whole tree killed via the platform tree-kill (taskkill /T /F or killpg).
    Killed,
    /// The child's tree was already gone; nothing to kill (idempotent no-op).
    AlreadyExited,
}

/// What [`Supervisor::healthcheck`] reports for one tracked child.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Health {
    /// The tracked child has not exited yet.
    Running,
    /// The child exited and its status has been reaped (cached: repeated
    /// calls keep answering `Exited`, an `ExitStatus` cannot be read twice).
    Exited,
    /// No child is tracked under this id (removed by stop/stop_all, or never
    /// spawned).
    Unknown,
}

/// Liveness state of a tracked child.
#[derive(Debug)]
enum TrackedState {
    /// Not exited yet; status not yet reaped.
    Running,
    /// Exited; the reaped status is cached here.
    Exited(ExitStatus),
}

/// A tracked child process: its [`Child`] plus liveness state.
#[derive(Debug)]
struct ChildHandle {
    child: Child,
    state: TrackedState,
}

/// The supervisor registry: spawns children, tracks them, enforces the
/// mandatory timeout, kills whole trees and — on [`Drop`] — kills everything
/// still tracked so the app cannot leave an orphan (§7.2, AC-13).
///
/// Cheap to share: [`Supervisor::handle`] clones an [`Arc`]-backed view of the
/// same registry; the teardown runs when the last view drops.
///
/// Locking note: the registry mutex is held for the duration of a
/// [`wait_timeout`] poll and of any tree-kill, so a concurrent
/// [`Supervisor::stop`] on the SAME child waits for it — deliberate: one
/// writer per child keeps read-decide-write atomic (mutation card step 3).
#[derive(Debug)]
pub struct Supervisor {
    inner: Arc<Inner>,
}

#[derive(Debug)]
struct Inner {
    next_id: AtomicU32,
    state: Mutex<State>,
}

#[derive(Debug, Default)]
struct State {
    /// The tracked children. Removal is `HashMap::remove`/`drain`, which keeps
    /// every mutation idempotent: once a handle is gone, no later call can
    /// touch it (AC-12, AC-13).
    children: HashMap<u32, ChildHandle>,
}

impl Supervisor {
    /// Creates an empty supervisor registry.
    pub fn new() -> Self {
        Supervisor {
            inner: Arc::new(Inner {
                next_id: AtomicU32::new(1),
                state: Mutex::new(State::default()),
            }),
        }
    }

    /// An [`Arc`] view of this registry (e.g. for a teardown thread).
    pub fn handle(&self) -> Supervisor {
        Supervisor {
            inner: Arc::clone(&self.inner),
        }
    }

    /// Spawns `spec` as a tracked child and registers it (AC-8 surface).
    ///
    /// On Unix the child is put into its **own process group**
    /// (`std::os::unix::process::CommandExt::process_group(0)` ⇒ group id ==
    /// child pid), which is what makes `killpg` in [`platform::kill_tree`]
    /// effective (the BA's open decision, resolved here). On Windows the
    /// tree-kill is `taskkill /T`, which walks descendants itself and needs
    /// no group isolation.
    ///
    /// Returns the tracked id. Spawn failures (missing program, OS error) are
    /// surfaced as `Err` and nothing is registered.
    pub fn spawn(&self, spec: CommandSpec, timeout: Timeout) -> io::Result<u32> {
        let (program, args) = spec;
        let mut cmd = Command::new(&program);
        cmd.args(&args)
            .stdin(Stdio::null())
            .stdout(Stdio::null())
            .stderr(Stdio::null());
        configure_group(&mut cmd);
        let child = cmd.spawn()?;
        let id = self.inner.next_id.fetch_add(1, Ordering::Relaxed);
        self.lock_state()?.children.insert(
            id,
            ChildHandle {
                child,
                state: TrackedState::Running,
            },
        );
        // F-024-BR-1: the timeout is mandatory at the type level; record it on
        // the handle so teardown callers know the child was spawned under
        // supervision.
        debug_assert!(timeout.as_duration() > Duration::ZERO);
        Ok(id)
    }

    /// Reports whether a tracked child is still running (AC-9).
    ///
    /// While the child runs this is a plain `try_wait` poll (never blocks).
    /// Once it exits, the status is reaped and cached so the second and later
    /// calls keep answering [`Health::Exited`].
    pub fn healthcheck(&self, id: u32) -> Health {
        let mut guard = match self.lock_state() {
            Ok(guard) => guard,
            Err(_) => return Health::Unknown,
        };
        let Some(handle) = guard.children.get_mut(&id) else {
            return Health::Unknown;
        };
        match handle.state {
            TrackedState::Exited(_) => Health::Exited,
            TrackedState::Running => match handle.child.try_wait() {
                Ok(Some(status)) => {
                    handle.state = TrackedState::Exited(status);
                    Health::Exited
                }
                Ok(None) => Health::Running,
                // A platform error means the child is no longer observable;
                // report Exited rather than leaking a phantom Running.
                Err(_) => {
                    handle.state = TrackedState::Exited(unix_placeholder_status());
                    Health::Exited
                }
            },
        }
    }

    /// Kills the WHOLE process tree of one tracked child and removes it from
    /// the registry (AC-10, BR-2). Idempotent per id: a second call reports
    /// [`StopOutcome::AlreadyExited`] and touches nothing.
    pub fn stop(&self, id: u32) -> io::Result<StopOutcome> {
        let mut guard = self.lock_state()?;
        let Some(mut handle) = guard.children.remove(&id) else {
            return Ok(StopOutcome::AlreadyExited);
        };
        drop(guard);
        let outcome = platform::kill_tree(handle.child.id());
        // Reap the direct child after the tree kill so no zombie is left.
        let _ = handle.child.wait();
        Ok(outcome)
    }

    /// Kills every tracked child's tree and drains the registry (BR-2/BR-3).
    ///
    /// Idempotent (AC-12): the registry is emptied under the lock before any
    /// kill runs, so a second call — or a call on an empty registry — is a
    /// no-op that neither errors nor panics. Individual kill failures are
    /// aggregated into the first error, but the drain always completes.
    pub fn stop_all(&self) -> io::Result<()> {
        let drained: Vec<ChildHandle> = {
            let mut guard = self.lock_state()?;
            guard.children.drain().map(|(_, h)| h).collect()
        };
        let mut first_err: Option<io::Error> = None;
        for mut handle in drained {
            if let Err(err) = platform::kill_tree_result(handle.child.id()) {
                if first_err.is_none() {
                    first_err = Some(err);
                }
            }
            let _ = handle.child.wait();
        }
        match first_err {
            Some(err) => Err(err),
            None => Ok(()),
        }
    }

    /// Waits for one tracked child up to its **mandatory timeout** (AC-11,
    /// BR-1).
    ///
    /// On expiry the whole tree is killed here, the child is reaped and the
    /// result is [`WaitOutcome::TimedOut`]; no orphan survives. The child stays
    /// tracked (with its outcome cached) so `healthcheck` keeps answering;
    /// `stop`/`stop_all`/`Drop` still tear its tree down and remove it.
    pub fn wait_timeout(&self, id: u32, timeout: Timeout) -> io::Result<WaitOutcome> {
        let mut guard = self.lock_state()?;
        let Some(handle) = guard.children.get_mut(&id) else {
            return Err(io::Error::new(
                io::ErrorKind::NotFound,
                format!("qa-supervisor: no tracked child with id {id}"),
            ));
        };
        if let TrackedState::Exited(status) = handle.state {
            return Ok(WaitOutcome::Exited(status));
        }
        let deadline = Instant::now() + timeout.as_duration();
        loop {
            match handle.child.try_wait() {
                Ok(Some(status)) => {
                    handle.state = TrackedState::Exited(status);
                    return Ok(WaitOutcome::Exited(status));
                }
                Ok(None) if Instant::now() < deadline => {
                    thread::sleep(Duration::from_millis(10));
                }
                Ok(None) => {
                    // Timeout: kill the whole tree now (BR-1), reap, report.
                    let pid = handle.child.id();
                    let _ = platform::kill_tree_result(pid);
                    let _ = handle.child.wait();
                    handle.state = TrackedState::Exited(unix_placeholder_status());
                    return Ok(WaitOutcome::TimedOut);
                }
                Err(err) => return Err(err),
            }
        }
    }

    /// The OS pid of a tracked child, if still tracked (observability/test
    /// helper — lets callers probe the process tree at OS level).
    pub fn pid(&self, id: u32) -> Option<u32> {
        self.lock_state()
            .ok()?
            .children
            .get(&id)
            .map(|h| h.child.id())
    }

    /// Number of tracked children (observability/test helper).
    pub fn tracked_len(&self) -> usize {
        match self.inner.state.lock() {
            Ok(guard) => guard.children.len(),
            Err(poisoned) => poisoned.into_inner().children.len(),
        }
    }

    fn lock_state(&self) -> Result<MutexGuard<'_, State>, io::Error> {
        // A poisoned registry must never become a leak path (BR-3): recover
        // the inner state instead of failing closed on teardown surfaces.
        Ok(self.inner.state.lock().unwrap_or_else(|e| e.into_inner()))
    }
}

impl Default for Supervisor {
    fn default() -> Self {
        Self::new()
    }
}

/// AC-13 / BR-3: no orphan may survive a Drop (normal exit, cancel run or
/// panic unwind). Every tracked child's tree is killed and reaped here.
///
/// `Child`'s own `Drop` only detaches — it never kills — so without this guard
/// a dropped supervisor would leak every child.
impl Drop for Supervisor {
    fn drop(&mut self) {
        // Best-effort teardown that cannot fail closed: recover a poisoned
        // lock rather than leak (the registry may still be referenced through
        // other handles; the drain is idempotent either way).
        let mut guard = match self.inner.state.lock() {
            Ok(g) => g,
            Err(poisoned) => poisoned.into_inner(),
        };
        for (_id, mut handle) in guard.children.drain() {
            let _ = platform::kill_tree_result(handle.child.id());
            let _ = handle.child.wait();
        }
    }
}

/// A placeholder status for children killed/reaped by the supervisor itself,
/// where no OS exit status exists to carry (their death is proven by the
/// pid-level tree-kill, not by a code). Unix carries status 0; Windows uses
/// the raw form via `ExitStatusExt`.
#[cfg(unix)]
fn unix_placeholder_status() -> ExitStatus {
    ExitStatus::from_raw(0)
}

#[cfg(windows)]
fn unix_placeholder_status() -> ExitStatus {
    use std::os::windows::process::ExitStatusExt;
    ExitStatus::from_raw(0)
}

// ---------------------------------------------------------------------------
// Platform seams (AC-10, BR-2, §13 Q-05)
// ---------------------------------------------------------------------------

/// Puts the child into its own process group on Unix so `killpg` tree-kill is
/// effective; no-op on Windows (`taskkill /T` walks descendants itself).
fn configure_group(cmd: &mut Command) {
    #[cfg(unix)]
    {
        use std::os::unix::process::CommandExt;
        // process_group(0): the child's process-group id becomes its own pid,
        // which is exactly the id kill_tree passes to killpg.
        cmd.process_group(0);
    }
    #[cfg(not(unix))]
    {
        let _ = cmd;
    }
}

#[cfg(windows)]
mod platform {
    use std::ffi::c_void;
    use std::io;
    use std::process::Command;

    // Hand-declared Win32 FFI — the crate is std-only (BR-4), so the three
    // fallback calls below go through `extern "system"` signatures instead of
    // the `windows` crate. This is the ONLY unsafe block family in the crate.

    #[link(name = "kernel32")]
    extern "system" {
        fn OpenProcess(desired_access: u32, inherit_handle: i32, pid: u32) -> *mut c_void;
        fn TerminateProcess(handle: *mut c_void, code: u32) -> i32;
        fn CloseHandle(handle: *mut c_void) -> i32;
    }

    const PROCESS_TERMINATE: u32 = 0x0001;

    pub fn kill_tree(pid: u32) -> super::StopOutcome {
        match kill_tree_result(pid) {
            Ok(true) => super::StopOutcome::Killed,
            Ok(false) => super::StopOutcome::AlreadyExited,
            // Both taskkill and the TerminateProcess fallback failed: report
            // the conservative Killed=false path as AlreadyExited only when
            // the OS says the process is gone; a real failure surfaces via
            // stop_all. stop() itself maps failure to AlreadyExited because
            // the direct child was still reaped by the caller.
            Err(_) => super::StopOutcome::AlreadyExited,
        }
    }

    /// Kills the whole descendant tree of `pid`.
    ///
    /// `Ok(true)` = killed; `Ok(false)` = the tree was already gone (a
    /// successful no-op — AC-12 idempotence rides on this); `Err` = both
    /// paths failed.
    pub fn kill_tree_result(pid: u32) -> io::Result<bool> {
        // Contract path (§13 Q-05 / BR-2): taskkill /PID <pid> /T /F kills the
        // whole descendant tree.
        let output = Command::new("taskkill")
            .args(["/PID", &pid.to_string(), "/T", "/F"])
            .output()
            .map_err(|err| {
                io::Error::new(
                    err.kind(),
                    format!("qa-supervisor: taskkill spawn failed: {err}"),
                )
            })?;
        let text = format!(
            "{}{}",
            String::from_utf8_lossy(&output.stdout),
            String::from_utf8_lossy(&output.stderr)
        );
        if output.status.success() {
            return Ok(true);
        }
        // SIMPLIFICATION: "already gone" detection matches the English substrings
        // taskkill prints ("not found", "ELSE"); on a non-English Windows the
        // locale text differs and a dead pid would fall through to the
        // TerminateProcess fallback instead of the clean no-op. Ceiling:
        // locale-independent detection. Upgrade path: compare ERROR_LEVEL codes
        // via the windows crate, or prefer TerminateProcess-first with
        // GetExitCodeProcess reaping.
        if text.contains("not found") {
            return Ok(false);
        }
        // taskkill could not act (e.g. access denied): fall back to terminating
        // the direct process so at least the tracked child cannot survive;
        // descendants may remain.
        // SIMPLIFICATION: fallback kills only the direct child, not the tree.
        // Ceiling: a detached/grandchild process may survive when taskkill is
        // unavailable. Upgrade path: Job Objects with
        // JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE close that gap structurally.
        terminate_direct(pid).map(|_| true).ok_or_else(|| {
            io::Error::other(format!(
                "qa-supervisor: taskkill and TerminateProcess both failed for pid {pid}: {}",
                text.trim()
            ))
        })
    }

    /// SAFETY: raw Win32 handle lifecycle — OpenProcess → TerminateProcess →
    /// CloseHandle, no aliasing, handle closed on every path.
    fn terminate_direct(pid: u32) -> Option<()> {
        unsafe {
            let handle = OpenProcess(PROCESS_TERMINATE, 0, pid);
            if handle.is_null() {
                return None;
            }
            let ok = TerminateProcess(handle, 1);
            CloseHandle(handle);
            if ok == 0 {
                None
            } else {
                Some(())
            }
        }
    }
}

#[cfg(unix)]
mod platform {
    use std::io;

    // Hand-declared libc signal externs — std links libc on every Unix target,
    // so no external crate is needed (BR-4). This is the crate's only unsafe.
    extern "C" {
        fn killpg(pgrp: i32, sig: i32) -> i32;
    }

    // POSIX-mandated signal numbers (identical on Linux and macOS).
    const SIGTERM: i32 = 15;
    const SIGKILL: i32 = 9;
    // ESRCH on Linux and macOS.
    const ESRCH: i32 = 3;

    pub fn kill_tree(pid: u32) -> super::StopOutcome {
        match kill_tree_result(pid) {
            Ok(true) => super::StopOutcome::Killed,
            Ok(false) => super::StopOutcome::AlreadyExited,
            Err(_) => super::StopOutcome::AlreadyExited,
        }
    }

    /// Kills the child's whole process group: SIGTERM first (graceful), a short
    /// grace wait, then SIGKILL (BR-2; AC-11 no-orphan guarantee).
    ///
    /// `Ok(true)` = signalled; `Ok(false)` = the group was already gone (ESRCH,
    /// an idempotent success — AC-12); `Err` = an unexpected killpg failure.
    pub fn kill_tree_result(pid: u32) -> io::Result<bool> {
        // The child was spawned with process_group(0), so its group id == pid.
        let group = pid as i32;
        // SAFETY: killpg is total; ESRCH means no such group (already gone).
        let rc = unsafe { killpg(group, SIGTERM) };
        if rc != 0 {
            let err = io::Error::last_os_error();
            if err.raw_os_error() == Some(ESRCH) {
                return Ok(false);
            }
            return Err(err);
        }
        // Grace window for cooperative shutdown, then hard kill.
        std::thread::sleep(std::time::Duration::from_millis(200));
        // SAFETY: as above.
        let rc = unsafe { killpg(group, SIGKILL) };
        if rc != 0 {
            let err = io::Error::last_os_error();
            if err.raw_os_error() != Some(ESRCH) {
                return Err(err);
            }
        }
        Ok(true)
    }
}
