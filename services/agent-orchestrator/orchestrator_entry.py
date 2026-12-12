"""PyInstaller entry point for the desktop sidecar (M-007 F-023).

The shell launches this frozen binary as a child process with ``QA_ORCH_TOKEN``,
``QA_ORCH_PORT`` (a free port chosen by the shell) and ``QA_DB_PATH`` in the
environment, then waits for that port to accept connections and injects the
port + token into the webview. Nothing here may prompt or read stdin.

``--provision`` is the other entry: the NSIS installer runs
``orchestrator.exe --provision`` once, right after the files land, to fetch the
third-party MCP launchers (uv, the two Python tools, Node with its two servers,
Chromium for Playwright). It prints one line per step so the installer's detail
log shows progress, and exits non-zero when a step failed, which is what makes
the installer ask whether to fetch again (F-048).
"""
import sys

from app.api.server import run


def provision() -> int:
    """Run the provisioning job to completion; return the process exit code."""
    # A frozen console under NSIS has the installer's code page, not UTF-8; step
    # ids are ASCII so the log survives either way.
    try:
        stream = sys.stdout
        reconfigure = getattr(stream, "reconfigure", None)
        if callable(reconfigure):
            reconfigure(encoding="utf-8", errors="replace")
    except (ValueError, OSError):
        pass

    import time

    from app.mcp.provision import STEPS, Provisioner

    job = Provisioner().start()
    printed: dict[str, str] = {}
    while True:
        for step in job["steps"]:
            state = step["state"]
            if printed.get(step["id"]) == state:
                continue
            printed[step["id"]] = state
            percent = ""
            if state == "running" and step["total"]:
                percent = f" {int(step['done'] * 100 / step['total'])}%"
            print(f"STEP {step['id']}={state}{percent}", flush=True)
            if state == "failed":
                print(f"FAILED {step['id']}: {step['detail']}", flush=True)
        if job["state"] == "done":
            print("DONE all MCP components are ready", flush=True)
            return 0
        if job["state"] == "failed":
            return 1
        time.sleep(1)


if __name__ == "__main__":
    if "--provision" in sys.argv[1:]:
        sys.exit(provision())
    run()
