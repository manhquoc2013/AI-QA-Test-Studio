"""PyInstaller entry point for the desktop sidecar (M-007 F-023).

The shell launches this frozen binary as a child process with ``QA_ORCH_TOKEN``,
``QA_ORCH_PORT`` (a free port chosen by the shell) and ``QA_DB_PATH`` in the
environment, then waits for that port to accept connections and injects the
port + token into the webview. Nothing here may prompt or read stdin.
"""
from app.api.server import run

if __name__ == "__main__":
    run()
