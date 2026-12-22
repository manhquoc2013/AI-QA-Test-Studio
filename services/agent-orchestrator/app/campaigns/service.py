"""Campaign lifecycle service (M-013 / F-052).

Drives ``design → start → record → resume → status`` over the repository's
single-writer queue. Every method resolves the campaign's ``project_id`` from
its stored row (never a caller-supplied tenant key), and delegates the actual
SQL to :class:`app.repository.repository.Repository`.

Contract pinned by the F-052 oracle:

- ``design`` pins a case set as a hash of ``case_id@1`` in sorted order, so an
  identical set in any order hashes the same (OD-1).
- ``start`` is a one-way ``designed → running`` transition.
- ``record_case_result`` writes one ``execution_runs`` row and derives its
  ``verdict`` from the run's counts; a case outside the pinned set is refused,
  while a second result for one case UPSERTs (last write wins) so a re-run can
  flip the verdict. A PASS needs a complete evidence bundle: a missing
  ``evidence_dir``, a missing/partial/tampered bundle or a case set edited after
  ``design`` records UNKNOWN, never PASS (SEC-M13-02 / SEC-M13-07).
- ``resume`` reuses only a prior PASS on the same build and the same case set;
  any other prior PASS is stale; no prior PASS is missing (OD-2).
- ``status`` aggregates per-case verdicts and treats a pinned case without a run
  as blocking, so a partly-run campaign can never read PASS.
"""
from __future__ import annotations

import hashlib
import json
import logging
import os
import sqlite3
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional, Sequence

from app.campaigns.verdict import (
    BLOCKED,
    FAIL,
    INDETERMINATE,
    PASS,
    UNKNOWN,
    VERDICTS,
    aggregate_verdict,
    derive_verdict,
)
from app.evidence.store import (
    DESKTOP_TARGET_KINDS,
    MOBILE_TARGET_KINDS,
    PROCESS_EVIDENCE_KINDS,
    V2_KINDS,
    verify_bundle_dir,
)
from app.evidence.video import (
    VIDEO_KIND,
    is_browser_case,
    read_video_enabled,
    video_entry_valid,
)
from app.storage.db import ensure_campaign_schema

__all__ = ["CampaignService", "case_set_hash", "ensure_campaign_schema"]

_LOGGER = logging.getLogger(__name__)

r"""Version component of the canonical case key (F-9).

A case's version is its payload fingerprint (``sha256(payload_json)`` first 12
hex), so an edited payload changes the hash and a stale PASS stops being
reusable. The empty payload (``None``/``""``/``"{}"``) is the unversioned
placeholder and keeps version ``"1"`` — the reading AC-29's oracle pins and
design line 59 blesses as one of "both readings".
"""
_CASE_VERSION = "1"

_UNSET = object()

_COUNT_KEYS: dict[str, str] = {
    PASS: "pass",
    FAIL: "fail",
    BLOCKED: "blocked",
    INDETERMINATE: "indeterminate",
    UNKNOWN: "unknown",
}


def _case_version(payload_json: Optional[str]) -> str:
    text = (payload_json or "").strip()
    if text in ("", "{}"):
        return _CASE_VERSION
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:12]


def case_set_hash(
    case_ids: Sequence[str], versions: Optional[dict[str, str]] = None
) -> str:
    """sha256 over the sorted ``case_id@version`` set — order never changes it."""
    versions = versions or {}
    canonical = "\n".join(
        sorted(f"{case_id}@{versions.get(case_id, _CASE_VERSION)}" for case_id in case_ids)
    )
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def _utcnow() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _normalized_path_key(path: str | os.PathLike[str]) -> Optional[str]:
    """Absolute, expanded, normcased path key; ``None`` when unresolvable."""
    try:
        resolved = Path(str(path)).expanduser().resolve()
    except (OSError, RuntimeError, ValueError):
        return None
    text = os.path.normcase(str(resolved))
    for prefix in ("\\\\?\\", "//?/"):
        if text.startswith(prefix):
            text = text[len(prefix):]
            break
    return text


def _path_is_within(child: str, root: str) -> bool:
    if child == root:
        return True
    base = root if root.endswith(("\\", "/")) else root + os.sep
    return child.startswith(base)


class CampaignService:
    """Campaign lifecycle over a :class:`Repository`."""

    def __init__(
        self,
        repo: Any,
        evidence_root: Optional[str | Path] = None,
        *,
        settings: Any = None,
    ) -> None:
        self.repo = repo
        # M-024/F-084: optional settings surface for the security finding gate;
        # ``None`` (or an empty catalog) keeps the gate inert.
        self._settings = settings
        # Optional binding to the real EvidenceStore root; validated in
        # addition to the project's configured evidence_root_dir when set.
        # Callers that do not inject the store root still bind to the process's
        # configured evidence root (`AI_QA_EVIDENCE_ROOT` / `QA_EVIDENCE_ROOT`)
        # when one is set; with neither configured the historical tail-only
        # check applies (the F-052 oracle writes bundles under tmp_path).
        if evidence_root is None:
            # A present-but-blank env root is stored as-is and fails closed in
            # `_evidence_dir_bound` instead of silently disabling the binding.
            for env_name in ("AI_QA_EVIDENCE_ROOT", "QA_EVIDENCE_ROOT"):
                if env_name in os.environ:
                    evidence_root = os.environ[env_name]
                    break
        self._evidence_root = evidence_root
        self._schema_ready = False

    def _ensure_schema(self) -> None:
        """Make the v3 campaign tables exist before any read or write.

        Lazy so a service constructed over a DB whose campaign schema was never
        needed stays read-only; idempotent because ``ensure_campaign_schema`` is.
        """
        if not self._schema_ready:
            def _ensure(conn: Any) -> None:
                ensure_campaign_schema(conn, commit=False)

            self.repo.write_tx(_ensure)
            self._schema_ready = True

    # -- design / start -------------------------------------------------------
    def design(
        self,
        project_id: str,
        case_ids: Sequence[str],
        *,
        build_path: Optional[str | Path] = None,
        build_sha: Any = _UNSET,
    ) -> str:
        """Persist a designed campaign and its pinned case set; returns its id.

        Build identity: an explicit non-null ``build_sha`` is caller-supplied; a
        ``build_path`` is resolved through git; neither — or an explicit
        ``build_sha=None`` — leaves the build ``unresolved`` (BR-1, design:34).
        """
        ids = [str(case_id) for case_id in case_ids]
        if not ids:
            raise ValueError("a campaign needs at least one case")
        if len(set(ids)) != len(ids):
            raise ValueError("case_ids must be unique")
        self._ensure_schema()
        payloads = self._assert_case_ownership(project_id, ids)

        if build_sha is not _UNSET and build_sha is not None:
            resolved = str(build_sha)
            identity = "caller_supplied"
        elif build_path is not None:
            resolved = self.resolve_build_sha(build_path)
            identity = "git" if resolved else "unresolved"
        else:
            resolved = None
            identity = "unresolved"

        versions = {case_id: _case_version(payloads.get(case_id)) for case_id in ids}
        campaign = self.repo.create_campaign(
            project_id=project_id,
            build_identity=identity,
            build_sha=resolved,
            case_set_hash=case_set_hash(ids, versions),
            case_ids=ids,
            status="designed",
        )
        return campaign["campaign_id"]

    def _assert_case_ownership(
        self, project_id: str, case_ids: list[str]
    ) -> dict[str, Optional[str]]:
        """Resolve every id through test_cases→test_scenarios→test_stories (F-3).

        Raised BEFORE ``create_campaign``, so a foreign or unknown case leaves
        zero ``campaigns`` and zero ``campaign_cases`` rows behind. Returns each
        case's ``payload_json`` so ``design`` can derive its F-9 version.
        """
        placeholders = ",".join("?" for _ in case_ids)
        rows = self.repo._conn.execute(
            "SELECT tc.id AS case_id, st.project_id AS project_id,"
            " tc.payload_json AS payload_json"
            " FROM test_cases tc"
            " JOIN test_scenarios sc ON sc.id = tc.scenario_id"
            " JOIN test_stories st ON st.id = sc.story_id"
            f" WHERE tc.id IN ({placeholders})",
            tuple(case_ids),
        ).fetchall()
        owner = {row["case_id"]: (row["project_id"], row["payload_json"]) for row in rows}
        for case_id in case_ids:
            resolved = owner.get(case_id)
            if resolved is None or resolved[0] != project_id:
                raise KeyError(
                    f"case {case_id!r} does not belong to project {project_id!r}"
                )
        return {case_id: owner[case_id][1] for case_id in case_ids}

    def resolve_build_sha(self, path: str | Path) -> Optional[str]:
        """The git HEAD of ``path``, or ``None`` when it is not a git work tree."""
        target = Path(path)
        if not target.is_dir():
            return None
        try:
            completed = subprocess.run(
                ["git", "-C", str(target), "rev-parse", "HEAD"],
                capture_output=True,
                text=True,
                timeout=10,
            )
        except (OSError, subprocess.SubprocessError):
            return None
        if completed.returncode != 0:
            return None
        sha = completed.stdout.strip()
        return sha or None

    def start(self, campaign_id: str) -> dict[str, Any]:
        """``designed → running`` exactly once; a second start is an error."""
        self._ensure_schema()
        campaign = self.repo.get_campaign(None, campaign_id)
        if campaign["status"] != "designed":
            raise ValueError(
                f"campaign {campaign_id!r} is {campaign['status']!r}, not 'designed'"
            )
        return self.repo.update_campaign_status(
            campaign_id, "running", started_at=_utcnow()
        )

    # -- record ---------------------------------------------------------------
    def record_case_result(
        self,
        campaign_id: str,
        case_id: str,
        *,
        passed: Optional[int],
        failed: Optional[int],
        skipped: Optional[int] = 0,
        exit_code: Optional[int] = None,
        duration_ms: Optional[int] = 0,
        check_results: Optional[list[dict[str, Any]]] = None,
        timed_out: bool = False,
        policy_blocked: bool = False,
        evidence_dir: Optional[str] = None,
        run_id: Optional[str] = None,
        case_status: Optional[str] = None,
        failure_branch: Optional[str] = None,
        summary_text: Optional[str] = None,
    ) -> dict[str, Any]:
        """Record one case result for the campaign, deriving its verdict.

        ``evidence_dir``/``run_id`` are optional only for non-PASS verdicts: a
        PASS without a complete bundle in ``evidence_dir`` is recorded UNKNOWN,
        because ``resume`` never re-reads evidence (SEC-M13-02).
        """
        self._ensure_schema()
        campaign = self.repo.get_campaign(None, campaign_id)
        verdict = derive_verdict(
            passed=passed,
            failed=failed,
            skipped=skipped,
            exit_code=exit_code,
            timed_out=timed_out,
            policy_blocked=policy_blocked,
        )
        payload: Any = {}
        try:
            row = self.repo.connection.execute(
                "SELECT payload_json FROM test_cases WHERE id = ?", (case_id,)
            ).fetchone()
            if row is not None:
                payload = json.loads(row[0] or "{}")
        except (ValueError, TypeError):
            payload = {}
        checks = payload.get("machine_checks") if isinstance(payload, dict) else None
        if isinstance(checks, list) and checks:
            from app.targets.mobile_evidence import evaluate_machine_checks

            envelope: Any = {}
            if evidence_dir:
                tree_path = Path(evidence_dir) / "ui_tree.json"
                try:
                    envelope = json.loads(tree_path.read_text(encoding="utf-8"))
                except (OSError, ValueError):
                    envelope = {}
            results = evaluate_machine_checks(checks, envelope)
            check_results = results
            if any(not item.get("passed") for item in results):
                verdict = "FAIL"
        gate_cb: Any = None
        if verdict == PASS:
            # SCR-2 / NFR-3 / SEC-M13-02: a PASS is written only with a complete
            # bundle for a still-pinned case set. The check is UNCONDITIONAL —
            # omitting ``evidence_dir`` used to record a PASS with no bundle at
            # all, and ``resume`` never re-reads evidence (SCR-2), so that PASS
            # stayed reusable forever.
            def _gate(conn: Any, current: dict[str, Any]) -> tuple[str, Optional[str], Optional[str]]:
                return self._gate_pass(
                    conn, current, case_id, evidence_dir, run_id, summary_text
                )
            gate_cb = _gate
        checks_json = (
            None
            if check_results is None
            else json.dumps(check_results, ensure_ascii=False)
        )
        return self.repo.record_case_result(
            project_id=campaign["project_id"],
            campaign_id=campaign_id,
            case_id=case_id,
            run_id=run_id,
            verdict=verdict,
            exit_code=exit_code,
            duration_ms=duration_ms,
            summary_text=summary_text,
            evidence_dir=evidence_dir,
            check_results_json=checks_json,
            failure_branch=failure_branch,
            case_status=case_status,
            gate=gate_cb,
        )

    def _gate_pass(
        self,
        conn: Any,
        campaign: dict[str, Any],
        case_id: str,
        evidence_dir: Optional[str],
        run_id: Optional[str],
        summary_text: Optional[str],
    ) -> tuple[str, Optional[str], Optional[str]]:
        """``(PASS, summary)`` only for complete evidence of a still-pinned case.

        SEC-M13-02: the gate is unconditional. ``resume`` reuses a recorded PASS
        without re-reading evidence (SCR-2), so any PASS accepted without a
        bundle would be reusable forever; a missing ``evidence_dir`` is UNKNOWN.
        SCR-2: completeness is judged against the case's evidence profile — a
        browser case owes all four artefacts, a process case its log.
        SEC-M13-07: the profile is read from the live payload, so it is trusted
        only while the payload still yields the pinned ``case_set_hash``.
        """
        reason: Optional[str] = None
        if self._current_case_set_hash(conn, campaign["id"]) != campaign[
            "case_set_hash"
        ]:
            reason = "pinned case set changed after design: design a new campaign"
        elif not evidence_dir:
            reason = "evidence incomplete: missing ['evidence_dir']"
        elif not run_id:
            reason = "evidence incomplete: missing ['run_id']"
        elif not self._evidence_dir_bound(
            conn, campaign["project_id"], case_id, run_id, evidence_dir
        ):
            reason = "evidence incomplete: evidence_dir outside project evidence root"
        else:
            profile = self._evidence_profile(
                conn, case_id, project_id=campaign["project_id"]
            )
            bundle = verify_bundle_dir(Path(evidence_dir), required=profile)
            if (
                bundle["status"] == "complete"
                and VIDEO_KIND in profile
                and not video_entry_valid(bundle)
            ):
                # F-118 / AC-58: verify_bundle_dir accepts a zero-byte entry;
                # the PASS gate alone must reject a video with size == 0.
                bundle = {
                    **bundle,
                    "status": "incomplete",
                    "missing": list(bundle["missing"]) + [VIDEO_KIND],
                }
            if bundle["status"] != "complete":
                reason = f"evidence incomplete: missing {bundle['missing']}"
        if reason is None:
            decision = self._scan_gate_decision(conn, campaign["project_id"])
            override = decision.verdict_override if decision is not None else None
            if override:
                gate_reason = decision.reason if decision is not None else ""
                return override, f"{gate_reason} | {summary_text or ''}", evidence_dir
            return PASS, summary_text, evidence_dir
        return UNKNOWN, f"{reason} | {summary_text or ''}", evidence_dir

    def _scan_gate_decision(self, conn: Any, project_id: str) -> Any:
        """M-024/F-084: evaluate the project security gate when it is active.

        Lazy import keeps M-013 independent of the scan package; with no
        settings (or the scan keys unregistered/disabled/``off``) the gate is
        inert and returns ``None`` with zero behavioral delta. Any exception
        while the gate is active fails closed to ``UNKNOWN``: never ``PASS``
        and never an exception escaping ``_gate_pass``/``status``.
        """
        if self._settings is None:
            return None
        try:
            from app.security_scan.gate import (
                FindingGateDecision,
                evaluate_project_scan_gate,
                is_gate_active,
            )
        except ImportError:
            return None
        try:
            active, _fail_on = is_gate_active(self._settings, project_id)
        except Exception:  # noqa: BLE001 - fail closed when gate state is unknown
            _LOGGER.exception(
                "security scan gate state check failed: project_id=%s", project_id
            )
            return FindingGateDecision(
                "UNKNOWN",
                "security scan gate: gate state could not be evaluated",
                (),
                (),
            )
        if not active:
            return None
        try:
            return evaluate_project_scan_gate(
                conn,
                project_id,
                settings=self._settings,
                evidence_root=self._evidence_root,
            )
        except Exception:  # noqa: BLE001 - gate errors map to UNKNOWN, never PASS
            _LOGGER.exception(
                "security scan gate evaluation failed: project_id=%s", project_id
            )
            return FindingGateDecision(
                "UNKNOWN",
                "security scan gate: evaluation failed (fail closed)",
                (),
                (),
            )

    def _evidence_dir_bound(
        self,
        conn: Any,
        project_id: str,
        case_id: str,
        run_id: str,
        evidence_dir: str,
        *,
        evidence_root: Optional[str | Path] = None,
    ) -> bool:
        resolved = _normalized_path_key(evidence_dir)
        if resolved is None:
            return False
        tail = Path(resolved).parts[-3:]
        if len(tail) != 3 or [os.path.normcase(p) for p in tail] != [
            os.path.normcase(str(project_id)),
            os.path.normcase(str(run_id)),
            os.path.normcase(str(case_id)),
        ]:
            return False
        row = conn.execute(
            "SELECT evidence_root_dir FROM projects WHERE id = ?", (project_id,)
        ).fetchone()
        roots: list[str] = []
        if row is not None and row[0] is not None:
            configured = str(row[0]).strip()
            if configured:
                roots.append(configured)
        injected = evidence_root if evidence_root is not None else self._evidence_root
        if injected is not None:
            injected_text = str(injected).strip()
            if not injected_text:
                return False
            roots.append(injected_text)
        for raw_root in roots:
            root_key = _normalized_path_key(raw_root)
            if root_key is None or not _path_is_within(resolved, root_key):
                return False
        return True

    def _current_case_set_hash(self, conn: Any, campaign_id: str) -> str:
        """``case_set_hash`` the pinned ids would get from their live payloads
        (SEC-M13-07: an edit after ``design`` can weaken the evidence profile)."""
        ids = self.repo.list_campaign_case_ids(campaign_id)
        versions: dict[str, str] = {}
        for case_id in ids:
            row = conn.execute(
                "SELECT payload_json FROM test_cases WHERE id = ?", (case_id,)
            ).fetchone()
            versions[case_id] = _case_version(row[0] if row is not None else None)
        return case_set_hash(ids, versions)

    # -- resume ---------------------------------------------------------------
    def _evidence_profile(
        self,
        conn: Any,
        case_id: str,
        *,
        project_id: Optional[str] = None,
        settings: Any = None,
    ) -> tuple[str, ...]:
        """The evidence kinds this case owes (SCR-2, M-021 D-5, M-022 F-079).

        A ``target_bindings`` row decides first: ``desktop`` owes
        :data:`DESKTOP_TARGET_KINDS`, ``android``/``ios`` owe
        :data:`MOBILE_TARGET_KINDS`. Any other or absent binding keeps the
        legacy rule: a case with a runnable ``command`` payload is a process
        case and owes its log only; a browser case owes the full v2 set. A
        pre-migration DB without ``target_bindings`` is treated as "no row".

        F-118 (AC-56/AC-58): only when the project-scoped
        ``evidence.video.enabled`` flag is ON *and* the case is a browser case
        does the profile become ``V2_KINDS + ("video",)``. Flag off/missing/
        wrong-type/read-error or no ``project_id`` keeps the legacy rule
        unchanged; desktop/mobile targets are decided before the flag.
        """
        row = conn.execute(
            "SELECT payload_json FROM test_cases WHERE id = ?", (case_id,)
        ).fetchone()
        payload: Any = {}
        if row is not None:
            try:
                payload = json.loads(row[0] or "{}")
            except ValueError:
                payload = {}
        try:
            binding = conn.execute(
                "SELECT target_kind FROM target_bindings"
                " WHERE case_id = ? ORDER BY step_no LIMIT 1",
                (case_id,),
            ).fetchone()
        except sqlite3.OperationalError:
            # Pre-migration DB: `target_bindings` does not exist yet -> no row.
            binding = None
        target_kind = (
            str(binding[0]) if binding is not None and binding[0] is not None else ""
        )
        if target_kind == "desktop":
            return DESKTOP_TARGET_KINDS
        if target_kind in ("android", "ios"):
            return MOBILE_TARGET_KINDS
        effective_settings = self._settings if settings is None else settings
        if read_video_enabled(effective_settings, project_id) and is_browser_case(
            payload, target_kind
        ):
            return V2_KINDS + (VIDEO_KIND,)
        if isinstance(payload, dict) and "command" in payload:
            return PROCESS_EVIDENCE_KINDS
        return V2_KINDS

    def resume(self, campaign_id: str) -> dict[str, list[str]]:
        """Split the pinned set into reused / stale / missing (OD-2).

        ``reused``: a prior PASS on the same resolved build and the same case set.
        A PASS recorded by ``campaign_id`` itself is NEVER reused (M-23):
        resuming a campaign re-runs every case the campaign already passed.
        ``stale``: a prior PASS that fails either test (build or case set).
        ``missing``: no reusable prior PASS from another campaign.
        """
        self._ensure_schema()
        campaign = self.repo.get_campaign(None, campaign_id)
        case_ids = self.repo.list_campaign_case_ids(campaign_id)
        prior = self._latest_prior_run(campaign["project_id"], campaign_id)

        reused: list[str] = []
        stale: list[str] = []
        missing: list[str] = []
        for case_id in case_ids:
            run = prior.get(case_id)
            if run is None or run["verdict"] != PASS:
                missing.append(case_id)
            elif (
                # F-8: only a git-resolved build may reuse a PASS; an equal
                # caller_supplied sha is unverified and buys nothing.
                campaign["build_identity"] == "git"
                and run["build_identity"] == "git"
                and campaign["build_sha"]
                and run["build_sha"] == campaign["build_sha"]
                and run["case_set_hash"] == campaign["case_set_hash"]
            ):
                reused.append(case_id)
            else:
                stale.append(case_id)
        return {"reused": reused, "stale": stale, "missing": missing}

    # -- status ---------------------------------------------------------------
    def status(self, campaign_id: str) -> dict[str, Any]:
        """Campaign row + per-verdict counts + aggregate campaign verdict."""
        self._ensure_schema()
        campaign = self.repo.get_campaign(None, campaign_id)
        case_ids = self.repo.list_campaign_case_ids(campaign_id)
        latest: dict[str, str] = {}
        for run in self.repo.list_campaign_runs(campaign["project_id"], campaign_id):
            latest[run["case_id"]] = run["verdict"]

        counts = {
            "pass": 0,
            "fail": 0,
            "blocked": 0,
            "indeterminate": 0,
            "unknown": 0,
            "stale": 0,
            "missing": 0,
        }
        present: list[str] = []
        decision = self._scan_gate_decision(self.repo._conn, campaign["project_id"])
        override = decision.verdict_override if decision is not None else None
        for case_id in case_ids:
            verdict = latest.get(case_id)
            if verdict is None:
                counts["missing"] += 1
                continue
            if verdict not in VERDICTS:
                verdict = UNKNOWN
            # M-024/F-084: a stored PASS passes through the same gate decision.
            if override and verdict == PASS:
                verdict = override
            counts[_COUNT_KEYS.get(verdict, "unknown")] += 1
            # A PASS on a build that is not git-resolved is stale, never reusable
            # (AC-34: the stale counter increments while the campaign verdict
            # still counts the observed PASS — the oracle test_f052 pins this).
            if verdict == PASS and not (
                campaign["build_identity"] == "git" and campaign["build_sha"]
            ):
                counts["stale"] += 1
            present.append(verdict)

        return {
            "campaign": campaign,
            "counts": counts,
            "verdict": aggregate_verdict(present, missing_required=counts["missing"]),
        }

    # -- internals ------------------------------------------------------------
    def _latest_prior_run(
        self, project_id: str, campaign_id: str
    ) -> dict[str, dict[str, Any]]:
        """Latest run per case across the project's other campaigns (ascending
        iteration, last write wins).

        M-23: rows from ``campaign_id`` itself are skipped explicitly, so
        ``resume`` can never reuse a PASS recorded by the campaign being
        resumed; that case is classified as not reused (``missing``) and re-run.
        """
        latest: dict[str, dict[str, Any]] = {}
        for run in self.repo.list_project_case_runs(project_id):
            if run["campaign_id"] == campaign_id:
                continue
            latest[run["case_id"]] = run
        return latest
