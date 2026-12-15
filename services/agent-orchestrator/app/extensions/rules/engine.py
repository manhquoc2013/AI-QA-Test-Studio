"""The rule gate (C6 / ADR-013): deterministic, line-scoped, bounded.

A rule is a regex plus a glob selector and a severity. The engine compiles every
pattern once at construction, sorts rules by id (so two runs over the same tree
produce the same findings byte for byte), and scans each artifact line by line
with the input bounds of ``pattern.py``.

Two entry points, deliberately different:

* :meth:`RuleEngine.apply` — pure scan; returns findings and never raises. This
  is what a report or a dry run consumes.
* :meth:`RuleEngine.enforce` — the pipeline gate: one scan, **exactly one**
  ``deny`` audit row when a ``block`` finding exists, then ``RuleBlocked``. The
  row is written before the raise so an unwritten denial cannot be swallowed
  (fail closed, T-10/C4); a failed audit write propagates and the artifact is
  still refused.
"""
from __future__ import annotations

import fnmatch
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterable, Mapping, Optional

from ..manifest import RuleManifest
from .pattern import MAX_FILE_BYTES, MAX_LINE_CHARS, compile_pattern

BLOCK = "block"
WARN = "warn"
#: A pathological artifact may match everywhere; the report stops here.
MAX_FINDINGS = 1000


@dataclass(frozen=True)
class Finding:
    """One rule hit: which rule, where, and how bad (AC-F048-3)."""

    rule_id: str
    severity: str
    path: str
    line: int
    message: str

    @property
    def target(self) -> str:
        """Alias kept for callers that speak the audit vocabulary."""
        return self.path

    def as_dict(self) -> dict[str, Any]:
        return {
            "rule_id": self.rule_id,
            "severity": self.severity,
            "path": self.path,
            "line": self.line,
            "message": self.message,
        }


class RuleBlocked(RuntimeError):
    """At least one ``block`` finding stopped the artifact (AC-F048-3)."""

    def __init__(self, findings: Iterable[Finding]) -> None:
        self.findings: tuple[Finding, ...] = tuple(findings)
        ids = ", ".join(sorted({finding.rule_id for finding in self.findings}))
        first = self.findings[0] if self.findings else None
        where = f"{first.path}:{first.line}" if first is not None else "?"
        super().__init__(f"rule gate blocked the artifact ({ids} at {where})")

    def as_dict(self) -> dict[str, Any]:
        return {
            "reason": "rule_blocked",
            "findings": [finding.as_dict() for finding in self.findings],
        }


@dataclass(frozen=True)
class _Rule:
    manifest: RuleManifest
    compiled: Any
    selectors: tuple[str, ...]
    level: Optional[str]
    manifest_sha256: Optional[str]


def _glob_match(path: str, selector: str) -> bool:
    """Match one ``/``-separated path against a component-aware glob.

    Each selector segment is matched with ``fnmatchcase`` against exactly one
    path segment, so ``*`` never crosses ``/`` (``*.py`` does not match
    ``gen/case.py``). A ``**`` segment matches zero or more whole segments, so
    ``**/*.py`` matches both ``case.py`` and ``gen/case.py`` and ``**`` alone
    matches every depth.
    """
    path_parts = path.split("/")
    pattern_parts = selector.replace("\\", "/").split("/")
    memo: dict[tuple[int, int], bool] = {}

    def walk(pi: int, si: int) -> bool:
        key = (pi, si)
        if key in memo:
            return memo[key]
        if si == len(pattern_parts):
            result = pi == len(path_parts)
        elif pattern_parts[si] == "**":
            # Zero segments (skip the **) or consume one segment and stay on **.
            result = walk(pi, si + 1) or (pi < len(path_parts) and walk(pi + 1, si))
        elif pi < len(path_parts) and fnmatch.fnmatchcase(path_parts[pi], pattern_parts[si]):
            result = walk(pi + 1, si + 1)
        else:
            result = False
        memo[key] = result
        return result

    return walk(0, 0)


def _matches(rel_path: str, selectors: tuple[str, ...]) -> bool:
    """Component-aware glob: ``**/*.py`` matches ``case.py`` and ``gen/case.py``."""
    path = rel_path.replace("\\", "/")
    return any(_glob_match(path, selector) for selector in selectors)


def _iter_artifacts(artifacts: Any) -> list[tuple[str, Any]]:
    """Accept a ``{rel_path: path}`` mapping or an iterable of ``(rel, path)``."""
    if artifacts is None:
        return []
    if isinstance(artifacts, Mapping):
        items = [(str(rel), source) for rel, source in artifacts.items()]
    else:
        items = [
            item if isinstance(item, tuple) else (str(item), item) for item in artifacts
        ]
    return sorted(items, key=lambda item: item[0])


class _ArtifactRefused(Exception):
    """One artifact could not be scanned completely (F-2: fail closed)."""


def _read_text(source: Any) -> str:
    """Bounded read; an unreadable or oversize artifact is refused, never skipped."""
    try:
        if isinstance(source, (bytes, bytearray)):
            if len(source) > MAX_FILE_BYTES:
                raise _ArtifactRefused(
                    f"artifact exceeds {MAX_FILE_BYTES} bytes; refusing an incomplete scan"
                )
            return bytes(source).decode("utf-8", "replace")
        with Path(source).open("rb") as handle:
            data = handle.read(MAX_FILE_BYTES + 1)
    except OSError as exc:
        raise _ArtifactRefused(f"unreadable_artifact: {exc.strerror or exc}") from exc
    if len(data) > MAX_FILE_BYTES:
        raise _ArtifactRefused(
            f"artifact exceeds {MAX_FILE_BYTES} bytes; refusing an incomplete scan"
        )
    return data.decode("utf-8", "replace")


def _findings_for(rule: _Rule, rel_path: str, text: str) -> list[Finding]:
    if not _matches(rel_path, rule.selectors):
        return []
    findings: list[Finding] = []
    for lineno, line in enumerate(text.splitlines(), start=1):
        if rule.compiled.search(line[:MAX_LINE_CHARS]):
            findings.append(
                Finding(
                    rule_id=rule.manifest.id,
                    severity=rule.manifest.severity,
                    path=rel_path,
                    line=lineno,
                    message=f"rule {rule.manifest.id} matched {rule.manifest.pattern!r}",
                )
            )
    return findings


def _resolved_items(source: Any) -> Iterable[Any]:
    """A ``LoadReport``/``LoadOutcome`` carries ``rules``; a plain iterable is used as-is."""
    if source is None:
        return ()
    inner = getattr(source, "rules", None)
    if inner is not None and not isinstance(source, (list, tuple, set)):
        return inner
    return source


class RuleEngine:
    """Compiled rule set for one load; one instance per ``LoadReport``."""

    def __init__(
        self,
        rules: Any = None,
        *,
        audit: Any = None,
        project_id: Optional[str] = None,
    ) -> None:
        self._audit = audit
        self._project_id = project_id
        compiled: list[_Rule] = []
        for item in _resolved_items(rules):
            manifest = getattr(item, "manifest", item)
            if not isinstance(manifest, RuleManifest):
                continue
            selectors = tuple(manifest.paths)
            compiled.append(
                _Rule(
                    manifest=manifest,
                    # The loader refuses an unsafe pattern first (``pattern_unsafe``);
                    # compiling here means a bad rule cannot reach a scan.
                    compiled=compile_pattern(manifest.pattern),
                    selectors=selectors,
                    level=getattr(item, "level", None),
                    manifest_sha256=getattr(item, "manifest_sha256", None),
                )
            )
        compiled.sort(key=lambda rule: (rule.manifest.id, rule.manifest.trigger))
        self._rules: tuple[_Rule, ...] = tuple(compiled)
        self._by_id = {rule.manifest.id: rule for rule in self._rules}

    @property
    def rules(self) -> tuple[RuleManifest, ...]:
        return tuple(rule.manifest for rule in self._rules)

    def _scan(
        self, trigger: str, artifacts: Any
    ) -> tuple[tuple[Finding, ...], bool, Optional[Finding]]:
        """Apply the cap without hiding block findings or lying about coverage.

        Returns ``(findings, truncated, first_dropped)``. Once the cap is reached
        non-block rules are skipped (the scan is marked truncated) but block rules
        keep scanning until the first block finding, which is always appended
        (C-01: a warn flood must never hide a later block).
        """
        rules = tuple(rule for rule in self._rules if rule.manifest.trigger == trigger)
        if not rules:
            return (), False, None
        has_block_rule = any(rule.manifest.severity == BLOCK for rule in rules)
        findings: list[Finding] = []
        truncated = False
        first_dropped: Optional[Finding] = None
        for rel_path, source in _iter_artifacts(artifacts):
            try:
                text = _read_text(source)
            except _ArtifactRefused as exc:
                # F-2: an artifact the gate cannot scan completely is a block,
                # never a silent skip (an incomplete scan must not look clean).
                findings.append(
                    Finding(
                        rule_id="artifact-scan",
                        severity=BLOCK,
                        path=rel_path,
                        line=0,
                        message=str(exc),
                    )
                )
                return tuple(findings), truncated, first_dropped
            for rule in rules:
                is_block = rule.manifest.severity == BLOCK
                if len(findings) >= MAX_FINDINGS and not is_block:
                    truncated = True
                    if first_dropped is None:
                        first_dropped = Finding(
                            rule_id=rule.manifest.id,
                            severity=rule.manifest.severity,
                            path=rel_path,
                            line=0,
                            message=f"scan stopped at {MAX_FINDINGS} findings before this rule",
                        )
                    continue
                for finding in _findings_for(rule, rel_path, text):
                    if len(findings) < MAX_FINDINGS:
                        findings.append(finding)
                        continue
                    truncated = True
                    if first_dropped is None:
                        first_dropped = finding
                    if finding.severity == BLOCK:
                        findings.append(finding)
                        return tuple(findings), truncated, first_dropped
                    if not has_block_rule:
                        return tuple(findings), truncated, first_dropped
                    break
        return tuple(findings), truncated, first_dropped

    def apply(self, trigger: str, artifacts: Any) -> tuple[Finding, ...]:
        """Scan ``artifacts`` with the rules bound to ``trigger``; never raises."""
        findings, _truncated, _first_dropped = self._scan(trigger, artifacts)
        return findings

    def enforce(self, trigger: str, artifacts: Any) -> tuple[Finding, ...]:
        """The gate: audit one ``deny`` row for block findings, then raise.

        A scan that hit ``MAX_FINDINGS`` without producing a block finding is
        refused fail-closed: an incomplete scan must never look like a pass.
        """
        findings, truncated, first_dropped = self._scan(trigger, artifacts)
        blocking = tuple(finding for finding in findings if finding.severity == BLOCK)
        if not blocking and truncated:
            blocking = (
                Finding(
                    rule_id="rule-scan-cap",
                    severity=BLOCK,
                    path=first_dropped.path if first_dropped is not None else "?",
                    line=first_dropped.line if first_dropped is not None else 0,
                    message=(
                        f"rule scan stopped at {MAX_FINDINGS} findings without a block;"
                        " refusing fail-closed"
                    ),
                ),
            )
        if not blocking:
            return findings
        self._audit_block(blocking)
        raise RuleBlocked(blocking)

    def refuse(self, findings: Iterable[Finding]) -> None:
        """Audit and raise a gate refusal for findings produced outside a scan."""
        blocking = tuple(findings)
        if not blocking:
            return
        self._audit_block(blocking)
        raise RuleBlocked(blocking)

    def _audit_block(self, blocking: tuple[Finding, ...]) -> None:
        if self._audit is None:
            return
        rule = self._by_id.get(blocking[0].rule_id)
        self._audit.append(
            "deny",
            rule.level if rule is not None else None,
            "rule",
            blocking[0].rule_id,
            blocking[0].path,
            "deny",
            plugin_version=rule.manifest.version if rule is not None else None,
            detail={
                "reason_code": "rule_blocked",
                "rule_ids": sorted({finding.rule_id for finding in blocking}),
                "count": len(blocking),
            },
            project_id=self._project_id,
            manifest_sha256=rule.manifest_sha256 if rule is not None else None,
        )
