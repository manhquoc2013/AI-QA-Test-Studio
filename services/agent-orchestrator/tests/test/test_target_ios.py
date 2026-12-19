"""M-021 / F-076 acceptance oracles — iOS Simulator Adapter (AC-15..AC-19).

Wave 1: authored from ``ba/00-lean-spec.md``, the F-076 feature brief and
``design/00-design-plan.md`` (D-1, D-3) before implementation; expected red
until ``app.targets.ios`` ships. Pure-Python axe JSON fixtures plus
monkeypatched ``sys.platform`` / ``shutil.which`` / subprocess guards; no Mac
needed and no network.
"""
from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
import time

import pytest

from app.security.secret_masker import API_KEY, CONN_STR, JWT, PASSWORD, PRIVATE_KEY

PROJECT_ID = "proj-m021"
UDID = "ABCDEF12-3456-7890-ABCD-EF1234567890"
PROFILE = {
    "id": "prof-ios",
    "project_id": PROJECT_ID,
    "kind": "ios",
    "name": "sim",
    "config": {"udid": UDID},
}

IOS_FIXTURE = [
    {
        "type": "Button",
        "title": "Login",
        "frame": {"x": 0, "y": 0, "width": 120, "height": 44},
        "children": [],
    },
    {
        "type": "TextField",
        "title": "Email",
        "value": "a@b.c",
        "frame": {"x": 0, "y": 60, "width": 240, "height": 44},
        "children": [],
    },
    {
        "type": "StaticText",
        "title": "Welcome",
        "frame": {"x": 0, "y": 120, "width": 240, "height": 20},
        "children": [],
    },
]


def _need(module_name: str):
    import importlib

    try:
        return importlib.import_module(module_name)
    except ImportError as exc:
        pytest.fail(
            f"{module_name} is not importable yet (expected-red pre-implementation): {exc}"
        )


def _adapter():
    ios = _need("app.targets.ios")
    _need("app.targets")
    return ios.IosTargetAdapter()


def _guard_subprocess(monkeypatch):
    calls: list = []

    def _boom(*args, **kwargs):
        calls.append((args, kwargs))
        raise AssertionError("subprocess must not spawn")

    monkeypatch.setattr(subprocess, "run", _boom)
    monkeypatch.setattr(subprocess, "Popen", _boom)
    monkeypatch.setattr(subprocess, "check_output", _boom)
    return calls


class _FakePopen:
    def __init__(self, args, **kwargs):
        self.args = args
        self.returncode = 0

    def communicate(self, input=None, timeout=None):
        return (b"", b"")

    def wait(self, timeout=None):
        return 0


def _capture_subprocess(monkeypatch, stdout: str = ""):
    calls: list[list[str]] = []

    def _run(argv, *args, **kwargs):
        assert kwargs.get("shell", False) is False, "argv list only, never shell=True"
        calls.append([str(part) for part in argv])
        return subprocess.CompletedProcess(argv, 0, stdout=stdout, stderr="")

    def _popen(argv, *args, **kwargs):
        assert kwargs.get("shell", False) is False, "argv list only, never shell=True"
        calls.append([str(part) for part in argv])
        return _FakePopen(argv, **kwargs)

    monkeypatch.setattr(subprocess, "run", _run)
    monkeypatch.setattr(subprocess, "check_output", _run)
    monkeypatch.setattr(subprocess, "Popen", _popen)
    monkeypatch.setattr(shutil, "which", lambda name: f"/usr/bin/{name}")
    return calls


def _base_name(arg: str) -> str:
    return arg.rsplit("/", 1)[-1]


class _ChunkStream:
    def __init__(self, chunks, proc, text_mode):
        self._chunks = iter(chunks)
        self._proc = proc
        self._text = text_mode
        self._buffer = "" if text_mode else b""
        self._eof = False
        self.total_read = 0

    def _empty(self):
        return "" if self._text else b""

    def _pull(self):
        if self._eof or self._proc.terminated or self._proc.killed:
            return False
        try:
            chunk = next(self._chunks)
        except StopIteration:
            self._eof = True
            return False
        if isinstance(chunk, str) and not self._text:
            chunk = chunk.encode("utf-8")
        elif isinstance(chunk, bytes) and self._text:
            chunk = chunk.decode("utf-8", "replace")
        self._buffer += chunk
        return True

    def read(self, size=-1):
        if not self._buffer and not self._pull():
            return self._empty()
        if size is None or size < 0:
            part = self._buffer
            self._buffer = self._empty()
        else:
            part = self._buffer[:size]
            self._buffer = self._buffer[size:]
        self.total_read += len(part.encode("utf-8")) if self._text else len(part)
        return part

    def read1(self, size=-1):
        return self.read(size)

    def readline(self, size=-1):
        newline = "\n" if self._text else b"\n"
        while newline not in self._buffer:
            if not self._pull():
                break
        idx = self._buffer.find(newline)
        if idx >= 0:
            line = self._buffer[: idx + 1]
            self._buffer = self._buffer[idx + 1 :]
        else:
            line = self._buffer
            self._buffer = self._empty()
        self.total_read += len(line.encode("utf-8")) if self._text else len(line)
        return line

    def __iter__(self):
        return self

    def __next__(self):
        line = self.readline()
        if not line:
            raise StopIteration
        return line

    def read_all(self):
        parts = []
        while True:
            chunk = self.read(65536)
            if not chunk:
                break
            parts.append(chunk)
        return self._empty().join(parts)

    def close(self):
        self._eof = True


class _StreamProc:
    def __init__(self, stdout_chunks, stderr_chunks, returncode, text_mode):
        self.pid = 4242
        self.returncode = returncode
        self.terminated = False
        self.killed = False
        self.stdout = _ChunkStream(stdout_chunks, self, text_mode)
        self.stderr = _ChunkStream(stderr_chunks, self, text_mode)
        self.stdin = None

    def wait(self, timeout=None):
        return -9 if self.killed else self.returncode

    def poll(self):
        return self.wait() if (self.terminated or self.killed) else None

    def terminate(self):
        self.terminated = True

    def kill(self):
        self.killed = True

    def communicate(self, input=None, timeout=None):
        return self.stdout.read_all(), self.stderr.read_all()

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


def _popen_factory(stdout_factory, stderr_factory=None, *, returncode=0, created=None):
    def _fake(argv, *args, **kwargs):
        text_mode = bool(
            kwargs.get("text") or kwargs.get("universal_newlines") or kwargs.get("encoding")
        )
        proc = _StreamProc(
            stdout_factory(),
            stderr_factory() if stderr_factory else (),
            returncode,
            text_mode,
        )
        proc.argv = [str(part) for part in argv]
        if created is not None:
            created.append(proc)
        return proc

    return _fake


# --------------------------------------------------------------------- AC-15
def test_ac15_parse_axe_json_pure_python_snapshot_under_cap(monkeypatch):
    ios = _need("app.targets.ios")
    adapter = _adapter()
    calls = _guard_subprocess(monkeypatch)

    env = ios.parse_axe_json(IOS_FIXTURE, "sid-ios")
    assert set(env.keys()) == {
        "nodes",
        "snapshot_id",
        "target_kind",
        "truncated",
        "complete",
        "app_ref",
        "device_ref",
    }
    assert env["target_kind"] == "ios"
    assert env["truncated"] is False and env["complete"] is True
    assert len(env["nodes"]) <= 150 and len(env["nodes"]) == 3
    ref_re = re.compile(r"^@sid-ios:e\d+$")
    for node in env["nodes"]:
        assert ref_re.match(node["ref"])
        assert "frame" in node and "role" in node and "name" in node
    assert {n["name"] for n in env["nodes"]} == {"Login", "Email", "Welcome"}

    # accepts dict / list / JSON string
    as_json = ios.parse_axe_json(json.dumps(IOS_FIXTURE), "sid-ios2")
    assert as_json["target_kind"] == "ios" and len(as_json["nodes"]) == 3

    via_adapter = adapter.snapshot(
        PROFILE, fixture_json=IOS_FIXTURE, enabled=True, platform="darwin"
    )
    assert via_adapter["target_kind"] == "ios"
    sid = via_adapter["snapshot_id"]
    assert all(re.match(rf"^@{re.escape(sid)}:e\d+$", n["ref"]) for n in via_adapter["nodes"])

    wide = [
        {
            "type": "Button",
            "title": f"B{i}",
            "frame": {"x": 0, "y": i * 10, "width": 44, "height": 44},
            "children": [],
        }
        for i in range(160)
    ]
    wide_env = ios.parse_axe_json(wide, "sid-wide")
    assert len(wide_env["nodes"]) == 150
    assert wide_env["truncated"] is True and wide_env["complete"] is False

    marked = ios.parse_axe_json(
        [
            {
                "type": "StaticText",
                "title": "<b>Pay</b><html>",
                "frame": {"x": 0, "y": 0, "width": 80, "height": 44},
                "children": [],
            }
        ],
        "sid-markup",
    )
    marked_text = json.dumps(marked)
    assert "<b>" not in marked_text and "<html" not in marked_text
    assert any(node["name"] == "Pay" for node in marked["nodes"])
    assert calls == [], "parse_axe_json must be pure Python with zero spawn"


# --------------------------------------------------------------------- AC-16
def test_ac16_udid_platform_opt_in_and_tool_prechecks_zero_spawn(monkeypatch):
    targets = _need("app.targets")
    ios = _need("app.targets.ios")
    adapter = _adapter()
    calls = _guard_subprocess(monkeypatch)

    # missing UDID -> INVALID_ARGS (before platform/tool)
    no_udid = dict(PROFILE, config={})
    with pytest.raises(targets.TargetError) as exc:
        adapter.snapshot(
            no_udid, fixture_json=IOS_FIXTURE, enabled=True, platform="darwin"
        )
    assert exc.value.code == "INVALID_ARGS"

    bad_udid = dict(PROFILE, config={"udid": "not-a-udid!"})
    with pytest.raises(targets.TargetError) as exc:
        adapter.snapshot(
            bad_udid, fixture_json=IOS_FIXTURE, enabled=True, platform="darwin"
        )
    assert exc.value.code == "INVALID_ARGS"

    # UDID check precedes unsupported platform
    with pytest.raises(targets.TargetError) as exc:
        adapter.snapshot(
            no_udid, fixture_json=IOS_FIXTURE, enabled=True, platform="linux"
        )
    assert exc.value.code == "INVALID_ARGS"

    # non-macOS -> UNSUPPORTED_PLATFORM
    monkeypatch.setattr(sys, "platform", "linux")
    with pytest.raises(targets.TargetError) as exc:
        adapter.snapshot(
            PROFILE, fixture_json=None, enabled=True, platform="linux"
        )
    assert exc.value.code == "UNSUPPORTED_PLATFORM"

    # opt-in first -> TARGET_DISABLED
    with pytest.raises(targets.TargetError) as exc:
        adapter.snapshot(
            PROFILE, fixture_json=None, enabled=False, platform="darwin"
        )
    assert exc.value.code == "TARGET_DISABLED"
    with pytest.raises(targets.TargetError) as exc:
        adapter.snapshot(
            PROFILE, fixture_json=None, enabled=None, platform="darwin"
        )
    assert exc.value.code == "TARGET_DISABLED"
    with pytest.raises(targets.TargetError) as exc:
        adapter.snapshot(
            PROFILE, fixture_json=None, enabled=False, platform="linux"
        )
    assert exc.value.code == "TARGET_DISABLED"

    # missing axe/simctl -> TOOL_UNAVAILABLE
    with pytest.raises(targets.TargetError) as exc:
        adapter.snapshot(
            PROFILE,
            fixture_json=None,
            enabled=True,
            platform="darwin",
            tool_probe=lambda _name: None,
        )
    assert exc.value.code == "TOOL_UNAVAILABLE"
    assert calls == [], "precheck failures must spawn zero subprocesses"

    # a pure-Python parse works on every OS with 0 spawn
    env = ios.parse_axe_json(IOS_FIXTURE, "sid-any")
    assert env["target_kind"] == "ios"
    assert calls == []


# --------------------------------------------------------------------- AC-17
def test_ac17_touch_target_44pt_check_is_pure_python(monkeypatch):
    ios = _need("app.targets.ios")
    calls = _guard_subprocess(monkeypatch)

    ok = ios.parse_axe_json(IOS_FIXTURE[:2], "sid-ok")
    assert ios.check_touch_target_44pt(ok, 1.0) == []

    small = ios.parse_axe_json(
        [
            {
                "type": "Button",
                "title": "Tiny",
                "frame": {"x": 0, "y": 0, "width": 43, "height": 44},
                "children": [],
            }
        ],
        "sid-small",
    )
    violations = ios.check_touch_target_44pt(small, 1.0)
    assert [v["ref"] for v in violations] == [small["nodes"][0]["ref"]]

    edge_ok = ios.parse_axe_json(
        [
            {
                "type": "Button",
                "title": "Edge",
                "frame": {"x": 0, "y": 0, "width": 44, "height": 44},
                "children": [],
            }
        ],
        "sid-edge",
    )
    assert ios.check_touch_target_44pt(edge_ok, 1.0) == []

    # scale 2.0: 44pt == 88px, so 87px violates and 88px passes
    scaled_fail = ios.parse_axe_json(
        [
            {
                "type": "Button",
                "title": "S",
                "frame": {"x": 0, "y": 0, "width": 87, "height": 88},
                "children": [],
            }
        ],
        "sid-sf",
    )
    scaled_pass = ios.parse_axe_json(
        [
            {
                "type": "Button",
                "title": "S",
                "frame": {"x": 0, "y": 0, "width": 88, "height": 88},
                "children": [],
            }
        ],
        "sid-sp",
    )
    assert ios.check_touch_target_44pt(scaled_fail, 2.0)
    assert ios.check_touch_target_44pt(scaled_pass, 2.0) == []
    assert calls == [], "44pt check must not spawn external tools"


# --------------------------------------------------------------------- AC-18
def test_ac18_ios_allowlist_argv_and_opt_in_tool_zero_spawn(monkeypatch):
    targets = _need("app.targets")
    adapter = _adapter()

    guarded = _guard_subprocess(monkeypatch)
    fixture_env = adapter.snapshot(
        PROFILE, fixture_json=IOS_FIXTURE, enabled=True, platform="darwin"
    )
    fixture_sid = fixture_env["snapshot_id"]
    fixture_ref = fixture_env["nodes"][0]["ref"]
    with pytest.raises(targets.TargetError) as exc:
        adapter.act(fixture_sid, "e1", {"type": "tap"})
    assert exc.value.code == "INVALID_ARGS"
    with pytest.raises(targets.TargetError) as exc:
        adapter.act(fixture_sid, "@deadbeefdeadbeef:e1", {"type": "tap"})
    assert exc.value.code == "STALE_REF"
    with pytest.raises(targets.TargetError) as exc:
        adapter.act(fixture_sid, f"@{fixture_sid}:e99999", {"type": "tap"})
    assert exc.value.code == "STALE_REF"
    with pytest.raises(targets.TargetError) as exc:
        adapter.act(fixture_sid, fixture_ref, {"type": "explode"})
    assert exc.value.code == "INVALID_ARGS"
    assert guarded == [], "validation failures must spawn zero subprocesses"

    # live snapshot uses allowlisted [axe, describe-ui, --udid, UDID]
    calls = _capture_subprocess(monkeypatch, stdout=json.dumps(IOS_FIXTURE))
    env = adapter.snapshot(
        PROFILE,
        fixture_json=None,
        enabled=True,
        platform="darwin",
        tool_probe=lambda name: f"/usr/bin/{name}",
    )
    assert env["target_kind"] == "ios" and len(env["nodes"]) == 3
    assert calls, "live snapshot must call axe"
    snap_argv = calls[-1]
    assert _base_name(snap_argv[0]) == "axe"
    assert snap_argv[1:] == ["describe-ui", "--udid", UDID]

    sid = env["snapshot_id"]
    ref = env["nodes"][0]["ref"]

    tap = adapter.act(sid, ref, {"type": "tap"})
    assert tap["ok"] is True and tap["action"] == "tap" and tap["ref"] == ref
    tap_argv = calls[-1]
    assert _base_name(tap_argv[0]) == "axe"
    assert tap_argv[1:4] == ["tap", "--udid", UDID]
    assert tap_argv[4].isdigit() and tap_argv[5].isdigit()

    swipe = adapter.act(
        sid, ref, {"type": "swipe", "x1": 1, "y1": 2, "x2": 3, "y2": 4}
    )
    assert swipe["action"] == "swipe"
    swipe_argv = calls[-1]
    assert _base_name(swipe_argv[0]) == "axe"
    assert swipe_argv[1:4] == ["swipe", "--udid", UDID]
    assert swipe_argv[4:8] == ["1", "2", "3", "4"]

    launch = adapter.act(sid, None, {"type": "launch", "app_ref": "com.example.app"})
    assert launch["action"] == "launch"
    launch_argv = calls[-1]
    assert _base_name(launch_argv[0]) == "xcrun"
    assert launch_argv[1:] == ["simctl", "launch", UDID, "com.example.app"]

    for action in (
        {"type": "type", "text": "Login"},
        {"type": "back"},
        {"type": "explode"},
    ):
        with pytest.raises(targets.TargetError) as exc:
            adapter.act(sid, ref, action)
        assert exc.value.code == "INVALID_ARGS"
    calls_before_bad_app = len(calls)
    for bad_app in ("--console", "com.example;id", "com.example app"):
        with pytest.raises(targets.TargetError) as exc:
            adapter.act(sid, None, {"type": "launch", "app_ref": bad_app})
        assert exc.value.code == "INVALID_ARGS", bad_app
    assert len(calls) == calls_before_bad_app, "bad app_ref must not spawn"

    with pytest.raises(targets.TargetError) as exc:
        adapter.snapshot(PROFILE, fixture_json=IOS_FIXTURE, enabled=False, platform="linux")
    assert exc.value.code == "TARGET_DISABLED"

    guarded = _guard_subprocess(monkeypatch)
    with pytest.raises(targets.TargetError) as exc:
        adapter.snapshot(
            PROFILE,
            fixture_json=None,
            enabled=True,
            platform="darwin",
            tool_probe=lambda _name: None,
        )
    assert exc.value.code == "TOOL_UNAVAILABLE"
    assert guarded == [], "missing opt-in/tool must spawn zero subprocesses"

    # TM-2: timeout -> typed error; stderr masked; oversized stdout rejected pre-parse
    def _timeout(argv, *args, **kwargs):
        raise subprocess.TimeoutExpired(argv, 5)

    monkeypatch.setattr(subprocess, "run", _timeout)
    monkeypatch.setattr(subprocess, "check_output", _timeout)
    monkeypatch.setattr(subprocess, "Popen", _timeout)
    with pytest.raises(targets.TargetError):
        adapter.snapshot(
            PROFILE,
            fixture_json=None,
            enabled=True,
            platform="darwin",
            tool_probe=lambda name: f"/usr/bin/{name}",
        )

    raw_stderr_pw = "Hunter2" + "Pass!"

    def _stderr(argv, *args, **kwargs):
        return subprocess.CompletedProcess(
            argv, 1, stdout="", stderr=("pass" + "word=") + raw_stderr_pw
        )

    monkeypatch.setattr(subprocess, "run", _stderr)
    monkeypatch.setattr(subprocess, "check_output", _stderr)
    monkeypatch.setattr(
        subprocess,
        "Popen",
        _popen_factory(
            lambda: iter(()),
            lambda: iter([("pass" + "word=") + raw_stderr_pw + "\n"]),
            returncode=1,
        ),
    )
    with pytest.raises(targets.TargetError) as exc:
        adapter.snapshot(
            PROFILE,
            fixture_json=None,
            enabled=True,
            platform="darwin",
            tool_probe=lambda name: f"/usr/bin/{name}",
        )
    err_text = (
        str(exc.value.code)
        + " "
        + str(getattr(exc.value, "message", ""))
        + " "
        + json.dumps(getattr(exc.value, "details", {}))
    )
    assert raw_stderr_pw not in err_text
    assert PASSWORD in err_text

    def _huge(argv, *args, **kwargs):
        return subprocess.CompletedProcess(
            argv, 0, stdout=("x" * (5 * 1024 * 1024)), stderr=""
        )

    monkeypatch.setattr(subprocess, "run", _huge)
    monkeypatch.setattr(subprocess, "check_output", _huge)
    monkeypatch.setattr(
        subprocess,
        "Popen",
        _popen_factory(lambda: (b"x" * 65536 for _ in range(80)), returncode=0),
    )
    with pytest.raises(targets.TargetError):
        adapter.snapshot(
            PROFILE,
            fixture_json=None,
            enabled=True,
            platform="darwin",
            tool_probe=lambda name: f"/usr/bin/{name}",
        )

    # TM-7: streaming stdout is stopped at cap and the child killed before parse
    ios = _need("app.targets.ios")
    cap = int(getattr(ios, "MAX_TOOL_OUTPUT_BYTES", 1024 * 1024))
    chunk_size = 64 * 1024
    created = []

    def _no_buffer(argv, *args, **kwargs):
        raise AssertionError("stdout must stream via Popen, never buffer with subprocess.run")

    monkeypatch.setattr(subprocess, "run", _no_buffer)
    monkeypatch.setattr(subprocess, "check_output", _no_buffer)
    monkeypatch.setattr(
        subprocess,
        "Popen",
        _popen_factory(
            lambda: (b"x" * chunk_size for _ in range((cap * 4) // chunk_size + 4)),
            created=created,
        ),
    )
    parse_calls = []
    monkeypatch.setattr(
        ios,
        "parse_axe_json",
        lambda *args, **kwargs: parse_calls.append(1) or {},
    )
    with pytest.raises(targets.TargetError) as exc:
        adapter.snapshot(
            PROFILE,
            fixture_json=None,
            enabled=True,
            platform="darwin",
            tool_probe=lambda name: f"/usr/bin/{name}",
        )
    assert exc.value.code == "TARGET_ERROR"
    assert created, "oversized snapshot must spawn through Popen"
    proc = created[0]
    assert proc.terminated or proc.killed, "flooding child must be terminated/killed"
    assert proc.stdout.total_read <= cap + chunk_size
    assert parse_calls == [], "oversized stdout must never reach parse_axe_json"

    # BLOCK-1: hung child killed at deadline; stderr flood stopped at cap
    ios = _need("app.targets.ios")
    monkeypatch.setattr(ios, "_CMD_TIMEOUT_SECONDS", 0.15)
    hung_procs = []

    class _BlockingStream:
        def __init__(self, proc, text_mode):
            self._proc = proc
            self._text = text_mode
            self.total_read = 0

        def read(self, size=-1):
            deadline = time.monotonic() + 5.0
            while not (self._proc.terminated or self._proc.killed):
                if time.monotonic() >= deadline:
                    break
                time.sleep(0.01)
            return "" if self._text else b""

        def readline(self, size=-1):
            return self.read(size)

        def read1(self, size=-1):
            return self.read(size)

        def close(self):
            pass

    def _hung_popen(argv, *args, **kwargs):
        text_mode = bool(
            kwargs.get("text") or kwargs.get("universal_newlines") or kwargs.get("encoding")
        )
        proc = _StreamProc((), (), 0, text_mode)
        proc.stdout = _BlockingStream(proc, text_mode)
        proc.argv = [str(part) for part in argv]
        hung_procs.append(proc)
        return proc

    monkeypatch.setattr(subprocess, "Popen", _hung_popen)
    started = time.monotonic()
    with pytest.raises(targets.TargetError) as exc:
        adapter.snapshot(
            PROFILE,
            fixture_json=None,
            enabled=True,
            platform="darwin",
            tool_probe=lambda name: f"/usr/bin/{name}",
        )
    elapsed = time.monotonic() - started
    assert exc.value.code == "TARGET_ERROR"
    assert elapsed < 2.0, f"hung child deadline took {elapsed:.2f}s"
    assert hung_procs and (hung_procs[0].terminated or hung_procs[0].killed)

    flood_procs = []
    monkeypatch.setattr(
        subprocess,
        "Popen",
        _popen_factory(
            lambda: iter(()),
            lambda: (b"e" * chunk_size for _ in range((cap * 4) // chunk_size + 4)),
            created=flood_procs,
        ),
    )
    with pytest.raises(targets.TargetError) as exc:
        adapter.snapshot(
            PROFILE,
            fixture_json=None,
            enabled=True,
            platform="darwin",
            tool_probe=lambda name: f"/usr/bin/{name}",
        )
    assert exc.value.code == "TARGET_ERROR"
    assert flood_procs and (flood_procs[0].terminated or flood_procs[0].killed)
    assert flood_procs[0].stderr.total_read <= cap + chunk_size


# --------------------------------------------------------------------- AC-19
def test_ac19_ios_secrets_are_masked_with_placeholders(monkeypatch):
    ios = _need("app.targets.ios")
    raw_jwt = "eyJ" + "hbGciOiJIUzI1NiJ9." + "eyJzdWIiOiIxMjM0In0." + "sig" + "ABC123"
    raw_api = "sk-" + "proj-" + "AbCdEf1234567890"
    raw_pw = "Hunter2" + "Pass!"
    raw_private_body = "MIIE" + "pAIBAAKCAQEA"
    raw_private = (
        "-----BEGIN " + "RSA PRIVATE KEY-----\n"
        + raw_private_body
        + "\n-----END " + "RSA PRIVATE KEY-----"
    )
    fixture = [
        {
            "type": "StaticText",
            "title": ("tok" + "en=") + raw_jwt,
            "frame": {"x": 0, "y": 0, "width": 120, "height": 44},
            "children": [],
        },
        {
            "type": "StaticText",
            "title": ("api" + "_key=") + raw_api,
            "frame": {"x": 0, "y": 60, "width": 120, "height": 44},
            "children": [],
        },
        {
            "type": "StaticText",
            "title": ("pass" + "word=") + raw_pw,
            "frame": {"x": 0, "y": 120, "width": 120, "height": 44},
            "children": [],
        },
        {
            "type": "StaticText",
            "title": "postgres://user:" + raw_pw + "@db:5432/app",
            "frame": {"x": 0, "y": 180, "width": 120, "height": 44},
            "children": [],
        },
        {
            "type": "StaticText",
            "title": raw_private,
            "frame": {"x": 0, "y": 240, "width": 120, "height": 44},
            "children": [],
        },
    ]
    _guard_subprocess(monkeypatch)
    env = ios.parse_axe_json(fixture, "sid-secret")
    text = json.dumps(env)
    assert JWT in text and API_KEY in text
    assert PASSWORD in text and CONN_STR in text
    assert PRIVATE_KEY in text
    assert raw_jwt not in text and raw_api not in text and raw_pw not in text
    assert raw_private_body not in text
