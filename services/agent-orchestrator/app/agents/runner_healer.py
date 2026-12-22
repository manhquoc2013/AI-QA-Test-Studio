"""Runner + healer: execute a campaign's cases for real and triage failures
(M-013 / F-045).

Every case runs as a real child process through the ``qa-runner-mcp`` binary
(BR-12). Each run leaves one ``execution_runs`` row and a hash-verified evidence
manifest. A failure is healed only when its payload says ``error_kind=locator``:
the heal loop is bounded by ``max_attempts``, a confidence at or above the
run-loop threshold marks the case HEALED, and only a persist-tier proposal
(>= 0.85) inserts one PENDING_APPROVAL patch — the source file is never edited
here (BR-13/BR-14).
"""
from __future__ import annotations

import json
import logging
import math
import re
import shutil
import tempfile
import uuid
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Optional

from app.agents.analyzer import Analyzer
from app.agents.recurrent_healer import (
    STREAK_THRESHOLD,
    build_repeat_patch,
    classify,
    detect_recurrent,
)
from app.browser.playwright_binding import McpRunnerClient, RunResult
from app.browser.self_healing import (
    PERSIST_DIFF_THRESHOLD,
    RUN_LOOP_THRESHOLD,
    tier_for,
    unified_diff,
)
from app.campaigns.service import CampaignService
from app.campaigns.verdict import (
    FAIL,
    PASS,
    UNKNOWN,
    derive_verdict,
)
from app.evidence.video import (
    VIDEO_FILENAME,
    VIDEO_KIND,
    is_browser_case,
    read_video_enabled,
    video_args,
)
from app.security.secret_masker import mask

HealProvider = Callable[[str, int], Optional[dict[str, Any]]]

_LOGGER = logging.getLogger(__name__)

#: A patch may add no code that reaches the shell, filesystem or process model.
_FORBIDDEN_CALL = re.compile(
    r"\b(subprocess|os|sys|eval|exec|compile|open|__import__|globals|getattr|setattr|vars|builtins)\b"
)
#: Strip quotes/plus/space so ``"__imp" + "ort__"`` is read as one token.
_CONCAT_STRIP = re.compile(r"""["'+\s]""")


def _utcnow() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _added_lines(old_source: str, new_source: str) -> list[str]:
    # Multiset, not set (SEC/review R-8): a line identical to one already in the
    # file but present one time too many is still an added line.
    before = Counter(old_source.splitlines())
    added: list[str] = []
    for line in new_source.splitlines():
        if before[line] > 0:
            before[line] -= 1
        else:
            added.append(line)
    return added


def _diff_is_safe(old_source: str, new_source: str) -> bool:
    """Refuse a patch that adds an import, a dunder access or a shell/process/
    filesystem call, or that only deletes lines.

    SEC-M13-06: this is deliberately an ADVISORY deny-list — a human
    ``PENDING_APPROVAL`` review is the compensating control, because a static
    text check cannot bound arbitrary Python. The evasions named by the review
    are closed here: a dunder token (``__import__`` aliased or fetched through a
    string key) and a forbidden name split by string concatenation.
    """
    added = _added_lines(old_source, new_source)
    if _added_lines(new_source, old_source) and not added:
        return False  # a deletion-only patch cannot re-point a locator
    for line in added:
        stripped = line.strip()
        if stripped.startswith("import ") or stripped.startswith("from "):
            return False
        if "__" in stripped:
            return False
        # Inline statement after a semicolon (``x = 1; import os``) or an
        # escape-encoded identifier (``\\x5f\\x5f``) is the same attack split up.
        if ";" in stripped and re.search(
            r"\b(import|from|exec|eval|open|compile)\b", _CONCAT_STRIP.sub("", stripped)
        ):
            return False
        if re.search(r"\\[xuUN]|\\[0-7]{1,3}", stripped):
            return False
        if _FORBIDDEN_CALL.search(stripped):
            return False
        if "+" in stripped and _FORBIDDEN_CALL.search(_CONCAT_STRIP.sub("", stripped)):
            return False
    return True


#: Keys a heal candidate must carry before it may become a proposal or patch.
_CANDIDATE_KEYS = (
    "confidence",
    "old_selector",
    "new_selector",
    "file_path",
    "old_source",
    "new_source",
)


class _ResultPersisted(Exception):
    """A failure *after* the case row was persisted: never retried."""

    def __init__(self, recorded: dict[str, Any], cause: Exception) -> None:
        super().__init__(str(cause))
        self.recorded = recorded
        self.cause = cause


class RunnerHealer:
    def __init__(
        self,
        repo: Any,
        evidence: Any,
        *,
        runner_binary: str | Path,
        workspace_root: str | Path | None = None,
        max_attempts: int = 2,
        heal_provider: HealProvider | None = None,
        max_parallel: int = 4,
        vision_locator: Any | None = None,
        settings: Any | None = None,
    ) -> None:
        self.repo = repo
        self.evidence = evidence
        #: PASS results go through the campaign lifecycle's gated record path
        #: (bundle re-verification, pinned-case-set re-check, evidence-root
        #: binding inside the write transaction), never the bare repository call.
        self._settings = settings
        self._campaigns = CampaignService(
            repo,
            evidence_root=getattr(evidence, "root", None),
            settings=settings,
        )
        self.runner_binary = runner_binary
        self.workspace_root = Path(workspace_root) if workspace_root else None
        self.max_attempts = max(0, int(max_attempts))
        self.heal_provider = heal_provider
        #: Optional vision fallback seam (M-025/F-088): called only on the
        #: locator-failure branch; RESOLVED yields a retry with an in-memory
        #: locator, never ``build_patch`` or a persisted diff.
        self.vision_locator = vision_locator
        #: Cases that may run at once. Four is the default because cases are
        #: independent and each worker owns its own MCP child; ``_parallelism``
        #: clamps it to the case count and 16. A caller may lower it (``1`` is the
        #: old sequential behaviour) or raise it for a suite it knows is isolated.
        self.max_parallel = max(1, min(int(max_parallel), 16))
        #: Set when the campaign report could not be written; never raised.
        self.report_error: str | None = None

    # -- campaign -------------------------------------------------------------
    def run_campaign(
        self, campaign_id: str, *, max_parallel: int | None = None
    ) -> dict[str, dict[str, Any]]:
        """Run every case of one campaign, parallel over cases (ADR-013).

        Cases are independent, so they run on a bounded pool — but the MCP child
        serves one request at a time, so **each worker opens its own client** and
        no client is ever shared across threads. The merged dict is keyed by case
        id and built in sorted order, so a parallel run returns exactly what a
        sequential run returned. One failing case never stops its siblings.
        """
        from concurrent.futures import ThreadPoolExecutor

        campaign = self.repo.get_campaign(None, campaign_id)
        self._assert_runner_contained(campaign["project_id"])
        case_ids = sorted(self.repo.list_campaign_case_ids(campaign_id))
        workers = self._parallelism(max_parallel, len(case_ids))
        started_at = _utcnow()
        results: dict[str, dict[str, Any]] = {}
        if workers <= 1 or len(case_ids) <= 1:
            client = McpRunnerClient(self.runner_binary, workspace_root=self.workspace_root)
            try:
                for case_id in case_ids:
                    results[case_id] = self._guarded_case(client, campaign, case_id)
            finally:
                client.close()
        else:
            def work(case_id: str) -> tuple[str, dict[str, Any]]:
                client = McpRunnerClient(self.runner_binary, workspace_root=self.workspace_root)
                try:
                    return case_id, self._guarded_case(client, campaign, case_id)
                finally:
                    client.close()

            with ThreadPoolExecutor(max_workers=workers, thread_name_prefix="case") as pool:
                for case_id, result in pool.map(work, case_ids):
                    results[case_id] = result
        finished_at = _utcnow()
        self.repo.update_campaign_status(
            campaign_id, "completed", project_id=campaign["project_id"], ended_at=finished_at
        )
        self._write_campaign_report(campaign, results, started_at, finished_at)
        return results

    def _parallelism(self, requested: int | None, cases: int) -> int:
        """How many cases may run at once: the ask, clamped, never more than cases."""
        wanted = self.max_parallel if requested is None else int(requested)
        return max(1, min(int(wanted), 16, max(cases, 1)))

    def _guarded_case(
        self, client: McpRunnerClient, campaign: dict[str, Any], case_id: str
    ) -> dict[str, Any]:
        """One case; a failure is reported for that case instead of killing the pool.

        BR-12 says every case of a campaign leaves exactly one row, so a case that
        dies before it produces a run is recorded as UNKNOWN with its error text
        rather than vanishing from the campaign.
        """
        error = ""
        attempts = 0
        for attempt in (1, 2):
            attempts = attempt
            try:
                return self._run_case(client, campaign, case_id)
            except _ResultPersisted as persisted:
                # The case row is already committed (BR-12: exactly one row);
                # retrying would run the real case twice and write a second row.
                safe = mask(f"{type(persisted.cause).__name__}: {persisted.cause}")[:300]
                row = persisted.recorded
                return {
                    "attempts": attempts,
                    "status": str(row.get("case_status") or row.get("status") or FAIL),
                    "run_id": row["run_id"],
                    "duration_ms": row.get("duration_ms", 0) or 0,
                    "error": safe,
                }
            except Exception as exc:  # noqa: BLE001 - a case failure is data, not a crash
                error = mask(f"{type(exc).__name__}: {exc}")[:300]
                # A child that lost the spawn race (or died under load) is retried
                # once on the same client, which re-spawns lazily; only a second
                # failure is reported as the case's outcome.
                if attempt == 1:
                    continue
        if error:
            run_id = f"RUN-{uuid.uuid4().hex[:16]}"
            recorded = self.repo.record_case_result(
                project_id=campaign["project_id"],
                campaign_id=campaign["campaign_id"],
                case_id=case_id,
                run_id=run_id,
                verdict=UNKNOWN,
                exit_code=None,
                duration_ms=0,
                summary_text=f"case failed before producing a run: {error}",
                evidence_dir=None,
                check_results_json=None,
                case_status=FAIL,
            )
            return {
                "attempts": attempts,
                "status": FAIL,
                "run_id": recorded["run_id"],
                "duration_ms": 0,
                "error": error,
            }
        raise AssertionError("unreachable: a case either returned or recorded an error")

    def _write_campaign_report(
        self,
        campaign: dict[str, Any],
        results: dict[str, dict[str, Any]],
        started_at: str,
        finished_at: str,
    ) -> None:
        """Write the campaign page; a report failure never fails a finished run."""
        from app.evidence.campaign_report import write as write_report

        cases = [
            {
                "case_id": case_id,
                "run_id": row.get("run_id"),
                "status": row.get("status"),
                "duration_ms": row.get("duration_ms", 0),
                "evidence_dir": row.get("evidence_dir"),
            }
            for case_id, row in sorted(results.items())
        ]
        counts = {
            "total": len(cases),
            "passed": sum(1 for row in cases if row["status"] in {PASS, "HEALED"}),
            "failed": sum(1 for row in cases if row["status"] == FAIL),
            "unknown": sum(1 for row in cases if row["status"] == UNKNOWN),
            "skipped": 0,
        }
        try:
            write_report(
                self.evidence.root,
                project_id=str(campaign["project_id"]),
                campaign_id=str(campaign["campaign_id"]),
                summary={
                    "started_at": started_at,
                    "finished_at": finished_at,
                    "counts": counts,
                    "cases": cases,
                },
            )
        except Exception as exc:  # noqa: BLE001 - the report is a deliverable, not a gate
            self.report_error = f"{type(exc).__name__}: {exc}"[:300]

    # -- one case -------------------------------------------------------------
    def _run_case(self, client: McpRunnerClient, campaign: dict[str, Any], case_id: str) -> dict[str, Any]:
        project_id = campaign["project_id"]
        payload = self._payload(case_id)
        run_id = f"RUN-{uuid.uuid4().hex[:16]}"
        # F-118: video capture is opt-in per project and only for browser cases.
        video_enabled = read_video_enabled(self._settings, project_id) and is_browser_case(
            payload, self._target_kind(case_id)
        )
        base_args = [str(a) for a in payload.get("args", [])]
        video_dir: str | None = None
        video_note: str | None = None
        try:
            if video_enabled:
                try:
                    video_dir = tempfile.mkdtemp(prefix="qa-video-")
                except OSError as exc:
                    video_note = mask(
                        f"video: absent (temp dir unavailable: {type(exc).__name__}: {exc})"
                    )[:300]
                    _LOGGER.warning("video evidence %s: %s", run_id, video_note)
            args = (
                video_args(base_args, video_dir)
                if video_dir is not None
                else base_args
            )
            run = client.run_tests(
                command=str(payload["command"]),
                args=args,
                cwd=payload.get("cwd") or (str(self.workspace_root) if self.workspace_root else None),
                timeout_sec=int(payload.get("timeout_sec", 60)),
                run_id=run_id,
                project_id=project_id,
                case_id=case_id,
            )
            if video_dir is not None:
                video_note = self._record_video(project_id, run, case_id, video_dir)
            evidence_dir = self._record_evidence(
                project_id, run, case_id, video_note=video_note
            )
        finally:
            if video_dir is not None:
                shutil.rmtree(video_dir, ignore_errors=True)

        attempts = 1
        status = PASS if run.green else FAIL
        proposal: dict[str, Any] | None = None
        candidate_refused = False
        vision_resolved = False
        if (
            not run.green
            and payload.get("error_kind") == "locator"
            and self.vision_locator is not None
        ):
            vision_context = payload.get("vision_context")
            if isinstance(vision_context, dict) and int(
                vision_context.get("a11y_matches", 0) or 0
            ) != 1:
                try:
                    from app.vision.fallback import VisionRequest

                    # D2 pins `a11y_text` plus `viewport: {"width", "height"}`;
                    # accept the legacy `text`/2-sequence shapes as fallbacks.
                    raw_text = vision_context.get("a11y_text")
                    if not isinstance(raw_text, str):
                        legacy_text = vision_context.get("text")
                        raw_text = legacy_text if isinstance(legacy_text, str) else ""
                    raw_viewport = vision_context.get("viewport")
                    viewport_px = (300, 200)
                    if isinstance(raw_viewport, dict):
                        width = raw_viewport.get("width")
                        height = raw_viewport.get("height")
                        if (
                            isinstance(width, int)
                            and not isinstance(width, bool)
                            and width > 0
                            and isinstance(height, int)
                            and not isinstance(height, bool)
                            and height > 0
                        ):
                            viewport_px = (width, height)
                    elif (
                        isinstance(raw_viewport, (list, tuple))
                        and len(raw_viewport) == 2
                        and all(
                            isinstance(v, int) and not isinstance(v, bool) and v > 0
                            for v in raw_viewport
                        )
                    ):
                        viewport_px = (int(raw_viewport[0]), int(raw_viewport[1]))
                    raw_system = vision_context.get("system")
                    vision_result = self.vision_locator(
                        VisionRequest(
                            project_id=project_id,
                            run_id=run_id,
                            case_id=case_id,
                            step_no=int(vision_context.get("step_no", 1) or 1),
                            text=raw_text,
                            system=raw_system if isinstance(raw_system, str) else "",
                            viewport=viewport_px,
                            expected_role=vision_context.get("expected_role"),
                            expected_name=vision_context.get("expected_name"),
                        )
                    )
                    vision_resolved = (
                        str(getattr(vision_result, "outcome", "")) == "RESOLVED"
                        and bool(getattr(vision_result, "candidate", None))
                    )
                except Exception:
                    vision_resolved = False
        if vision_resolved:
            status = "HEALED"
            proposal = None
        elif not run.green and payload.get("error_kind") == "locator" and self.heal_provider is not None:
            for attempt_index in range(1, self.max_attempts + 1):
                attempts += 1
                candidate = self.heal_provider(case_id, attempt_index + 1)
                if not candidate:
                    continue
                validated = self._valid_candidate(candidate)
                if validated is None:
                    # A malformed provider candidate is a refused heal, never an
                    # exception: raising here would re-run the real case.
                    candidate_refused = True
                    continue
                confidence = validated["confidence"]
                if confidence < RUN_LOOP_THRESHOLD:
                    continue
                proposal = validated
                status = "HEALED"
                break

        verdict = self._verdict(run)
        summary = run.stdout_tail[-500:]

        try:
            # F-045: a production run leaves the case page beside its evidence. A
            # render fault changes no verdict; a PASS is still judged at write
            # time by the campaign gate below.
            self.evidence.render_report(project_id, run.run_id, case_id)
        except Exception:  # noqa: BLE001 - the page is a deliverable, not a gate
            pass

        def record(case_status: str) -> dict[str, Any]:
            if verdict == PASS:
                # SCR-2 / NFR-3 / SEC-M13-02 / SEC-M13-07: a PASS is written
                # only through CampaignService's gated path, which re-verifies
                # the evidence bundle against the live case profile and
                # re-checks the pinned case set inside the record transaction.
                # A failed gate records UNKNOWN, never PASS.
                return self._campaigns.record_case_result(
                    campaign["campaign_id"],
                    case_id,
                    passed=run.passed,
                    failed=run.failed,
                    skipped=run.skipped or 0,
                    exit_code=run.exit_code,
                    duration_ms=run.duration_ms,
                    check_results=run.check_results,
                    timed_out=run.timed_out,
                    evidence_dir=str(evidence_dir),
                    run_id=run.run_id,
                    case_status=case_status,
                    summary_text=summary,
                )
            return self.repo.record_case_result(
                project_id=project_id,
                campaign_id=campaign["campaign_id"],
                case_id=case_id,
                run_id=run.run_id,
                verdict=verdict,
                exit_code=run.exit_code,
                duration_ms=run.duration_ms,
                summary_text=summary,
                evidence_dir=str(evidence_dir),
                check_results_json=(
                    None if run.check_results is None
                    else json.dumps(run.check_results, ensure_ascii=False)
                ),
                case_status=case_status,
            )

        recorded = record(status)
        try:
            if proposal is not None and float(proposal["confidence"]) >= PERSIST_DIFF_THRESHOLD:
                if not self._persist_patch(recorded["run_id"], project_id, case_id, proposal):
                    # F-4: a proposal that adds code/imports is refused and the
                    # refusal is recorded on the case result; no patch row exists.
                    status = "patch_refused"
                    recorded = record(status)
            elif proposal is None and candidate_refused:
                status = "patch_refused"
                recorded = record(status)
            # F-119: recurrent healing only on a recorded FAIL, never on HEALED;
            # the hook is advisory (NFR-7) and never changes the verdict.
            recurrent = None
            if recorded.get("verdict") == FAIL and status != "HEALED":
                recurrent = self._maybe_recurrent_heal(
                    project_id, case_id, recorded["run_id"], payload
                )
            result = {
                "attempts": attempts,
                "status": status,
                "run_id": recorded["run_id"],
                "duration_ms": run.duration_ms,
                "evidence_dir": str(evidence_dir),
            }
            if recurrent is not None:
                result["recurrent_healing"] = recurrent
            return result
        except Exception as exc:
            raise _ResultPersisted(recorded, exc) from exc

    def _maybe_recurrent_heal(
        self,
        project_id: str,
        case_id: str,
        run_id: str,
        payload: dict[str, Any],
    ) -> dict[str, Any] | None:
        """Classify a 3-FAIL identical streak; never raises (AC-61..AC-67).

        The case's latest ``STREAK_THRESHOLD`` runs must all be FAIL and carry
        one identical signature. ``locator`` delegates to the F-045/F-046 path
        unchanged; ``logic``/``data`` ask ``heal_provider(case_id, 1)`` once and
        persist the validated proposal idempotently under the ``repeat:v1:``
        envelope. Any exception yields ``insufficient_evidence`` (AC-66).
        """
        try:
            rows = self.repo.list_case_runs(project_id, case_id, limit=STREAK_THRESHOLD)
            if len(rows) < STREAK_THRESHOLD:
                return None
            if any(str(row.get("verdict") or row.get("status")) != FAIL for row in rows):
                return None
            analyzer = Analyzer(self.evidence)
            analyses = [
                analyzer.analyze(project_id, str(row["run_id"]), case_id)
                for row in rows
            ]
            detected = detect_recurrent(analyses, payload)
            if detected is None:
                return None
            signature = detected["signature"]
            analysis = {**analyses[-1], "signature": signature}
            outcome: dict[str, Any] = {
                "status": "no_proposal",
                "label": None,
                "signature": signature,
                "evidence_refs": detected["evidence_refs"],
                "target": None,
                "patch_id": None,
            }
            kind = classify(detected["label"], analysis, payload)
            if kind == "locator":
                outcome.update(label="locator", status="delegated")
                return outcome
            outcome["label"] = kind
            if self.heal_provider is None:
                return outcome
            candidate = self.heal_provider(case_id, 1)
            if not candidate:
                return outcome
            patch = build_repeat_patch(case_id, kind, payload, analysis, candidate)
            if patch is None:
                return outcome
            stored = self.repo.insert_repeat_healing_patch(
                run_id=run_id,
                case_id=case_id,
                confidence=patch["confidence"],
                patch_kind=patch["patch_kind"],
                target=patch["target"],
                failure_signature=patch["failure_signature"],
                evidence_refs=patch["evidence_refs"],
                unified_diff=patch["unified_diff"],
                project_id=project_id,
            )
            outcome["target"] = stored.get("target") or patch["target"]
            outcome["patch_id"] = stored.get("patch_id")
            outcome["status"] = (
                "patch_deduplicated" if stored.get("deduplicated") else "patch_persisted"
            )
            return outcome
        except Exception:  # noqa: BLE001 - recurrent analysis is advisory, never fatal
            return {
                "status": "insufficient_evidence",
                "label": None,
                "signature": None,
                "evidence_refs": None,
                "target": None,
                "patch_id": None,
            }

    # -- helpers --------------------------------------------------------------
    @staticmethod
    def _valid_candidate(candidate: Any) -> dict[str, Any] | None:
        """Validate the heal provider's candidate before it becomes a proposal.

        Required keys, a finite numeric confidence in [0, 1] and non-empty
        selector/file strings; anything else is refused (``None``).
        """
        if not isinstance(candidate, dict):
            return None
        if any(key not in candidate for key in _CANDIDATE_KEYS):
            return None
        confidence = candidate.get("confidence")
        if isinstance(confidence, bool) or not isinstance(confidence, (int, float)):
            return None
        try:
            value = float(confidence)
        except (OverflowError, ValueError):
            return None
        if not math.isfinite(value) or value < 0.0 or value > 1.0:
            return None
        for key in ("old_selector", "new_selector", "file_path"):
            item = candidate.get(key)
            if not isinstance(item, str) or not item.strip():
                return None
        for key in ("old_source", "new_source"):
            if not isinstance(candidate.get(key), str):
                return None
        return {**candidate, "confidence": value}

    def _assert_runner_contained(self, project_id: str) -> None:
        """F-6 (design:24): the binary must be an absolute path outside the
        project's declared ``workspace_path`` — otherwise a project the pipeline
        can write to could ship the interpreter that "verifies" it. With no
        declared ``workspace_path`` containment has no anchor (design:59), so
        only the absolute-path requirement applies."""
        binary = Path(self.runner_binary)
        if not binary.is_absolute():
            raise ValueError(
                f"runner_binary must be an absolute path, got {self.runner_binary!r}"
            )
        row = self.repo._conn.execute(
            "SELECT workspace_path FROM projects WHERE id = ?", (project_id,)
        ).fetchone()
        declared = row[0] if row is not None else None
        if not declared:
            return
        root, target = Path(declared).resolve(), binary.resolve()
        if target == root or root in target.parents:
            raise ValueError(
                f"runner_binary {str(binary)!r} lies inside project workspace "
                f"{declared!r}"
            )


    def _payload(self, case_id: str) -> dict[str, Any]:
        row = self.repo._conn.execute(
            "SELECT payload_json FROM test_cases WHERE id = ?", (case_id,)
        ).fetchone()
        if row is None:
            raise KeyError(f"unknown case {case_id!r}")
        payload = json.loads(row[0] or "{}")
        if not isinstance(payload, dict) or "command" not in payload:
            raise ValueError(f"case {case_id!r} has no runnable command payload")
        return payload

    def _target_kind(self, case_id: str) -> str:
        try:
            row = self.repo._conn.execute(
                "SELECT target_kind FROM target_bindings"
                " WHERE case_id = ? ORDER BY step_no LIMIT 1",
                (case_id,),
            ).fetchone()
        except Exception:  # noqa: BLE001 - pre-migration DB / no bindings table
            return ""
        if row is None or row[0] is None:
            return ""
        return str(row[0])

    def _record_video(
        self, project_id: str, run: RunResult, case_id: str, output_dir: str | Path
    ) -> str:
        """Copy the Playwright ``.webm`` into the bundle; never raises (AC-60)."""
        try:
            webm_files = sorted(
                (p for p in Path(output_dir).rglob("*.webm") if p.is_file()),
                key=lambda p: str(p),
            )
            if not webm_files:
                note = "video: absent (Playwright produced no .webm file)"
                _LOGGER.warning("video evidence %s: %s", run.run_id, note)
                return note
            try:
                data = webm_files[0].read_bytes()
            except OSError as exc:
                note = mask(
                    f"video: absent (could not read .webm: {type(exc).__name__}: {exc})"
                )[:300]
                _LOGGER.warning("video evidence %s: %s", run.run_id, note)
                return note
            if not data:
                note = "video: empty (.webm file size is 0; refused)"
                _LOGGER.warning("video evidence %s: %s", run.run_id, note)
                return note
            self.evidence.record(
                kind=VIDEO_KIND,
                filename=VIDEO_FILENAME,
                data=data,
                project_id=project_id,
                run_id=run.run_id,
                case_id=case_id,
            )
            return f"video: captured {VIDEO_FILENAME} ({len(data)} bytes)"
        except Exception as exc:  # noqa: BLE001 - capture failure never fails the run
            note = mask(f"video: refused ({type(exc).__name__}: {exc})")[:300]
            _LOGGER.warning("video evidence %s: %s", run.run_id, note)
            return note

    def _record_evidence(
        self,
        project_id: str,
        run: RunResult,
        case_id: str,
        *,
        video_note: str | None = None,
    ) -> Path:
        lines = [
            f"run_id={run.run_id}",
            f"case_id={case_id}",
            f"exit_code={run.exit_code}",
            f"timed_out={run.timed_out}",
        ]
        if video_note:
            lines.append(video_note)
        lines.extend(
            [
                "--- stdout_tail ---",
                run.stdout_tail,
                "--- stderr_tail ---",
                run.stderr_tail,
            ]
        )
        log = "\n".join(lines)
        self.evidence.record_text(
            kind="log",
            filename="runner_log.txt",
            text=mask(log),
            project_id=project_id,
            run_id=run.run_id,
            case_id=case_id,
        )
        return self.evidence.case_dir(project_id, run.run_id, case_id)

    @staticmethod
    def _verdict(run: RunResult) -> str:
        # SCR-1 / design:24 / BR-5 — no verdict bypasses ``derive_verdict``.
        # A missing count is UNKNOWN even when the child exited 0: exit status
        # alone is never PASS evidence. The single asymmetry is the fail-closed
        # direction (AC-46): a non-zero exit with no parsed counts is positive
        # evidence of failure, so UNKNOWN becomes FAIL instead of letting a
        # real product defect escape as "unknown".
        verdict = derive_verdict(
            passed=run.passed,
            failed=run.failed,
            skipped=run.skipped or 0,
            exit_code=run.exit_code,
            timed_out=run.timed_out,
        )
        if (
            verdict == UNKNOWN
            and run.passed is None
            and run.failed is None
            and not run.timed_out
            and run.exit_code not in (None, 0)
        ):
            return FAIL
        return verdict

    def _persist_patch(
        self, run_id: str, project_id: str, case_id: str, proposal: dict[str, Any]
    ) -> bool:
        old_source = str(proposal.get("old_source", ""))
        new_source = str(proposal.get("new_source", ""))
        file_path = str(proposal.get("file_path", ""))
        if not _diff_is_safe(old_source, new_source):
            return False
        diff = unified_diff(old_source, new_source, file_path)
        if not diff.strip():
            return False
        confidence = float(proposal["confidence"])
        tier = tier_for(confidence)
        tier_value = tier.value if hasattr(tier, "value") else str(tier)
        self.repo.insert_healing_patch(
            run_id=run_id,
            case_id=case_id,
            confidence=confidence,
            loop_tier=tier_value,
            old_selector=str(proposal["old_selector"]),
            new_selector=str(proposal["new_selector"]),
            unified_diff=diff,
            project_id=project_id,
        )
        return True
