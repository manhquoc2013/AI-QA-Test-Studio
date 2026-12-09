"""M-014 / F-048 acceptance oracle: the rule gate (C6, D2).

AC-F048-3: a ``block`` finding names rule / path / line and stops the artifact
from entering the pipeline; ``warn`` only records. T-09: a catastrophic pattern
and a multi-megabyte line are bounded (no hang, no unbounded backtracking).
"""
from __future__ import annotations

import importlib
import json
import time

import pytest


def _ext(name):
    try:
        return importlib.import_module(f"app.extensions.{name}")
    except ModuleNotFoundError as exc:
        pytest.fail(f"missing implementation seam app.extensions.{name}: {exc}")


def _rule(severity="block", pattern=r"eval\(", ident="R-X"):
    return {
        "schema_version": 1,
        "id": ident,
        "kind": "rule",
        "name": f"gate {ident}",
        "version": "1.0.0",
        "requires": {},
        "permissions": {"fs_read": [], "fs_write": [], "hosts": []},
        "trigger": "after_generate",
        "severity": severity,
        "pattern": pattern,
        "paths": ["**/*.py"],
    }


def _engine(tmp_path, rules):
    root = tmp_path / "ext"
    for index, payload in enumerate(rules):
        directory = root / "project" / "rules"
        directory.mkdir(parents=True, exist_ok=True)
        (directory / f"r{index}.json").write_text(json.dumps(payload), encoding="utf-8")
    loader = _ext("loader")
    outcome = loader.load_extensions(root)
    report = getattr(outcome, "report", outcome)
    resolved = getattr(report, "rules", None) or getattr(outcome, "rules", None) or getattr(
        report, "resolved", None
    )
    return _ext("rule_engine").RuleEngine(resolved), resolved


def _artifact(tmp_path, body):
    path = tmp_path / "out" / "gen" / "case.py"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(body, encoding="utf-8")
    return {"gen/case.py": path}


def test_block_finding_names_rule_path_and_line(tmp_path):
    """AC-F048-3: ``eval(`` on line 3 is a block finding with a location."""
    engine, _ = _engine(tmp_path, [_rule()])
    findings = engine.apply("after_generate", _artifact(tmp_path, "a = 1\nb = 2\neval(user)\n"))
    assert len(findings) == 1
    finding = findings[0]
    assert getattr(finding, "rule_id", None) == "R-X"
    assert str(getattr(finding, "path", getattr(finding, "target", ""))).endswith("case.py")
    assert getattr(finding, "line", None) == 3
    assert getattr(finding, "severity", None) == "block"
    # the pipeline stop itself is asserted end-to-end in test_ext_hooks.py


def test_warn_severity_does_not_block(tmp_path):
    engine, _ = _engine(tmp_path, [_rule(severity="warn")])
    findings = engine.apply("after_generate", _artifact(tmp_path, "eval(user)\n"))
    assert len(findings) == 1
    assert getattr(findings[0], "severity", "warn") == "warn"


def test_unsafe_pattern_refused_at_load(tmp_path):
    """T-09: a catastrophic pattern never reaches the engine."""
    manifest = _ext("manifest")
    with pytest.raises(manifest.ManifestInvalid) as caught:
        manifest.parse_manifest(json.dumps(_rule(pattern="(a+)+$")).encode("utf-8"))
    assert caught.value.reason_code == "pattern_unsafe"


def test_megabyte_line_bounded(tmp_path):
    """T-09: a 1 MiB single line is scanned within the budget, never hangs."""
    engine, _ = _engine(tmp_path, [_rule()])
    artifacts = _artifact(tmp_path, "x" * (1024 * 1024) + "\n")
    started = time.monotonic()
    findings = engine.apply("after_generate", artifacts)
    elapsed = time.monotonic() - started
    assert elapsed < 2.0
    assert isinstance(findings, (tuple, list))


def test_path_glob_limits_scope(tmp_path):
    """C6: a rule only inspects the artifacts its ``paths`` glob matches."""
    engine, _ = _engine(tmp_path, [_rule(pattern=r"TODO\(\)")])
    other = tmp_path / "out" / "gen" / "notes.md"
    other.parent.mkdir(parents=True, exist_ok=True)
    other.write_text("TODO()\n", encoding="utf-8")
    assert engine.apply("after_generate", {"gen/notes.md": other}) == ()
