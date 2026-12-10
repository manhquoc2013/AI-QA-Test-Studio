//! Desktop shell for M-007 F-023.
//!
//! The Rust side owns the window and the orchestrator process. On launch it:
//!
//! 1. finds the bundled `orchestrator.exe` sidecar (absent in a plain
//!    `npm run tauri dev` checkout, where the service is started by hand);
//! 2. picks a **free loopback port** — never a fixed one, so a busy 8765 or any
//!    other listener on the client machine cannot collide with the app;
//! 3. mints a per-launch token and starts the sidecar with
//!    `QA_ORCH_TOKEN` / `QA_ORCH_PORT` / `QA_DB_PATH` in its environment;
//! 4. waits until that port actually accepts connections, retrying on a fresh
//!    port if the child dies or never binds;
//! 5. injects `window.__AI_QA_RUNTIME__ = {port, token}` into the webview before
//!    any app code runs, and kills the child when the app exits.
//!
//! The UI therefore needs no configuration and the user opens one executable.

use std::net::{SocketAddr, TcpListener, TcpStream};
use std::path::{Path, PathBuf};
use std::process::{Child, Command, Stdio};
use std::sync::Mutex;
use std::thread::sleep;
use std::time::{Duration, Instant};

use tauri::{Manager, RunEvent, WebviewUrl, WebviewWindowBuilder};

/// How long a freshly spawned orchestrator may take to accept connections.
const HEALTH_TIMEOUT: Duration = Duration::from_secs(20);
/// Each attempt uses a fresh free port; a child that dies is retried.
const MAX_PORT_ATTEMPTS: usize = 3;
const TOKEN_ENV: &str = "QA_ORCH_TOKEN";
const PORT_ENV: &str = "QA_ORCH_PORT";
const DB_PATH_ENV: &str = "QA_DB_PATH";

/// Owns the sidecar child so it can be killed when the window closes.
struct Orchestrator {
    child: Mutex<Option<Child>>,
    port: u16,
    token: String,
}

fn free_loopback_port() -> std::io::Result<u16> {
    // Binding port 0 asks the OS for a port that is free *right now*; the
    // listener is dropped immediately so the child can claim it.
    let listener = TcpListener::bind(("127.0.0.1", 0))?;
    let port = listener.local_addr()?.port();
    drop(listener);
    Ok(port)
}

fn accepts_connections(port: u16, timeout: Duration) -> bool {
    let addr: SocketAddr = ([127, 0, 0, 1], port).into();
    let deadline = Instant::now() + timeout;
    while Instant::now() < deadline {
        if TcpStream::connect_timeout(&addr, Duration::from_millis(250)).is_ok() {
            return true;
        }
        sleep(Duration::from_millis(150));
    }
    false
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
    resource_dir.join("binaries").join("orchestrator.exe")
}

fn spawn_orchestrator(
    exe: &Path,
    db_path: &Path,
    workspace_root: &Path,
) -> Result<Orchestrator, String> {
    let token = new_token();
    // The MCP servers are bundled next to the sidecar and started by it; the
    // shell only tells the service where they are.
    let bin_dir = exe.parent().unwrap_or_else(|| Path::new("."));
    let mut last_error = String::from("no attempt made");
    for _ in 0..MAX_PORT_ATTEMPTS {
        let port = free_loopback_port().map_err(|err| err.to_string())?;
        let mut child = Command::new(exe)
            .env(TOKEN_ENV, &token)
            .env(PORT_ENV, port.to_string())
            .env(DB_PATH_ENV, db_path)
            .env("QA_RUNNER_MCP_BIN", bin_dir.join("qa-runner-mcp.exe"))
            .env("QA_WORKSPACE_MCP_BIN", bin_dir.join("qa-workspace-mcp.exe"))
            .env("QA_WORKSPACE_ROOT", workspace_root)
            .stdin(Stdio::null())
            .stdout(Stdio::null())
            .stderr(Stdio::null())
            .spawn()
            .map_err(|err| format!("cannot start {}: {err}", exe.display()))?;
        if accepts_connections(port, HEALTH_TIMEOUT) {
            return Ok(Orchestrator {
                child: Mutex::new(Some(child)),
                port,
                token,
            });
        }
        last_error = format!("orchestrator did not bind 127.0.0.1:{port} in time");
        let _ = child.kill();
        let _ = child.wait();
    }
    Err(last_error)
}

fn main_window(app: &tauri::App, script: Option<&str>) -> tauri::Result<()> {
    let mut builder = WebviewWindowBuilder::new(app, "main", WebviewUrl::App("index.html".into()))
        .title("AI QA Test Studio")
        .inner_size(1280.0, 800.0)
        .min_inner_size(960.0, 600.0);
    if let Some(script) = script {
        builder = builder.initialization_script(script);
    }
    builder.build().map(|_| ())
}

#[cfg_attr(mobile, tauri::mobile_entry_point)]
pub fn run() {
    let app = tauri::Builder::default()
        .setup(|app| {
            let mut script = None;
            if let Ok(resource_dir) = app.path().resource_dir() {
                let exe = sidecar_path(&resource_dir);
                if exe.is_file() {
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
                    match spawn_orchestrator(&exe, &db_path, &workspace_root) {
                        Ok(orchestrator) => {
                            script = Some(format!(
                                "window.__AI_QA_RUNTIME__ = {{ port: {}, token: {:?} }};",
                                orchestrator.port, orchestrator.token
                            ));
                            app.manage(orchestrator);
                        }
                        // A shell without a working service still opens: the UI
                        // retries and a developer can start the service by hand.
                        Err(err) => eprintln!("orchestrator sidecar: {err}"),
                    }
                }
            }
            main_window(app, script.as_deref())?;
            Ok(())
        })
        .build(tauri::generate_context!())
        .expect("error while building AI QA Test Studio");

    app.run(|app_handle, event| {
        if matches!(event, RunEvent::Exit) {
            if let Some(state) = app_handle.try_state::<Orchestrator>() {
                if let Ok(mut guard) = state.child.lock() {
                    if let Some(mut child) = guard.take() {
                        let _ = child.kill();
                        let _ = child.wait();
                    }
                }
            }
        }
    });
}
