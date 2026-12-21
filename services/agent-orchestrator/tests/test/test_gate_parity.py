"""F-102 acceptance oracles — local gate parity and PR/tag CI (AC-1..AC-4).

Wave 1, authored from ``ba/00-lean-spec.md`` (AC-1..AC-4, OD-1) and the F-102
feature brief before the script/workflow change lands.

Static contract oracle: reads ``scripts/test-all.ps1``, ``.github/workflows/ci.yml``
and ``apps/desktop-ui/package.json`` with stdlib only. No PowerShell execution,
no YAML library, no network, no sleeps. The script's exit propagation is pinned
from its text (a failed gate increments ``$bad`` and the script exits 1; an
all-green run exits 0), because running the full eight-gate script would take
minutes and belongs to the repository gate, not to a bounded unit test.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
SCRIPT = ROOT / "scripts" / "test-all.ps1"
WORKFLOW = ROOT / ".github" / "workflows" / "ci.yml"
UI_PACKAGE = ROOT / "apps" / "desktop-ui" / "package.json"

#: OD-1 default trigger paths (code + build + workflow surface).
REQUIRED_PATHS = (
    "crates/**",
    "services/**",
    "apps/**",
    "scripts/**",
    "Cargo.toml",
    "Cargo.lock",
    ".github/workflows/**",
)

GATE_COMMANDS = (
    "python -m pytest",
    "python -m ruff check",
    "scripts/check_layers.py",
    "cargo fmt --all -- --check",
    "cargo clippy --workspace --all-targets -- -D warnings",
    "cargo test --workspace",
    "tsc --noEmit",
)


def _text(path: Path) -> str:
    assert path.is_file(), f"missing {path}"
    return path.read_text(encoding="utf-8")


def _norm(text: str) -> str:
    return re.sub(r"\s+", " ", text.replace("`", " ")).strip()


def _script_gates(script: str) -> list[tuple[str, str]]:
    """(name, normalized command) for every ``Invoke-Gate -Name "..."`` call."""
    gates: list[tuple[str, str]] = []
    marks = [m.start() for m in re.finditer(r'Invoke-Gate\s+-Name\s+"', script)]
    for index, start in enumerate(marks):
        end = marks[index + 1] if index + 1 < len(marks) else len(script)
        chunk = script[start:end]
        name_match = re.search(r'-Name\s+"([^"]+)"', chunk)
        assert name_match is not None, f"Invoke-Gate without -Name in {chunk[:80]!r}"
        name = name_match.group(1)
        cmds = re.findall(r"-Command\s+(?:'([^']*)'|\"([^\"]*)\"|\$(\w+))", chunk)
        command = " ".join(a or b or ("$" + c) for a, b, c in cmds)
        gates.append((name, _norm(command)))
    return gates


def _top_section(text: str, key: str) -> str:
    """The indented body under a top-level ``key:`` line."""
    lines = text.splitlines()
    for index, line in enumerate(lines):
        if re.match(rf"^{re.escape(key)}:\s*(?:#.*)?$", line):
            body: list[str] = []
            for nxt in lines[index + 1 :]:
                if nxt and not nxt.startswith((" ", "\t", "#")):
                    break
                body.append(nxt)
            return "\n".join(body)
    return ""


def _block(section: str, key: str, indent: int = 2) -> str:
    """One indented key block inside ``section`` (stops at a sibling key)."""
    lines = section.splitlines()
    prefix = " " * indent
    pattern = re.compile(rf"^{prefix}{re.escape(key)}:\s*(?:#.*)?$")
    for index, line in enumerate(lines):
        if pattern.match(line):
            body: list[str] = []
            for nxt in lines[index + 1 :]:
                if not nxt.strip() or nxt.lstrip().startswith("#"):
                    body.append(nxt)
                    continue
                current = len(nxt) - len(nxt.lstrip(" "))
                if current <= indent:
                    break
                body.append(nxt)
            return "\n".join(body)
    return ""


def _list_values(block: str, key: str) -> list[str]:
    """Block-list values (``- item``) or flow-list values under ``key:``."""
    lines = block.splitlines()
    for index, line in enumerate(lines):
        match = re.match(rf"^(\s*){re.escape(key)}:\s*(.*?)\s*(?:#.*)?$", line)
        if not match:
            continue
        base_indent = len(match.group(1))
        rest = match.group(2).strip()
        if rest.startswith("["):
            inner = rest.strip("[]")
            return [v.strip().strip("'\"") for v in inner.split(",") if v.strip()]
        values: list[str] = []
        for nxt in lines[index + 1 :]:
            if not nxt.strip() or nxt.lstrip().startswith("#"):
                continue
            current = len(nxt) - len(nxt.lstrip(" "))
            if current <= base_indent:
                break
            item = re.match(r"^\s*-\s*(.+?)\s*(?:#.*)?$", nxt)
            if item:
                values.append(item.group(1).strip().strip("'\""))
        return values
    return []


def _jobs(text: str) -> dict[str, str]:
    section = _top_section(text, "jobs")
    jobs: dict[str, list[str]] = {}
    current = ""
    for line in section.splitlines():
        match = re.match(r"^  ([A-Za-z0-9_-]+):\s*(?:#.*)?$", line)
        if match:
            current = match.group(1)
            jobs[current] = []
        elif current:
            jobs[current].append(line)
    return {name: "\n".join(body) for name, body in jobs.items()}


# -- AC-1 --------------------------------------------------------------------


def test_f102_ac1_test_all_script_runs_all_eight_gates_in_eight_rows() -> None:
    script = _text(SCRIPT)
    gates = _script_gates(script)
    assert gates, "no Invoke-Gate call found in scripts/test-all.ps1"
    commands_text = "\n".join(cmd for _, cmd in gates)
    missing = [cmd for cmd in GATE_COMMANDS if cmd not in commands_text]
    assert not missing, (
        "scripts/test-all.ps1 misses gate command(s) "
        f"{missing}; found commands={[cmd for _, cmd in gates]}"
    )
    assert "node --test" in script, "scripts/test-all.ps1 must run node --test (UI tier)"
    node_gate = [name for name, _ in gates if "node --test" in name.lower()]
    assert node_gate, f"no Invoke-Gate row named for node --test; gates={[n for n, _ in gates]}"

    non_build = [(name, cmd) for name, cmd in gates if "build" not in name.lower()]
    assert len(non_build) == 8, (
        "the TONG KET table must print exactly 8 tiers (pytest, ruff, check_layers, "
        "cargo fmt, clippy, cargo test, node --test, tsc --noEmit); found "
        f"{len(non_build)}: {[name for name, _ in non_build]}"
    )

    rust_start = re.search(r"if\s*\(\s*-not\s+\$SkipRust\s*\)", script)
    assert rust_start, "the -SkipRust gate guard disappeared from scripts/test-all.ps1"
    ui_start = re.search(r"if\s*\(\s*-not\s+\$SkipUi\s*\)", script)
    rust_block = script[rust_start.start() : ui_start.start() if ui_start else len(script)]
    for cmd in (
        "cargo fmt --all -- --check",
        "cargo clippy --workspace --all-targets -- -D warnings",
        "cargo test --workspace",
    ):
        assert cmd in rust_block, f"{cmd!r} must sit inside the -SkipRust block"

    # exit propagation: a red tier increments $bad and the script exits 1; green exits 0.
    assert re.search(r"if\s*\(\s*\$bad\s*-gt\s*0\s*\)\s*\{[^}]*exit\s+1", script, re.S), (
        "scripts/test-all.ps1 must exit 1 when any tier is red"
    )
    assert re.search(r"if\s*\(\s*\$r\.Exit\s*-ne\s*0\s*\)\s*\{\s*\$bad\+\+", script) or (
        "$bad++" in script
    ), "a non-zero gate exit must increment $bad"
    assert re.search(r"(?m)^\s*exit\s+0\s*$", script), (
        "scripts/test-all.ps1 must exit 0 when every tier is green"
    )


# -- AC-2 --------------------------------------------------------------------


def test_f102_ac2_ci_triggers_pr_and_branches_and_jobs_run_full_gates() -> None:
    workflow = _text(WORKFLOW)
    on_block = _top_section(workflow, "on")
    assert on_block, ".github/workflows/ci.yml has no on: trigger block"
    push = _block(on_block, "push")
    pull_request = _block(on_block, "pull_request")
    assert push, "ci.yml must keep the on.push trigger"
    assert pull_request.strip(), (
        "ci.yml must trigger on pull_request (F-102 AC-2); on: has only "
        f"{[line.strip() for line in on_block.splitlines() if line.strip()]}"
    )
    assert "workflow_dispatch" in on_block, "workflow_dispatch trigger must stay"
    assert "tags:" in push and "v[0-9]" in push, "push.tags SemVer release trigger must stay"
    assert "branches" in push, (
        "on.push must add a branches trigger (push.branches: [main]) beside tags"
    )

    jobs = _jobs(workflow)
    for name in ("rust", "python", "desktop-ui", "invariants"):
        assert name in jobs, f"ci.yml lost job {name!r}; jobs={sorted(jobs)}"
    for cmd in (
        "cargo fmt --all -- --check",
        "cargo clippy --workspace --all-targets -- -D warnings",
        "cargo test --workspace",
    ):
        assert cmd in jobs["rust"], f"rust job missing {cmd!r}"
    assert "ruff check" in jobs["python"], "python job missing ruff check"
    assert "pytest" in jobs["python"], "python job missing pytest"
    assert "check_layers.py" in jobs["invariants"], "invariants job missing check_layers.py"

    ui_job = jobs["desktop-ui"]
    package = json.loads(_text(UI_PACKAGE))
    scripts = package.get("scripts", {})
    invoked = [match.group(1) for match in re.finditer(r"npm run ([\w:.-]+)", ui_job)]
    expanded = ui_job + "\n" + "\n".join(str(scripts.get(name, "")) for name in invoked)
    typecheck_ok = "tsc --noEmit" in expanded or (
        "npm run typecheck" in ui_job and "tsc --noEmit" in str(scripts.get("typecheck", ""))
    )
    assert typecheck_ok, "desktop-ui job must run tsc --noEmit (directly or via npm run typecheck)"
    assert "node --test" in expanded, (
        "desktop-ui CI job must run node --test for apps/desktop-ui/tests/**/*.test.ts"
    )
    assert ".test.ts" in expanded and "tests" in expanded, (
        "desktop-ui CI job's node --test must use the same apps/desktop-ui/tests/**/*.test.ts list"
    )
    assert "npm run build" in ui_job or "build" in invoked, "desktop-ui job must keep the build step"


# -- AC-3 --------------------------------------------------------------------


def test_f102_ac3_concurrency_cancels_only_pull_requests_and_keeps_tag_job() -> None:
    workflow = _text(WORKFLOW)
    concurrency = _top_section(workflow, "concurrency")
    assert concurrency, "ci.yml has no concurrency block"
    group_match = re.search(r"^\s*group:\s*(.+?)\s*$", concurrency, re.M)
    cancel_match = re.search(r"^\s*cancel-in-progress:\s*(.+?)\s*$", concurrency, re.M)
    assert group_match, "concurrency.group is missing"
    assert cancel_match, "concurrency.cancel-in-progress is missing"
    group = group_match.group(1)
    cancel = cancel_match.group(1)

    assert "github.ref" in group, f"concurrency.group must key on the ref; got {group!r}"
    assert "github.event_name" in group, (
        "concurrency.group must include the event name so a PR run cannot cancel a tag run; "
        f"got {group!r}"
    )
    assert cancel.strip().lower() not in ("true", "false"), (
        f"cancel-in-progress must be a pull_request-only expression, not {cancel.strip()!r}"
    )
    _assert_cancel_expression(cancel)

    on_block = _top_section(workflow, "on")
    push = _block(on_block, "push")
    pull_request_trigger = _block(on_block, "pull_request")
    assert pull_request_trigger.strip(), "pull_request trigger missing"
    assert "v[0-9]" in push and "tags:" in push, "tag release trigger must stay"

    jobs = _jobs(workflow)
    for name in ("rust", "python", "desktop-ui", "invariants"):
        assert name in jobs, f"job {name!r} missing"
        job_if = re.search(r"^\s{4}if:\s*(.+)$", jobs[name], re.M)
        if job_if:
            condition = job_if.group(1)
            assert "pull_request" not in condition and "github.event_name" not in condition, (
                f"job {name!r} must still run on tag pushes; job-level if: {condition!r}"
            )


def _assert_cancel_expression(value: str) -> None:
    """The expression is true for pull_request and false for tag/branch pushes."""
    text = value.strip()
    matches = re.findall(
        r"github\.event_name\s*==\s*['\"]pull_request['\"]", text
    )
    assert matches, (
        "cancel-in-progress must be guarded by github.event_name == 'pull_request' "
        f"so tag runs are never cancelled; got {value!r}"
    )
    assert "!=" not in text, f"cancel-in-progress inverts the pull_request guard: {value!r}"
    assert "||" not in text, (
        f"cancel-in-progress must be true only for pull_request, not an OR: {value!r}"
    )
    assert _eval_github_if(text, "pull_request") is True
    assert _eval_github_if(text, "push") is False
    assert _eval_github_if(text, "workflow_dispatch") is False


def _eval_github_if(expr: str, event_name: str) -> bool:
    """Evaluate the tiny subset of GitHub expressions the cancel guard may use."""
    inner = expr.strip()
    match = re.match(r"^\$\{\{\s*(.*?)\s*\}\}$", inner, re.S)
    if match:
        inner = match.group(1).strip()
    or_parts = re.split(r"\s*\|\|\s*", inner)
    results = []
    for part in or_parts:
        and_parts = re.split(r"\s*&&\s*", part)
        results.append(
            all(
                _eval_atom(atom.strip(), event_name) for atom in and_parts
            )
        )
    return any(results)


def _eval_atom(atom: str, event_name: str) -> bool:
    if atom.lower() == "true":
        return True
    if atom.lower() == "false":
        return False
    negated = False
    if atom.startswith("!"):
        negated = True
        atom = atom[1:].strip()
    match = re.match(
        r"^github\.event_name\s*(==|!=)\s*['\"]([^'\"]+)['\"]$", atom
    )
    if match:
        op, expected = match.groups()
        result = event_name == expected if op == "==" else event_name != expected
        return (not result) if negated else result
    # Any other GitHub context is treated as false: a cancellation guard must
    # hinge on the event name only.
    return negated


# -- AC-4 --------------------------------------------------------------------


def test_f102_ac4_path_filters_cover_code_and_ignore_docs_only_changes() -> None:
    workflow = _text(WORKFLOW)
    on_block = _top_section(workflow, "on")
    push = _block(on_block, "push")
    pull_request = _block(on_block, "pull_request")
    assert push, "on.push block missing"
    assert pull_request.strip(), "on.pull_request block missing"

    push_paths = _list_values(push, "paths")
    pr_paths = _list_values(pull_request, "paths")
    assert push_paths, "on.push.paths filter is missing (AC-4 / OD-1)"
    assert pr_paths, "on.pull_request.paths filter is missing (AC-4 / OD-1)"

    for label, values in (("push", push_paths), ("pull_request", pr_paths)):
        missing = [path for path in REQUIRED_PATHS if path not in values]
        assert not missing, (
            f"{label}.paths misses required path(s) {missing}; got {values}"
        )
        assert "docs/**" not in values, f"{label}.paths must not include docs/**"
        assert "**" not in values, (
            f"{label}.paths must not use a catch-all '**' (docs-only changes would trigger CI)"
        )

    branches = _list_values(push, "branches")
    assert "main" in branches, f"push.branches must include main (OD-1); got {branches}"
    pr_branches = _list_values(pull_request, "branches")
    assert not pr_branches or "main" in pr_branches, (
        f"pull_request.branches, when present, must target main; got {pr_branches}"
    )

    # docs/** is not in the include list, so a docs-only diff matches none of the
    # path filters and runs no workflow.
    assert all(not path.startswith("docs") for path in push_paths + pr_paths)
