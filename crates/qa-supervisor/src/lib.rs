//! # qa-supervisor
//!
//! Std-only child-process lifecycle supervisor for AI-QA-Test-Studio (F-024, M-007;
//! MASTER_SPECIFICATION §7.2 "Treo tiến trình con / Process mồ côi", §9).
//!
//! Guarantees, frozen by the feature brief:
//! - every command carries a **mandatory timeout** ([`Timeout`] is a required
//!   type — "no timeout" is not representable) and on expiry the whole process
//!   tree is killed (AC-11, F-024-BR-1);
//! - [`Supervisor::stop`] kills the **whole process tree** of a still-running
//!   child: Windows `%SystemRoot%\System32\taskkill.exe /PID <pid> /T /F`,
//!   Unix `killpg` against a dedicated process group (AC-10, F-024-BR-2, §13
//!   Q-05); already-reaped children are never passed to the tree-kill;
//! - [`Supervisor::stop_all`] is idempotent — a second call is a safe no-op
//!   (AC-12);
//! - the [`Drop`] guard kills every tracked child when the last
//!   [`Supervisor::handle`] clone drops, so app exit (normal, cancel or panic
//!   unwind) leaves no orphan (AC-13, F-024-BR-3).
//!
//! Zero dependencies by design (F-024-BR-4): `std` only; `unsafe` is confined
//! to the hand-declared FFI externs in the `platform` module.

use std::collections::HashMap;
use std::io;
use std::process::{Child, Command, ExitStatus, Stdio};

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
    /// Mandatory timeout supplied at spawn (F-024-BR-1); `wait_timeout` never
    /// waits past this deadline measured from `spawned_at`, regardless of how
    /// large a timeout the caller passes.
    timeout: Timeout,
    /// When the child was spawned, the origin of the mandatory timeout.
    spawned_at: Instant,
}

/// Per-child shared slot: lets [`Supervisor::wait_timeout`] release the
/// registry mutex while it sleeps/polls and still mutate its own child under a
/// narrow per-child lock.
type ChildSlot = Arc<Mutex<ChildHandle>>;

/// The supervisor registry: spawns children, tracks them, enforces the
/// mandatory timeout, kills whole trees and — when the last [`Arc`] view drops
/// — kills everything still tracked so the app cannot leave an orphan (§7.2,
/// AC-13).
///
/// Cheap to share: [`Supervisor::handle`] clones an [`Arc`]-backed view of the
/// same registry; the teardown runs when the last view drops (via `Inner`'s
/// [`Drop`], not per-handle).
///
/// Locking note: the registry mutex only guards map reads/inserts/removals and
/// is never held across a wait or a kill. Each child has its own mutex held
/// only around a non-blocking `try_wait` or a bounded kill/reap, so
/// `stop`/`stop_all`/`spawn`/`healthcheck` on other children never wait on a
/// sleeping timeout poll.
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
    children: HashMap<u32, ChildSlot>,
}

/// Poll interval and reap grace for a killed child. The grace bounds
/// [`kill_and_reap`] so a kill failure can never block a waiter forever.
const POLL_INTERVAL: Duration = Duration::from_millis(10);
const REAP_GRACE: Duration = Duration::from_secs(2);

/// Locks a child slot, recovering a poisoned mutex the same way the registry
/// does (a poison must not become an orphan/leak path).
fn lock_child(slot: &Mutex<ChildHandle>) -> MutexGuard<'_, ChildHandle> {
    slot.lock().unwrap_or_else(|e| e.into_inner())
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
    /// child pid), which is what makes `killpg` in [`platform::kill_tree_result`]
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
        let spawned_at = Instant::now();
        let child = cmd.spawn()?;
        let id = self.inner.next_id.fetch_add(1, Ordering::Relaxed);
        self.lock_state()?.children.insert(
            id,
            Arc::new(Mutex::new(ChildHandle {
                child,
                state: TrackedState::Running,
                timeout,
                spawned_at,
            })),
        );
        // F-024-BR-1: the mandatory timeout is stored on the handle and
        // enforced by `wait_timeout` as an upper bound from `spawned_at`.
        debug_assert!(timeout.as_duration() > Duration::ZERO);
        Ok(id)
    }

    /// Reports whether a tracked child is still running (AC-9).
    ///
    /// While the child runs this is a plain `try_wait` poll (never blocks).
    /// Once it exits, the status is reaped and cached so the second and later
    /// calls keep answering [`Health::Exited`].
    pub fn healthcheck(&self, id: u32) -> Health {
        let slot = match self.lock_state() {
            Ok(guard) => match guard.children.get(&id) {
                Some(slot) => Arc::clone(slot),
                None => return Health::Unknown,
            },
            Err(_) => return Health::Unknown,
        };
        let mut handle = lock_child(&slot);
        match handle.state {
            TrackedState::Exited(_) => Health::Exited,
            TrackedState::Running => {
                let polled = handle.child.try_wait();
                apply_try_wait(&mut handle.state, polled)
            }
        }
    }

    /// Kills the WHOLE process tree of one tracked child and removes it from
    /// the registry (AC-10, BR-2). Idempotent per id: a second call reports
    /// [`StopOutcome::AlreadyExited`] and touches nothing.
    pub fn stop(&self, id: u32) -> io::Result<StopOutcome> {
        let slot = {
            let mut guard = self.lock_state()?;
            guard.children.remove(&id)
        };
        let Some(slot) = slot else {
            return Ok(StopOutcome::AlreadyExited);
        };
        let mut handle = lock_child(&slot);
        let result = kill_and_reap(&mut handle);
        drop(handle);
        // R-5: a failed kill/reap must not drop the last tracking handle while
        // the child may still be alive — put the slot back so stop()/stop_all()
        // /Drop can tree-kill it later.
        if result.is_err() {
            self.restore_failed_slot(id, slot);
        }
        result
    }

    /// Puts a slot back in the registry after a failed `kill_and_reap` (R-5).
    fn restore_failed_slot(&self, id: u32, slot: ChildSlot) {
        if let Ok(mut guard) = self.lock_state() {
            guard.children.entry(id).or_insert(slot);
        }
    }

    /// Kills every tracked child's tree and drains the registry (BR-2/BR-3).
    ///
    /// Idempotent (AC-12): the registry is emptied under the lock before any
    /// kill runs, so a second call — or a call on an empty registry — is a
    /// no-op that neither errors nor panics. Individual kill failures are
    /// aggregated into the first error, but the drain always completes.
    pub fn stop_all(&self) -> io::Result<()> {
        let drained: Vec<(u32, ChildSlot)> = {
            let mut guard = self.lock_state()?;
            guard.children.drain().collect()
        };
        let mut first_err: Option<io::Error> = None;
        for (id, slot) in drained {
            let mut handle = lock_child(&slot);
            let result = kill_and_reap(&mut handle);
            drop(handle);
            if let Err(err) = result {
                // R-5: keep a slot whose kill/reap failed tracked and killable.
                self.restore_failed_slot(id, slot);
                if first_err.is_none() {
                    first_err = Some(err);
                }
            }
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
        let passed_deadline = Instant::now()
            .checked_add(timeout.as_duration())
            .ok_or_else(|| {
                io::Error::new(
                    io::ErrorKind::InvalidInput,
                    "qa-supervisor: timeout deadline overflows the clock",
                )
            })?;
        loop {
            // Look the child up under a brief registry lock, then release it
            // for the whole sleep/try_wait/kill cycle so concurrent
            // stop/stop_all/spawn/healthcheck never wait on this poll.
            let slot = {
                let guard = self.lock_state()?;
                match guard.children.get(&id) {
                    Some(slot) => Arc::clone(slot),
                    None => {
                        return Err(io::Error::new(
                            io::ErrorKind::NotFound,
                            format!("qa-supervisor: no tracked child with id {id}"),
                        ));
                    }
                }
            };
            {
                let mut handle = lock_child(&slot);
                // Enforce the mandatory spawn timeout as an upper bound: even
                // if the caller supplies a longer timeout here, the child must
                // not outlive the timeout it was spawned under.
                let deadline = match handle.spawned_at.checked_add(handle.timeout.as_duration()) {
                    Some(spawn_deadline) if spawn_deadline < passed_deadline => spawn_deadline,
                    _ => passed_deadline,
                };
                match handle.state {
                    TrackedState::Exited(status) => return Ok(WaitOutcome::Exited(status)),
                    TrackedState::Running => match handle.child.try_wait() {
                        Ok(Some(status)) => {
                            handle.state = TrackedState::Exited(status);
                            return Ok(WaitOutcome::Exited(status));
                        }
                        Ok(None) if Instant::now() >= deadline => {
                            // Timeout: kill the whole tree now (BR-1) with a
                            // bounded reap so a failed kill cannot hang here.
                            kill_and_reap(&mut handle)?;
                            return Ok(WaitOutcome::TimedOut);
                        }
                        Ok(None) => {}
                        Err(err) => return Err(err),
                    },
                }
            }
            thread::sleep(POLL_INTERVAL);
        }
    }

    /// The OS pid of a tracked child, if still tracked (observability/test
    /// helper — lets callers probe the process tree at OS level).
    pub fn pid(&self, id: u32) -> Option<u32> {
        let slot = self.lock_state().ok()?.children.get(&id).cloned()?;
        let pid = lock_child(&slot).child.id();
        Some(pid)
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

/// Classifies one non-blocking `try_wait` poll and updates `state`.
///
/// A transient `try_wait` error is NOT proof that the child exited: caching
/// `Exited` there would make `stop`/`stop_all`/`Drop` skip the tree-kill on a
/// still-live child. Keep the handle `Running` so `kill_and_reap` still issues
/// the tree-kill, and report `Running` (not observed exited) until a later poll
/// or wait confirms the real state.
fn apply_try_wait(state: &mut TrackedState, polled: io::Result<Option<ExitStatus>>) -> Health {
    match polled {
        Ok(Some(status)) => {
            *state = TrackedState::Exited(status);
            Health::Exited
        }
        Ok(None) | Err(_) => Health::Running,
    }
}

/// Kills `handle`'s tree only when the child has NOT already been reaped, then
/// reaps the direct child within a bounded grace window.
///
/// PID-reuse safety: a child already in [`TrackedState::Exited`] — or one that
/// exits on the fresh `try_wait` below — is never passed to the platform
/// taskkill/killpg, so a recycled pid cannot be killed by accident.
fn kill_and_reap(handle: &mut ChildHandle) -> io::Result<StopOutcome> {
    if matches!(handle.state, TrackedState::Exited(_)) {
        return Ok(StopOutcome::AlreadyExited);
    }
    match handle.child.try_wait() {
        Ok(Some(status)) => {
            handle.state = TrackedState::Exited(status);
            return Ok(StopOutcome::AlreadyExited);
        }
        Ok(None) => {}
        Err(_) => {}
    }
    let pid = handle.child.id();
    let kill_result = platform::kill_tree_result(pid);
    if kill_result.is_err() {
        // Best-effort direct kill so the child cannot outlive a tree-kill
        // failure; the bounded reap below still keeps this non-blocking.
        let _ = handle.child.kill();
    }
    let reap_deadline = Instant::now().checked_add(REAP_GRACE);
    loop {
        match handle.child.try_wait() {
            Ok(Some(status)) => {
                handle.state = TrackedState::Exited(status);
                break;
            }
            Ok(None) => {
                let expired = match reap_deadline {
                    Some(d) => Instant::now() >= d,
                    None => true,
                };
                if expired {
                    let _ = handle.child.kill();
                    let last = handle.child.try_wait();
                    return match last {
                        Ok(Some(status)) => {
                            handle.state = TrackedState::Exited(status);
                            match kill_result {
                                Ok(true) => Ok(StopOutcome::Killed),
                                Ok(false) => Ok(StopOutcome::AlreadyExited),
                                Err(err) => Err(err),
                            }
                        }
                        Ok(None) => Err(io::Error::new(
                            io::ErrorKind::TimedOut,
                            format!("qa-supervisor: child {pid} did not exit after kill"),
                        )),
                        Err(err) => Err(err),
                    };
                }
                thread::sleep(POLL_INTERVAL);
            }
            Err(err) => return Err(err),
        }
    }
    match kill_result {
        Ok(true) => Ok(StopOutcome::Killed),
        Ok(false) => Ok(StopOutcome::AlreadyExited),
        Err(err) => Err(err),
    }
}

/// AC-13 / BR-3: no orphan may survive the last supervisor handle's Drop
/// (normal exit, cancel run or panic unwind). Lives on [`Inner`] so dropping a
/// cloned [`Supervisor::handle`] never tears down the shared registry.
///
/// `Child`'s own `Drop` only detaches — it never kills — so without this guard
/// a dropped supervisor would leak every child.
impl Drop for Inner {
    fn drop(&mut self) {
        let drained: Vec<ChildSlot> = {
            // Best-effort teardown that cannot fail closed: recover a poisoned
            // lock rather than leak.
            let mut guard = match self.state.lock() {
                Ok(g) => g,
                Err(poisoned) => poisoned.into_inner(),
            };
            guard.children.drain().map(|(_, slot)| slot).collect()
        };
        for slot in drained {
            let mut handle = lock_child(&slot);
            let _ = kill_and_reap(&mut handle);
        }
    }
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
    use std::path::Path;
    use std::process::{Command, Stdio};

    // Hand-declared Win32 FFI — the crate is std-only (BR-4), so the probe and
    // fallback calls below go through `extern "system"` signatures instead of
    // the `windows` crate. This is the ONLY unsafe block family in the crate.

    #[link(name = "kernel32")]
    extern "system" {
        fn OpenProcess(desired_access: u32, inherit_handle: i32, pid: u32) -> *mut c_void;
        fn TerminateProcess(handle: *mut c_void, code: u32) -> i32;
        fn CloseHandle(handle: *mut c_void) -> i32;
        fn GetExitCodeProcess(handle: *mut c_void, exit_code: *mut u32) -> i32;
        fn GetLastError() -> u32;
    }

    const PROCESS_TERMINATE: u32 = 0x0001;
    const PROCESS_QUERY_LIMITED_INFORMATION: u32 = 0x1000;
    const STILL_ACTIVE: u32 = 259;
    const ERROR_INVALID_PARAMETER: u32 = 87;

    /// Kills the whole descendant tree of `pid`.
    ///
    /// `Ok(true)` = killed; `Ok(false)` = the tree was already gone (a
    /// successful no-op — AC-12 idempotence rides on this); `Err` = both
    /// paths failed.
    pub fn kill_tree_result(pid: u32) -> io::Result<bool> {
        // Contract path (§13 Q-05 / BR-2): absolute %SystemRoot%\System32
        // taskkill.exe (never a PATH/current-dir-resolved bare name, which a
        // planted taskkill.exe could hijack). taskkill /PID <pid> /T /F kills
        // the whole descendant tree.
        let system_root = std::env::var("SystemRoot").unwrap_or_else(|_| "C:\\Windows".to_owned());
        let taskkill = Path::new(&system_root)
            .join("System32")
            .join("taskkill.exe");
        let output = Command::new(taskkill)
            .args(["/PID", &pid.to_string(), "/T", "/F"])
            .stdin(Stdio::null())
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
        // Locale-independent "already gone" detection: probe the pid through
        // the kernel (OpenProcess + GetExitCodeProcess) instead of matching
        // taskkill's localized message text.
        if process_is_gone(pid) {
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

    /// True when the OS reports no live process for `pid` (no such process, or
    /// the process has already terminated). Used instead of parsing taskkill's
    /// locale-dependent stderr.
    ///
    /// SAFETY: OpenProcess handle is closed on every path before returning;
    /// exit-code out-pointer is valid for the call.
    fn process_is_gone(pid: u32) -> bool {
        unsafe {
            let handle = OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, 0, pid);
            if handle.is_null() {
                // ERROR_INVALID_PARAMETER means no process with this pid.
                return GetLastError() == ERROR_INVALID_PARAMETER;
            }
            let mut code: u32 = 0;
            let ok = GetExitCodeProcess(handle, &mut code);
            CloseHandle(handle);
            ok != 0 && code != STILL_ACTIVE
        }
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

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn try_wait_error_keeps_handle_running_so_tree_kill_still_runs() {
        let mut state = TrackedState::Running;
        let health = apply_try_wait(&mut state, Err(io::Error::other("transient poll error")));
        assert_eq!(health, Health::Running);
        assert!(
            matches!(state, TrackedState::Running),
            "an error poll must not cache Exited(failure): kill_and_reap would skip the tree-kill"
        );
        // A live-looking handle stays killable: kill_and_reap only short-circuits
        // on a cached Exited state.
        assert!(!matches!(state, TrackedState::Exited(_)));
    }

    #[test]
    fn try_wait_none_stays_running() {
        let mut state = TrackedState::Running;
        assert_eq!(apply_try_wait(&mut state, Ok(None)), Health::Running);
        assert!(matches!(state, TrackedState::Running));
    }

    #[test]
    fn failed_stop_keeps_slot_tracked_and_killable() {
        let sup = Supervisor::new();
        let (program, args): (String, Vec<String>) = if cfg!(windows) {
            (
                "ping".to_owned(),
                vec!["-n".into(), "30".into(), "127.0.0.1".into()],
            )
        } else {
            ("sleep".to_owned(), vec!["30".into()])
        };
        let id = sup
            .spawn(
                (program, args),
                Timeout::new(Duration::from_secs(20)).unwrap(),
            )
            .expect("spawn long-lived child");
        // Simulate the failure path: stop() removed the slot, then
        // kill_and_reap returned Err and the slot was restored.
        let slot = sup
            .lock_state()
            .unwrap()
            .children
            .remove(&id)
            .expect("child tracked");
        sup.restore_failed_slot(id, slot);
        assert!(sup.lock_state().unwrap().children.contains_key(&id));
        assert_eq!(sup.healthcheck(id), Health::Running);
        let outcome = sup.stop(id).expect("restored slot is still killable");
        assert_eq!(outcome, StopOutcome::Killed);
        assert!(!sup.lock_state().unwrap().children.contains_key(&id));
    }
}
