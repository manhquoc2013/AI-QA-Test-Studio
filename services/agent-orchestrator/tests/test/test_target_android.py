"""M-021 / F-075 acceptance oracles — Android Device Adapter (AC-9..AC-14).

Wave 1: authored from ``ba/00-lean-spec.md``, the F-075 feature brief and
``design/00-design-plan.md`` (D-1, D-2, D-3) before implementation; expected
red until ``app.targets.android`` ships. No real device, no ``adb`` binary and
no network: XML replay fixtures plus monkeypatched subprocess guards.
"""
from __future__ import annotations

import json
import re
import shutil
import subprocess
import time

import pytest

from app.security.secret_masker import CONN_STR, JWT, PASSWORD, PRIVATE_KEY

ENVELOPE_KEYS = {
    "nodes",
    "snapshot_id",
    "target_kind",
    "truncated",
    "complete",
    "app_ref",
    "device_ref",
}
PROJECT_ID = "proj-m021"
SERIAL = "emulator-5554"
_PASSWORD_FALSE = "pass" + 'word="false"'
PROFILE = {
    "id": "prof-android",
    "project_id": PROJECT_ID,
    "kind": "android",
    "name": "emu",
    "config": {"serial": SERIAL, "density_dpi": 160},
}

ANDROID_XML = ("""<?xml version='1.0' encoding='UTF-8' standalone='yes' ?>
<hierarchy rotation="0">
  <node index="0" text="Login" resource-id="com.example:id/login" class="android.widget.Button" package="com.example" content-desc="" clickable="true" checkable="false" checked="false" focusable="true" focused="false" scrollable="false" long-clickable="false" __PWD__ selected="false" bounds="[0,0,480,120]" />
  <node index="1" text="" resource-id="com.example:id/email" class="android.widget.EditText" package="com.example" content-desc="Email" clickable="true" checkable="false" checked="false" focusable="true" focused="false" scrollable="false" long-clickable="false" __PWD__ selected="false" bounds="[0,140,480,260]" />
  <node index="2" text="Welcome" resource-id="" class="android.widget.TextView" package="com.example" content-desc="" clickable="false" checkable="false" checked="false" focusable="false" focused="false" scrollable="false" long-clickable="false" __PWD__ selected="false" bounds="[0,280,480,340]" />
</hierarchy>
""").replace("__PWD__", _PASSWORD_FALSE)


def _need(module_name: str):
    import importlib

    try:
        return importlib.import_module(module_name)
    except ImportError as exc:
        pytest.fail(
            f"{module_name} is not importable yet (expected-red pre-implementation): {exc}"
        )


def _adapter():
    android = _need("app.targets.android")
    _need("app.targets")
    return android.AndroidTargetAdapter()


def _xml(nodes: list[tuple[str, str, bool, str]]) -> str:
    parts = [
        "<?xml version='1.0' encoding='UTF-8' standalone='yes' ?>",
        '<hierarchy rotation="0">',
    ]
    for index, (text, desc, clickable, bounds) in enumerate(nodes):
        parts.append(
            f'<node index="{index}" text="{text}" resource-id="" '
            f'class="android.widget.Button" package="com.example" '
            f'content-desc="{desc}" clickable="{str(clickable).lower()}" '
            f'checkable="false" checked="false" focusable="true" focused="false" '
            f'scrollable="false" long-clickable="false" {_PASSWORD_FALSE} '
            f'selected="false" bounds="{bounds}" />'
        )
    parts.append("</hierarchy>")
    return "\n".join(parts)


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
        self.stdout = b""
        self.stderr = b""

    def communicate(self, input=None, timeout=None):
        return (b"", b"")

    def wait(self, timeout=None):
        return 0


def _capture_subprocess(monkeypatch):
    calls: list[list[str]] = []

    def _run(argv, *args, **kwargs):
        assert kwargs.get("shell", False) is False, "argv list only, never shell=True"
        calls.append([str(part) for part in argv])
        return subprocess.CompletedProcess(argv, 0, stdout="", stderr="")

    def _popen(argv, *args, **kwargs):
        assert kwargs.get("shell", False) is False, "argv list only, never shell=True"
        calls.append([str(part) for part in argv])
        return _FakePopen(argv, **kwargs)

    monkeypatch.setattr(subprocess, "run", _run)
    monkeypatch.setattr(subprocess, "check_output", _run)
    monkeypatch.setattr(subprocess, "Popen", _popen)
    monkeypatch.setattr(shutil, "which", lambda _name: "/usr/bin/adb")
    return calls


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


def _snapshot(adapter, xml: str = ANDROID_XML):
    return adapter.snapshot(PROFILE, fixture_xml=xml, enabled=True)


# --------------------------------------------------------------------- AC-9
def test_ac9_uiautomator_fixture_snapshot_under_5s_capped_at_150_with_refs():
    adapter = _adapter()
    started = time.monotonic()
    env = _snapshot(adapter)
    elapsed = time.monotonic() - started
    assert elapsed < 5.0, f"fixture replay took {elapsed:.2f}s"

    assert set(env.keys()) == ENVELOPE_KEYS
    assert env["target_kind"] == "android"
    assert env["truncated"] is False and env["complete"] is True
    assert len(env["nodes"]) <= 150 and len(env["nodes"]) == 3
    sid = env["snapshot_id"]
    ref_re = re.compile(rf"^@{re.escape(sid)}:e\d+$")
    for node in env["nodes"]:
        assert ref_re.match(node["ref"])
        assert isinstance(node["bounds_px"], list) and len(node["bounds_px"]) == 4
        assert isinstance(node["clickable"], bool)
        assert "role" in node and "name" in node and "value" in node

    clickable_named = [n for n in env["nodes"] if n["clickable"] and n["name"]]
    assert clickable_named, "fixture must expose clickable named nodes"
    for node in clickable_named:
        assert ref_re.match(node["ref"])
    names = {n["name"] for n in env["nodes"]}
    assert {"Login", "Email", "Welcome"} <= names

    wide_xml = _xml(
        [(f"Item {i}", "", True, f"[0,{i * 10},100,{i * 10 + 40}]") for i in range(160)]
    )
    wide = _snapshot(adapter, wide_xml)
    assert len(wide["nodes"]) == 150
    assert wide["truncated"] is True and wide["complete"] is False

    # DOCTYPE/ENTITY must never be parsed (XXE guard)
    targets = _need("app.targets")
    android = _need("app.targets.android")
    for prolog in (
        "<!DOCTYPE foo [<!ENTITY xxe SYSTEM 'file:///etc/passwd'>]>",
        "<!doctype foo>",
        "<!entity xxe 'x'>",
        "<!DoCtYpE foo [<!EnTiTy e 'x'>]>",
        "<!ELEMENT x>",
        "<!ATTLIST x>",
    ):
        evil = (
            prolog
            + '<hierarchy><node text="x" clickable="false" bounds="[0,0,10,10]" /></hierarchy>'
        )
        with pytest.raises(targets.TargetError) as exc:
            android.parse_uiautomator_xml(evil, "sid")
        assert exc.value.code == "INVALID_ARGS", prolog


# --------------------------------------------------------------------- AC-10
def test_ac10_strip_diacritics_and_lossy_flag_on_type_action(monkeypatch):
    android = _need("app.targets.android")
    adapter = _adapter()
    stripped, lossy = android.strip_diacritics("Đặt hàng")
    assert stripped == "Dat hang" and lossy is True
    same, same_lossy = android.strip_diacritics("Login 123")
    assert same == "Login 123" and same_lossy is False

    calls = _capture_subprocess(monkeypatch)
    env = _snapshot(adapter)
    sid = env["snapshot_id"]
    ref = env["nodes"][0]["ref"]

    result = adapter.act(sid, ref, {"type": "type", "text": "Đặt hàng"})
    assert result["ok"] is True
    assert result["lossy"] is True
    assert result["action"] == "type"
    assert result["ref"] == ref and result["snapshot_id"] == sid
    assert calls, "type action must invoke adb through the allowlist"
    assert calls[-1][-1] == "Dat hang"

    result2 = adapter.act(sid, ref, {"type": "type", "text": "Login"})
    assert result2["lossy"] is False
    assert calls[-1][-1] == "Login"


# --------------------------------------------------------------------- AC-11
def test_ac11_touch_target_48dp_and_missing_name_checks_are_pure_python(
    tmp_path, monkeypatch
):
    android = _need("app.targets.android")
    parse = android.parse_uiautomator_xml
    calls = _guard_subprocess(monkeypatch)

    pass_xml = _xml([("Ok", "", True, "[0,0,480,120]")])
    pass_env = parse(pass_xml, "sid-pass")
    assert android.check_touch_target_48dp(pass_env, 160) == []
    assert android.check_no_name(pass_env) == []

    small_xml = _xml([("Tiny", "", True, "[0,0,40,100]")])
    small_env = parse(small_xml, "sid-small")
    violations = android.check_touch_target_48dp(small_env, 160)
    assert [v["ref"] for v in violations] == [small_env["nodes"][0]["ref"]]

    boundary_pass = parse(_xml([("Edge", "", True, "[0,0,48,48]")]), "sid-b")
    boundary_fail = parse(_xml([("Edge", "", True, "[0,0,47,48]")]), "sid-b2")
    assert android.check_touch_target_48dp(boundary_pass, 160) == []
    assert android.check_touch_target_48dp(boundary_fail, 160)
    # at 320 dpi the 48dp floor is 96px, so 95px is the new boundary
    assert android.check_touch_target_48dp(parse(_xml([("D", "", True, "[0,0,96,48]")]), "s1"), 320) == []
    assert android.check_touch_target_48dp(parse(_xml([("D", "", True, "[0,0,95,48]")]), "s2"), 320)

    unnamed_xml = _xml([("", "", True, "[0,0,480,120]"), ("Named", "", True, "[0,0,480,120]")])
    unnamed_env = parse(unnamed_xml, "sid-u")
    missing = android.check_no_name(unnamed_env)
    assert [n["ref"] for n in missing] == [unnamed_env["nodes"][0]["ref"]]
    assert calls == [], "snapshot checks must not spawn external tools"


# --------------------------------------------------------------------- AC-12
def test_ac12_android_act_ref_validation_and_allowlist_argv(monkeypatch):
    targets = _need("app.targets")
    adapter = _adapter()
    env = _snapshot(adapter)
    sid = env["snapshot_id"]
    ref = env["nodes"][0]["ref"]

    # validation errors: zero spawn
    guarded = _guard_subprocess(monkeypatch)
    with pytest.raises(targets.TargetError) as exc:
        adapter.act(sid, "e1", {"type": "tap"})
    assert exc.value.code == "INVALID_ARGS"
    with pytest.raises(targets.TargetError) as exc:
        adapter.act(sid, "@0000000000000000:e1", {"type": "tap"})
    assert exc.value.code == "STALE_REF"
    with pytest.raises(targets.TargetError) as exc:
        adapter.act(sid, f"@{sid}:e99999", {"type": "tap"})
    assert exc.value.code == "STALE_REF"
    with pytest.raises(targets.TargetError) as exc:
        adapter.act(sid, ref, {"type": "explode"})
    assert exc.value.code == "INVALID_ARGS"
    for bad_text in (
        "a;b",
        "a|b",
        "a&b",
        "a$(id)",
        "a`id`",
        "a>b",
        'a"b',
        "a'b",
        "a\nb",
        "a\\b",
        "a\tb",
        "a\x00b",
    ):
        with pytest.raises(targets.TargetError) as exc:
            adapter.act(sid, ref, {"type": "type", "text": bad_text})
        assert exc.value.code == "INVALID_ARGS", bad_text
    for bad_serial in ("emu;rm -rf /", "-s", "emu\\serial", "emu serial"):
        bad_profile = {
            "id": "prof-bad",
            "project_id": PROJECT_ID,
            "kind": "android",
            "name": "bad",
            "config": {"serial": bad_serial},
        }
        with pytest.raises(targets.TargetError) as exc:
            adapter.snapshot(bad_profile, fixture_xml=ANDROID_XML, enabled=True)
        assert exc.value.code == "INVALID_ARGS", bad_serial
    for bad_app in ("-p", "--help", "com.example app", "com.example;id"):
        with pytest.raises(targets.TargetError) as exc:
            adapter.act(sid, None, {"type": "launch", "app_ref": bad_app})
        assert exc.value.code == "INVALID_ARGS", bad_app
    assert guarded == [], "validation failures must never spawn"

    calls = _capture_subprocess(monkeypatch)
    tap = adapter.act(sid, ref, {"type": "tap"})
    assert tap["ok"] is True and tap["action"] == "tap"
    assert tap["ref"] == ref and tap["snapshot_id"] == sid
    assert [part.rsplit("/", 1)[-1] for part in calls[-1][:1]] == ["adb"]
    assert calls[-1][1:7] == ["-s", SERIAL, "shell", "input", "tap", "240"]
    assert calls[-1][7] == "60"

    typ = adapter.act(sid, ref, {"type": "type", "text": "Hello"})
    assert typ["action"] == "type" and typ["lossy"] is False
    assert calls[-1][1:7] == ["-s", SERIAL, "shell", "input", "text", "Hello"]

    swipe = adapter.act(sid, ref, {"type": "swipe", "x1": 10, "y1": 20, "x2": 30, "y2": 40})
    assert swipe["action"] == "swipe"
    assert calls[-1][1:11] == [
        "-s",
        SERIAL,
        "shell",
        "input",
        "swipe",
        "10",
        "20",
        "30",
        "40",
        "300",
    ]

    back = adapter.act(sid, None, {"type": "back"})
    assert back["action"] == "back" and back["ref"] is None
    assert calls[-1][1:] == ["-s", SERIAL, "shell", "input", "keyevent", "4"]

    launch = adapter.act(sid, None, {"type": "launch", "app_ref": "com.example.app"})
    assert launch["action"] == "launch"
    assert calls[-1][1:] == [
        "-s",
        SERIAL,
        "shell",
        "monkey",
        "-p",
        "com.example.app",
        "-c",
        "android.intent.category.LAUNCHER",
        "1",
    ]

    with pytest.raises(targets.TargetError) as exc:
        adapter.act(sid, None, {"type": "launch", "app_ref": "com.example;id"})
    assert exc.value.code == "INVALID_ARGS"

    # TM-2: timeout -> typed error; stderr masked; oversized stdout rejected pre-parse
    def _timeout(argv, *args, **kwargs):
        raise subprocess.TimeoutExpired(argv, 5)

    monkeypatch.setattr(subprocess, "run", _timeout)
    monkeypatch.setattr(subprocess, "check_output", _timeout)
    monkeypatch.setattr(subprocess, "Popen", _timeout)
    with pytest.raises(targets.TargetError):
        adapter.act(sid, ref, {"type": "tap"})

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
        adapter.act(sid, ref, {"type": "tap"})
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
            fixture_xml=None,
            enabled=True,
            tool_probe=lambda _name: "/usr/bin/adb",
        )

    # TM-7: streaming stdout is stopped at cap and the child killed before parse
    android = _need("app.targets.android")
    cap = int(getattr(android, "MAX_TOOL_OUTPUT_BYTES", 1024 * 1024))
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
    monkeypatch.setattr(shutil, "which", lambda _name: "/usr/bin/adb")
    parse_calls = []
    monkeypatch.setattr(
        android,
        "parse_uiautomator_xml",
        lambda *args, **kwargs: parse_calls.append(1) or {},
    )
    with pytest.raises(targets.TargetError) as exc:
        adapter.snapshot(
            PROFILE,
            fixture_xml=None,
            enabled=True,
            tool_probe=lambda _name: "/usr/bin/adb",
        )
    assert exc.value.code == "TARGET_ERROR"
    assert created, "oversized snapshot must spawn through Popen"
    proc = created[0]
    assert proc.terminated or proc.killed, "flooding child must be terminated/killed"
    assert proc.stdout.total_read <= cap + chunk_size
    assert parse_calls == [], "oversized stdout must never reach parse_uiautomator_xml"

    # BLOCK-1: hung child killed at deadline; stderr flood stopped at cap
    android = _need("app.targets.android")
    monkeypatch.setattr(android, "_CMD_TIMEOUT_SECONDS", 0.15)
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
            fixture_xml=None,
            enabled=True,
            tool_probe=lambda _name: "/usr/bin/adb",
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
            fixture_xml=None,
            enabled=True,
            tool_probe=lambda _name: "/usr/bin/adb",
        )
    assert exc.value.code == "TARGET_ERROR"
    assert flood_procs and (flood_procs[0].terminated or flood_procs[0].killed)
    assert flood_procs[0].stderr.total_read <= cap + chunk_size


# --------------------------------------------------------------------- AC-13
def test_ac13_missing_opt_in_or_adb_is_typed_error_zero_spawn(monkeypatch):
    targets = _need("app.targets")
    adapter = _adapter()
    calls = _guard_subprocess(monkeypatch)

    for enabled in (False, None):
        with pytest.raises(targets.TargetError) as exc:
            adapter.snapshot(PROFILE, fixture_xml=ANDROID_XML, enabled=enabled)
        assert exc.value.code == "TARGET_DISABLED"

    with pytest.raises(targets.TargetError) as exc:
        adapter.snapshot(
            PROFILE, fixture_xml=ANDROID_XML, enabled=True, tool_probe=lambda _n: None
        )
    assert exc.value.code == "TOOL_UNAVAILABLE"
    assert calls == [], "missing opt-in/adb must spawn zero subprocesses"


# --------------------------------------------------------------------- AC-14
def test_ac14_android_secrets_are_masked_before_return(monkeypatch):
    adapter = _adapter()
    raw_jwt = "eyJ" + "hbGciOiJIUzI1NiJ9." + "eyJzdWIiOiIxMjM0In0." + "sig" + "ABC123"
    raw_pw = "Hunter2" + "Pass!"
    raw_private_body = "MIIE" + "pAIBAAKCAQEA"
    raw_private = (
        "-----BEGIN " + "RSA PRIVATE KEY-----&#10;"
        + raw_private_body
        + "&#10;-----END " + "RSA PRIVATE KEY-----"
    )
    xml = _xml(
        [
            (("tok" + "en=") + raw_jwt, "", False, "[0,0,200,40]"),
            (("pass" + "word=") + raw_pw, "", False, "[0,50,200,90]"),
            (
                "Data Source=.;Server=db01;" + ("Pass" + "word=") + raw_pw + ";",
                "",
                False,
                "[0,100,200,140]",
            ),
            (raw_private, "", False, "[0,150,200,190]"),
            ("Login", "", True, "[0,100,200,160]"),
        ]
    )
    env = _snapshot(adapter, xml)
    text = json.dumps(env)
    assert (JWT in text) or (PASSWORD in text)
    assert CONN_STR in text or PASSWORD in text
    assert PRIVATE_KEY in text
    assert raw_jwt not in text
    assert raw_pw not in text
    assert raw_private_body not in text

    _capture_subprocess(monkeypatch)
    ref = env["nodes"][0]["ref"]
    result = adapter.act(
        env["snapshot_id"], ref, {"type": "type", "text": ("pass" + "word=") + raw_pw}
    )
    result_text = json.dumps(result)
    assert raw_pw not in result_text
