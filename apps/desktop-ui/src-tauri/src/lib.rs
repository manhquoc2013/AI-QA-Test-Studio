//! Desktop shell for M-007 F-023.
//!
//! The Rust side owns the window and the orchestrator process. On launch it:
//!
//! 1. finds the orchestrator to run: the bundled `orchestrator.exe` sidecar in a
//!    packaged app, or — in a development build that has no bundle — the Python
//!    service straight out of the checkout, so `npm run tauri dev` is the only
//!    command a developer types;
//! 2. picks a **free loopback port** — never a fixed one, so a busy 8765 or any
//!    other listener on the client machine cannot collide with the app;
//! 3. mints a per-launch token and starts the service with
//!    `QA_ORCH_TOKEN` / `QA_ORCH_PORT` / `QA_DB_PATH` in its environment;
//! 4. waits until that port answers an authenticated HTTP probe (the real
//!    orchestrator passes; a foreign listener squatting the port cannot),
//!    retrying on a fresh port if the child dies or never becomes ready;
//! 5. injects `window.__AI_QA_RUNTIME__ = {port, token}` into the webview before
//!    any app code runs, and kills the child — and the MCP servers it spawned —
//!    when the app exits.
//!
//! The UI therefore needs no configuration and the user opens one executable.

use std::env;
use std::io::{Read, Write};
use std::net::{SocketAddr, TcpListener, TcpStream};
use std::path::{Path, PathBuf};
use std::process::{Child, Command, Stdio};
use std::sync::Mutex;
use std::thread::sleep;
use std::time::{Duration, Instant};

use tauri::{Manager, RunEvent, WebviewWindowBuilder};

/// How long a freshly spawned orchestrator may take to accept connections.
const HEALTH_TIMEOUT: Duration = Duration::from_secs(20);
/// Each attempt uses a fresh free port; a child that dies is retried.
const MAX_PORT_ATTEMPTS: usize = 3;
/// Per-attempt connect timeout while polling the port.
const CONNECT_TIMEOUT: Duration = Duration::from_millis(250);
/// Pause between two readiness probes.
const PROBE_INTERVAL: Duration = Duration::from_millis(150);
/// Authenticated readiness route: the settings schema sits behind the bearer
/// token gate (TM-1), so a squatter on the port cannot answer it.
const READINESS_PATH: &str = "/settings/schema";
/// Per-probe socket read/write timeout for the readiness HTTP exchange.
const PROBE_TIMEOUT: Duration = Duration::from_secs(1);
/// Upper bound on bytes buffered from one readiness reply.
const MAX_PROBE_RESPONSE: usize = 512 * 1024;

const TOKEN_ENV: &str = "QA_ORCH_TOKEN";
const PORT_ENV: &str = "QA_ORCH_PORT";
const DB_PATH_ENV: &str = "QA_DB_PATH";
const WORKSPACE_ROOT_ENV: &str = "QA_WORKSPACE_ROOT";
const RUNNER_BIN_ENV: &str = "QA_RUNNER_MCP_BIN";
const WORKSPACE_BIN_ENV: &str = "QA_WORKSPACE_MCP_BIN";
const ORIGINS_ENV: &str = "QA_ORCH_ORIGINS";

/// Bundled next to the orchestrator in a packaged app.
const SIDECAR_BIN: &str = "orchestrator.exe";
const RUNNER_BIN: &str = "qa-runner-mcp.exe";
const WORKSPACE_BIN: &str = "qa-workspace-mcp.exe";

/// A development run executes the service from the checkout instead of a bundle.
/// `QA_DEV_PYTHON` is the only knob: the interpreter is whatever `python` means
/// on the developer's PATH, and the module is the service's own entry point.
const DEV_PYTHON_ENV: &str = "QA_DEV_PYTHON";
const DEV_PYTHON: &str = "python";
const DEV_SERVICE_MODULE: &str = "app.api.server";
const DEV_SERVICE_DIR: &str = "services/agent-orchestrator";

/// Owns the service child so it can be killed when the window closes, when the
/// managed state is torn down, or while unwinding from a setup failure or
/// panic.
struct Orchestrator {
    child: Mutex<Option<Child>>,
    port: u16,
    token: String,
}

impl Orchestrator {
    /// Kill the child tree at most once. `RunEvent::Exit` calls this while the
    /// app still owns the state, and `Drop` calls it when the state is torn
    /// down without an exit event; taking the child out of the slot makes the
    /// second call a no-op.
    fn shutdown(&self) {
        let mut guard = match self.child.lock() {
            Ok(guard) => guard,
            // A panic elsewhere must not leave the service tree orphaned.
            Err(poisoned) => poisoned.into_inner(),
        };
        if let Some(mut child) = guard.take() {
            kill_tree(&mut child);
        }
    }
}

impl Drop for Orchestrator {
    fn drop(&mut self) {
        self.shutdown();
    }
}

/// What to execute for this run, and where it expects its neighbours.
struct Launch {
    program: PathBuf,
    args: &'static [&'static str],
    /// `Some` only for a checkout run: the service is started from its own
    /// directory so its `app` package imports without an editable install.
    current_dir: Option<PathBuf>,
    /// Directory the MCP server binaries are expected in; passed to the service.
    bin_dir: PathBuf,
    /// A dev run keeps the service on the terminal the developer is watching,
    /// so a missing module or a bad interpreter is visible instead of silent.
    inherit_stderr: bool,
    /// Extra browser origin the service must accept. The shipped shell presents
    /// `tauri://localhost`; a dev run presents the Vite origin from `devUrl`,
    /// which the service would otherwise refuse at the handshake with 403.
    origins: Option<String>,
}

fn free_loopback_port() -> std::io::Result<u16> {
    // Binding port 0 asks the OS for a port that is free *right now*; the
    // listener is dropped immediately so the child can claim it.
    let listener = TcpListener::bind(("127.0.0.1", 0))?;
    let port = listener.local_addr()?.port();
    drop(listener);
    Ok(port)
}

/// The HTTP request used for the readiness handshake. It carries the per-launch
/// token, so only the orchestrator that was handed that token can pass.
fn readiness_request(port: u16, token: &str) -> Vec<u8> {
    format!(
        "GET {READINESS_PATH} HTTP/1.1\r\n\
         Host: 127.0.0.1:{port}\r\n\
         Authorization: Bearer {token}\r\n\
         Accept: application/json\r\n\
         Connection: close\r\n\r\n"
    )
    .into_bytes()
}

fn header_end(response: &[u8]) -> Option<usize> {
    response
        .windows(4)
        .position(|window| window == b"\r\n\r\n")
}

fn content_length(headers: &str) -> Option<usize> {
    headers.split("\r\n").skip(1).find_map(|line| {
        let (name, value) = line.split_once(':')?;
        if name.trim().eq_ignore_ascii_case("content-length") {
            value.trim().parse::<usize>().ok()
        } else {
            None
        }
    })
}

/// A real orchestrator answers `200` with `{"items": [{"key": ...}, ...]}`.
/// An unauthenticated listener gets `401`; anything with another status, or a
/// body that is not that schema shape, is not our service.
fn is_ready_response(response: &[u8]) -> bool {
    let Some(end) = header_end(response) else {
        return false;
    };
    let Ok(headers) = std::str::from_utf8(&response[..end]) else {
        return false;
    };
    let Some(status_line) = headers.split("\r\n").next() else {
        return false;
    };
    let mut parts = status_line.split_whitespace();
    let Some(version) = parts.next() else {
        return false;
    };
    if !version.starts_with("HTTP/1.") || parts.next() != Some("200") {
        return false;
    }
    let mut body = &response[end + 4..];
    if let Some(len) = content_length(headers) {
        if body.len() < len {
            return false;
        }
        body = &body[..len];
    }
    let Ok(json) = serde_json::from_slice::<serde_json::Value>(body) else {
        return false;
    };
    let Some(items) = json.get("items").and_then(serde_json::Value::as_array) else {
        return false;
    };
    !items.is_empty()
        && items
            .iter()
            .all(|item| item.get("key").and_then(serde_json::Value::as_str).is_some())
}

fn response_is_complete(response: &[u8]) -> bool {
    let Some(end) = header_end(response) else {
        return false;
    };
    let Ok(headers) = std::str::from_utf8(&response[..end]) else {
        return false;
    };
    match content_length(headers) {
        // R-4: a hostile/looping Content-Length must not overflow `end + 4 + len`.
        Some(len) => end
            .checked_add(4)
            .and_then(|body_start| body_start.checked_add(len))
            .map(|total| response.len() >= total)
            .unwrap_or(false),
        None => false,
    }
}

/// Time left until `deadline`, or `None` once it has passed. Socket timeouts
/// must be non-zero, so a passed deadline ends the probe rather than being
/// handed to `set_read_timeout` / `set_write_timeout`.
fn remaining_until(deadline: Instant) -> Option<Duration> {
    deadline
        .checked_duration_since(Instant::now())
        .filter(|remaining| !remaining.is_zero())
}

/// Connect and perform the authenticated readiness handshake, with one
/// absolute `deadline` covering connect, write and every read. A bare TCP
/// accept is not enough: between releasing the probed port and the child
/// binding it, another local process can listen there. Each socket timeout is
/// set to the time still left, so a responder that trickles one byte at a time
/// cannot stretch the probe past the deadline.
fn probe_orchestrator_until(port: u16, token: &str, deadline: Instant) -> bool {
    let addr: SocketAddr = ([127, 0, 0, 1], port).into();
    let Some(remaining) = remaining_until(deadline) else {
        return false;
    };
    let Ok(mut stream) = TcpStream::connect_timeout(&addr, remaining.min(CONNECT_TIMEOUT)) else {
        return false;
    };
    let Some(remaining) = remaining_until(deadline) else {
        return false;
    };
    let _ = stream.set_write_timeout(Some(remaining));
    if stream.write_all(&readiness_request(port, token)).is_err() {
        return false;
    }
    if stream.flush().is_err() {
        return false;
    }
    let mut response = Vec::new();
    let mut chunk = [0u8; 4096];
    loop {
        if response.len() >= MAX_PROBE_RESPONSE {
            break;
        }
        let Some(remaining) = remaining_until(deadline) else {
            break;
        };
        let _ = stream.set_read_timeout(Some(remaining));
        let room = MAX_PROBE_RESPONSE - response.len();
        let want = room.min(chunk.len());
        match stream.read(&mut chunk[..want]) {
            Ok(0) => break,
            Ok(n) => {
                response.extend_from_slice(&chunk[..n]);
                if response_is_complete(&response) {
                    break;
                }
            }
            Err(err)
                if matches!(
                    err.kind(),
                    std::io::ErrorKind::WouldBlock
                        | std::io::ErrorKind::TimedOut
                        | std::io::ErrorKind::ConnectionReset
                ) =>
            {
                break
            }
            Err(_) => break,
        }
    }
    is_ready_response(&response)
}

/// Poll the port until the authenticated probe succeeds, giving up as soon as
/// the child exits: a missing interpreter or module must fail fast.
fn wait_until_ready(child: &mut Child, port: u16, token: &str) -> Result<(), String> {
    let deadline = Instant::now() + HEALTH_TIMEOUT;
    while let Some(remaining) = remaining_until(deadline) {
        let probe_deadline = Instant::now() + remaining.min(PROBE_TIMEOUT);
        if probe_orchestrator_until(port, token, probe_deadline) {
            return Ok(());
        }
        match child.try_wait() {
            Ok(Some(status)) => {
                return Err(format!(
                    "orchestrator exited with {status} before passing the readiness probe on 127.0.0.1:{port}"
                ))
            }
            Ok(None) => {}
            Err(err) => return Err(format!("cannot poll the service: {err}")),
        }
        sleep(remaining.min(PROBE_INTERVAL));
    }
    Err(format!(
        "orchestrator did not pass the authenticated readiness probe on 127.0.0.1:{port} in time"
    ))
}

/// 64 hex characters from two v4 UUIDs — a per-launch token no one can guess.
fn new_token() -> String {
    format!(
        "{}{}",
        uuid::Uuid::new_v4().simple(),
        uuid::Uuid::new_v4().simple()
    )
}

fn sidecar_path(resource_dir: &Path) -> PathBuf {
    resource_dir.join("binaries").join(SIDECAR_BIN)
}

/// The bundled sidecar, when this install actually carries one.
fn sidecar_launch(resource_dir: &Path) -> Option<Launch> {
    let exe = sidecar_path(resource_dir);
    if !exe.is_file() {
        return None;
    }
    let bin_dir = exe.parent().unwrap_or_else(|| Path::new(".")).to_path_buf();
    Some(Launch {
        program: exe,
        args: &[],
        current_dir: None,
        bin_dir,
        inherit_stderr: false,
        origins: None,
    })
}

/// The repository root as it was when this binary was compiled.
///
/// A dev build never leaves the machine that produced it, so the compile-time
/// path is the honest one; `QA_DEV_PYTHON` is the only thing a developer needs
/// to point elsewhere.
fn checkout_root() -> PathBuf {
    let manifest_dir = Path::new(env!("CARGO_MANIFEST_DIR"));
    manifest_dir
        .ancestors()
        .nth(3)
        .map(Path::to_path_buf)
        .unwrap_or_else(|| manifest_dir.to_path_buf())
}

/// The same service, run from the checkout: no bundle, no sidecar binary.
///
/// `dev_origin` is the Vite origin the window will present (`devUrl`); the
/// service refuses an unlisted origin before the upgrade, so it has to travel.
fn dev_launch(dev_origin: Option<&str>) -> Option<Launch> {
    let service_dir = checkout_root().join(DEV_SERVICE_DIR);
    if !service_dir.join("app").is_dir() {
        return None;
    }
    let program = env::var_os(DEV_PYTHON_ENV)
        .filter(|value| !value.is_empty())
        .map(PathBuf::from)
        .unwrap_or_else(|| PathBuf::from(DEV_PYTHON));
    // The MCP binaries sit next to this executable: `target/debug` locally, or
    // `$CARGO_TARGET_DIR/debug` when the checkout pins a shared target dir.
    let bin_dir = env::current_exe()
        .ok()
        .and_then(|exe| exe.parent().map(Path::to_path_buf))
        .unwrap_or_else(|| PathBuf::from("."));
    Some(Launch {
        program,
        args: &["-m", DEV_SERVICE_MODULE],
        current_dir: Some(service_dir),
        bin_dir,
        inherit_stderr: true,
        origins: dev_origin.map(str::to_owned),
    })
}

/// Which service to run. A packaged build uses its bundled sidecar. A dev build
/// runs the checkout: a sidecar left in the target directory by an earlier
/// packaging run would otherwise serve week-old code over the edits under way,
/// and Tauri marks a dev build by the absent `custom-protocol` feature.
fn resolve_launch(resource_dir: &Path, dev_origin: Option<&str>) -> Option<Launch> {
    if cfg!(dev) {
        if let Some(launch) = dev_launch(dev_origin) {
            return Some(launch);
        }
    }
    sidecar_launch(resource_dir)
}

fn command_for(launch: &Launch) -> Command {
    let mut command = Command::new(&launch.program);
    command.args(launch.args);
    if let Some(dir) = &launch.current_dir {
        command.current_dir(dir);
    }
    // On Unix put the child in its own process group so `kill_tree` can signal
    // the orchestrator and every MCP/test child it spawned. std-only.
    #[cfg(unix)]
    {
        use std::os::unix::process::CommandExt;
        command.process_group(0);
    }
    command
}

fn spawn_orchestrator(
    launch: &Launch,
    db_path: &Path,
    workspace_root: &Path,
) -> Result<Orchestrator, String> {
    let token = new_token();
    let mut last_error = String::from("no attempt made");
    for _ in 0..MAX_PORT_ATTEMPTS {
        let port = free_loopback_port().map_err(|err| err.to_string())?;
        let mut command = command_for(launch);
        command
            .env(TOKEN_ENV, &token)
            .env(PORT_ENV, port.to_string())
            .env(DB_PATH_ENV, db_path)
            .env(WORKSPACE_ROOT_ENV, workspace_root)
            .env(RUNNER_BIN_ENV, launch.bin_dir.join(RUNNER_BIN))
            .env(WORKSPACE_BIN_ENV, launch.bin_dir.join(WORKSPACE_BIN))
            .stdin(Stdio::null())
            .stdout(Stdio::null())
            .stderr(if launch.inherit_stderr {
                Stdio::inherit()
            } else {
                Stdio::null()
            });
        if let Some(origins) = &launch.origins {
            command.env(ORIGINS_ENV, origins);
        }
        let mut child = command
            .spawn()
            .map_err(|err| format!("cannot start {}: {err}", launch.program.display()))?;
        match wait_until_ready(&mut child, port, &token) {
            Ok(()) => {
                return Ok(Orchestrator {
                    child: Mutex::new(Some(child)),
                    port,
                    token,
                })
            }
            Err(err) => {
                last_error = err;
                kill_tree(&mut child);
            }
        }
    }
    Err(last_error)
}

/// Absolute System32 `taskkill.exe`: never a bare name resolved through PATH or
/// the current directory, which a planted `taskkill.exe` could hijack.
#[cfg(windows)]
fn taskkill_path() -> PathBuf {
    let root = env::var_os("SystemRoot")
        .or_else(|| env::var_os("WINDIR"))
        .map(PathBuf::from)
        .filter(|path| path.is_absolute())
        .unwrap_or_else(|| PathBuf::from(r"C:\Windows"));
    root.join("System32").join("taskkill.exe")
}

/// Absolute `kill` binary (never resolved through PATH) for Unix tree kills.
#[cfg(unix)]
fn unix_kill_path() -> PathBuf {
    ["/bin/kill", "/usr/bin/kill"]
        .into_iter()
        .map(PathBuf::from)
        .find(|path| path.is_file())
        .unwrap_or_else(|| PathBuf::from("/bin/kill"))
}

/// Terminate the service and everything it spawned.
///
/// std's `kill` is `TerminateProcess` on Windows and signals only the direct
/// child on Unix; MCP and test children would otherwise be orphaned. Windows
/// uses the absolute `taskkill /T /F`; Unix signals the child's process group
/// (set in `command_for`). An already-exited child is returned quietly.
fn kill_tree(child: &mut Child) {
    if let Ok(Some(_)) = child.try_wait() {
        return;
    }
    #[cfg(windows)]
    {
        let pid = child.id().to_string();
        let _ = Command::new(taskkill_path())
            .args(["/PID", pid.as_str(), "/T", "/F"])
            .stdout(Stdio::null())
            .stderr(Stdio::null())
            .status();
    }
    #[cfg(unix)]
    {
        if let Ok(pid) = i32::try_from(child.id()) {
            let group = format!("-{pid}");
            let _ = Command::new(unix_kill_path())
                .args(["-KILL", group.as_str()])
                .stdout(Stdio::null())
                .stderr(Stdio::null())
                .status();
        }
    }
    // Fallback if the tree walk missed the direct child, and reap the zombie.
    let _ = child.kill();
    let _ = child.wait();
}

/// Start the service and return the init script that hands its coordinates to
/// the UI before any app code runs.
///
/// `None` means the shell opens without a backend: a release install that lost
/// its sidecar, or a dev run that could not start the checkout service. Both
/// stay loud on stderr instead of looking like a healthy window.
fn start_service(app: &tauri::App) -> Option<String> {
    let resource_dir = match app.path().resource_dir() {
        Ok(dir) => dir,
        Err(err) => {
            eprintln!("orchestrator: cannot resolve the resource directory: {err}");
            return None;
        }
    };
    let dev_origin = app
        .config()
        .build
        .dev_url
        .as_ref()
        .map(|url| url.origin().ascii_serialization());
    let launch = match resolve_launch(&resource_dir, dev_origin.as_deref()) {
        Some(launch) => launch,
        None => {
            eprintln!(
                "orchestrator: no sidecar at {} and no checkout service at {}",
                sidecar_path(&resource_dir).display(),
                checkout_root().join(DEV_SERVICE_DIR).display(),
            );
            return None;
        }
    };
    let app_data = app
        .path()
        .app_data_dir()
        .unwrap_or_else(|_| PathBuf::from("."));
    let db_path = app_data.join("studio.db");
    let workspace_root = app_data.join("workspace");
    if let Some(parent) = db_path.parent() {
        let _ = std::fs::create_dir_all(parent);
    }
    let _ = std::fs::create_dir_all(&workspace_root);
    match spawn_orchestrator(&launch, &db_path, &workspace_root) {
        Ok(orchestrator) => {
            let script = format!(
                "window.__AI_QA_RUNTIME__ = {{ port: {}, token: {:?} }};",
                orchestrator.port, orchestrator.token
            );
            // Managed so `RunEvent::Exit` can kill it, and the servers under it.
            app.manage(orchestrator);
            Some(script)
        }
        // A shell without a working service still opens: the UI retries and a
        // developer can start the service by hand.
        Err(err) => {
            eprintln!("orchestrator: {err}");
            None
        }
    }
}

/// The window is declared in `tauri.conf.json` (F-070 keeps its geometry in one
/// place) with `create: false`: the shell has to build it here, because the
/// runtime coordinates are handed over through an initialization script that
/// has to be attached before the page loads — a config-created window cannot do
/// that, and creating a second window with the same label panics.
fn main_window(app: &tauri::App, script: Option<&str>) -> Result<(), Box<dyn std::error::Error>> {
    let window = app
        .config()
        .app
        .windows
        .first()
        .ok_or("tauri.conf.json must declare the main window (F-070)")?;
    let mut builder = WebviewWindowBuilder::from_config(app.handle(), window)?;
    if let Some(script) = script {
        builder = builder.initialization_script(script);
    }
    builder.build()?;
    Ok(())
}

#[cfg_attr(mobile, tauri::mobile_entry_point)]
pub fn run() {
    let app = tauri::Builder::default()
        .setup(|app| {
            let script = start_service(app);
            main_window(app, script.as_deref())?;
            Ok(())
        })
        .build(tauri::generate_context!())
        .expect("error while building AI QA Test Studio");

    app.run(|app_handle, event| {
        if matches!(event, RunEvent::Exit) {
            if let Some(state) = app_handle.try_state::<Orchestrator>() {
                state.shutdown();
            }
        }
    });
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn checkout_root_is_the_repository_root() {
        let root = checkout_root();
        assert!(root.join("Cargo.toml").is_file());
        assert!(root.join(DEV_SERVICE_DIR).join("app").is_dir());
    }

    #[test]
    fn a_dev_build_runs_the_service_from_the_checkout() {
        let launch =
            dev_launch(Some("http://localhost:1420")).expect("the checkout carries the service");
        assert_eq!(launch.args, &["-m", DEV_SERVICE_MODULE][..]);
        assert_eq!(
            launch.current_dir,
            Some(checkout_root().join(DEV_SERVICE_DIR))
        );
        assert!(launch.inherit_stderr);
        assert_eq!(launch.origins.as_deref(), Some("http://localhost:1420"));
    }

    #[test]
    fn a_dev_build_prefers_the_checkout_over_a_stale_sidecar() {
        // An older packaging run can leave `binaries/orchestrator.exe` in the
        // target directory; a dev build must still run the code under edit.
        let probe = env::temp_dir().join("qa-dev-sidecar-probe");
        let binaries = probe.join("binaries");
        std::fs::create_dir_all(&binaries).expect("probe directory");
        std::fs::write(binaries.join(SIDECAR_BIN), b"stale").expect("probe sidecar");
        assert!(sidecar_launch(&probe).is_some());
        if cfg!(dev) {
            let launch = resolve_launch(&probe, None).expect("a dev build resolves the checkout");
            assert!(launch.current_dir.is_some(), "dev must run the checkout");
        }
        std::fs::remove_dir_all(&probe).ok();
    }

    fn http_response(status: &str, body: &str) -> Vec<u8> {
        format!(
            "HTTP/1.1 {status}\r\nContent-Type: application/json\r\nContent-Length: {}\r\nConnection: close\r\n\r\n{body}",
            body.len()
        )
        .into_bytes()
    }

    #[test]
    fn readiness_request_carries_the_bearer_token_and_schema_path() {
        let request = String::from_utf8(readiness_request(43210, "deadbeef")).expect("utf-8");
        assert!(request.starts_with("GET /settings/schema HTTP/1.1\r\n"));
        assert!(request.contains("Host: 127.0.0.1:43210\r\n"));
        assert!(request.contains("Authorization: Bearer deadbeef\r\n"));
        assert!(request.ends_with("\r\n\r\n"));
    }

    #[test]
    fn ready_response_requires_200_and_the_schema_shape() {
        let schema = r#"{"items":[{"key":"skills.limits","type":"object","secret":false}]}"#;
        assert!(is_ready_response(&http_response("200 OK", schema)));

        // A squatter that does not know the token gets 401 from the gate.
        assert!(!is_ready_response(&http_response(
            "401 Unauthorized",
            r#"{"detail":{"code":"unauthorized"}}"#
        )));
        // 200 from something wrong: not JSON, wrong shape, empty items, bad items.
        assert!(!is_ready_response(&http_response("200 OK", "<html>ok</html>")));
        assert!(!is_ready_response(&http_response("200 OK", r#"{"other":[]}"#)));
        assert!(!is_ready_response(&http_response("200 OK", r#"{"items":[]}"#)));
        assert!(!is_ready_response(&http_response("200 OK", r#"{"items":[{"type":"x"}]}"#)));
        assert!(!is_ready_response(b"not an http response"));
        // Content-Length longer than the bytes received is a truncated reply.
        let mut truncated = http_response("200 OK", schema);
        truncated.truncate(truncated.len() - 5);
        assert!(!is_ready_response(&truncated));
    }

    #[test]
    fn probe_accepts_only_the_authenticated_orchestrator_handshake() {
        use std::thread;

        fn serve_once(answer: impl Fn(&str) -> Vec<u8> + Send + 'static) -> u16 {
            let listener = TcpListener::bind(("127.0.0.1", 0)).expect("loopback listener");
            let port = listener.local_addr().expect("addr").port();
            thread::spawn(move || {
                if let Ok((mut stream, _)) = listener.accept() {
                    let mut request = Vec::new();
                    let mut buf = [0u8; 1024];
                    while !request.windows(4).any(|w| w == b"\r\n\r\n") {
                        match stream.read(&mut buf) {
                            Ok(0) | Err(_) => break,
                            Ok(n) => request.extend_from_slice(&buf[..n]),
                        }
                    }
                    let request = String::from_utf8_lossy(&request).into_owned();
                    let _ = stream.write_all(&answer(&request));
                    let _ = stream.flush();
                }
            });
            port
        }

        let token = "secret-token";
        let schema = r#"{"items":[{"key":"skills.limits","type":"object"}]}"#;

        // Real orchestrator: only 200+schema when the bearer token matches.
        let probe_once =
            |port: u16| probe_orchestrator_until(port, token, Instant::now() + PROBE_TIMEOUT);
        let port = serve_once(|request| {
            if request.contains("Authorization: Bearer secret-token\r\n") {
                http_response("200 OK", schema)
            } else {
                http_response("401 Unauthorized", r#"{"detail":"unauthorized"}"#)
            }
        });
        assert!(probe_once(port));

        // Squatter that ignores auth and returns 401/200-wrong-shape is refused.
        let port = serve_once(|_| http_response("401 Unauthorized", "{}"));
        assert!(!probe_once(port));
        let port = serve_once(|_| http_response("200 OK", "<html>not the orchestrator</html>"));
        assert!(!probe_once(port));
    }

    #[test]
    fn probe_stops_at_a_single_absolute_deadline_against_a_trickling_responder() {
        use std::thread;

        let listener = TcpListener::bind(("127.0.0.1", 0)).expect("loopback listener");
        let port = listener.local_addr().expect("addr").port();
        let schema = r#"{"items":[{"key":"skills.limits","type":"object"}]}"#;
        let answer = http_response("200 OK", schema);
        thread::spawn(move || {
            if let Ok((mut stream, _)) = listener.accept() {
                let mut request = Vec::new();
                let mut buf = [0u8; 1024];
                while !request.windows(4).any(|w| w == b"\r\n\r\n") {
                    match stream.read(&mut buf) {
                        Ok(0) | Err(_) => return,
                        Ok(n) => request.extend_from_slice(&buf[..n]),
                    }
                }
                // A valid reply, but one byte every 40 ms: every individual
                // read succeeds well within PROBE_TIMEOUT, so only a single
                // absolute deadline can stop the probe in time.
                for byte in answer {
                    if stream.write_all(&[byte]).is_err() {
                        return;
                    }
                    let _ = stream.flush();
                    thread::sleep(Duration::from_millis(40));
                }
            }
        });

        let started = Instant::now();
        let deadline = started + Duration::from_millis(300);
        assert!(
            !probe_orchestrator_until(port, "secret-token", deadline),
            "a trickling responder must not pass the probe after its deadline"
        );
        let elapsed = started.elapsed();
        assert!(
            elapsed < Duration::from_secs(2),
            "probe overran its absolute deadline: {elapsed:?}"
        );
    }

    #[cfg(windows)]
    fn process_is_alive(pid: u32) -> bool {
        // Non-destructive probe: `tasklist` only observes the PID. Using
        // taskkill /F here would kill the process the test is meant to watch.
        let output = Command::new("tasklist.exe")
            .args(["/FI", &format!("PID eq {pid}"), "/NH", "/FO", "CSV"])
            .stdout(Stdio::piped())
            .stderr(Stdio::null())
            .output();
        let Ok(output) = output else {
            return false;
        };
        if !output.status.success() {
            return false;
        }
        // CSV columns: "Image Name","PID","Session Name","Session#","Mem Usage".
        let wanted = pid.to_string();
        String::from_utf8_lossy(&output.stdout).lines().any(|line| {
            line.split("\",\"")
                .nth(1)
                .map(|cell| cell.trim_end_matches('"') == wanted)
                .unwrap_or(false)
        })
    }

    #[cfg(unix)]
    fn process_is_alive(pid: u32) -> bool {
        Command::new(unix_kill_path())
            .args(["-0", pid.to_string().as_str()])
            .stdout(Stdio::null())
            .stderr(Stdio::null())
            .status()
            .map(|status| status.success())
            .unwrap_or(false)
    }

    fn long_lived_child() -> Child {
        if cfg!(windows) {
            Command::new("ping")
                .args(["-n", "60", "127.0.0.1"])
                .stdout(Stdio::null())
                .stderr(Stdio::null())
                .spawn()
                .expect("long-lived child")
        } else {
            Command::new("sleep")
                .arg("60")
                .stdout(Stdio::null())
                .stderr(Stdio::null())
                .spawn()
                .expect("long-lived child")
        }
    }

    #[test]
    fn dropping_the_orchestrator_kills_the_service_child() {
        let child = long_lived_child();
        let pid = child.id();
        let orchestrator = Orchestrator {
            child: Mutex::new(Some(child)),
            port: 0,
            token: String::new(),
        };
        assert!(process_is_alive(pid), "child should be running before drop");
        drop(orchestrator);
        assert!(
            !process_is_alive(pid),
            "Drop must kill the child tree when RunEvent::Exit never runs"
        );
    }

    #[test]
    fn exit_cleanup_and_drop_are_idempotent() {
        let child = long_lived_child();
        let pid = child.id();
        let orchestrator = Orchestrator {
            child: Mutex::new(Some(child)),
            port: 0,
            token: String::new(),
        };
        // RunEvent::Exit kills first; the later Drop must be a quiet no-op.
        orchestrator.shutdown();
        assert!(!process_is_alive(pid), "shutdown must kill the child tree");
        orchestrator.shutdown();
        drop(orchestrator);
    }

    #[cfg(windows)]
    #[test]
    fn windows_taskkill_path_is_absolute_system32() {
        let path = taskkill_path();
        assert!(path.is_absolute(), "taskkill must be absolute: {}", path.display());
        assert!(
            path.ends_with(Path::new("System32").join("taskkill.exe")),
            "unexpected taskkill path: {}",
            path.display()
        );
    }

    #[cfg(unix)]
    #[test]
    fn unix_kill_path_is_absolute() {
        assert!(unix_kill_path().is_absolute());
    }

    #[test]
    fn kill_tree_is_quiet_for_an_already_exited_child() {
        let mut child = if cfg!(windows) {
            Command::new("cmd")
                .args(["/C", "exit", "0"])
                .stdout(Stdio::null())
                .stderr(Stdio::null())
                .spawn()
                .expect("short-lived child")
        } else {
            Command::new("true")
                .stdout(Stdio::null())
                .stderr(Stdio::null())
                .spawn()
                .expect("short-lived child")
        };
        let deadline = Instant::now() + Duration::from_secs(5);
        while Instant::now() < deadline {
            if matches!(child.try_wait(), Ok(Some(_))) {
                break;
            }
            sleep(Duration::from_millis(10));
        }
        kill_tree(&mut child);
    }

    #[test]
    fn response_is_complete_rejects_content_length_overflow_without_panicking() {
        let huge = b"HTTP/1.1 200 OK\r\nContent-Length: 18446744073709551615\r\n\r\n";
        assert!(!response_is_complete(huge));
        let complete = b"HTTP/1.1 200 OK\r\nContent-Length: 2\r\n\r\n{}";
        assert!(response_is_complete(complete));
        let partial = b"HTTP/1.1 200 OK\r\nContent-Length: 3\r\n\r\n{}";
        assert!(!response_is_complete(partial));
    }
}
