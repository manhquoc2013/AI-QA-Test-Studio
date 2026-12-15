"""TestArchitectAgent (§5.2, §3): Story → Scenario → TestCase trees (ISO/IEEE
29119) from short chat or long documents, persisted through Repository as
UNBOUND (§11 GĐ1).

- generate_from_chat (CHAT_QUICK_CASE): a chat under 120 chars leaves room for
  assumption, so every case it generates is flagged ASSUMPTION_NEEDS_REVIEW
  (§3 Bước 1, §12 checklist); a longer chat keeps the model's own flags.
- generate_from_document (DOC_INGEST_AND_GENERATE): Auto-Continuation loop
  (Q-03): each call asks for at most `batch_target` (15–25) cases; the
  next-batch prompt carries batch_index + generated_case_codes (D-04) so the
  model never repeats a TC-xxx code. A batch shorter than the target ends the
  loop; codes that still repeat are dropped before persistence (the DB PK is
  the last line of defense).
"""
from __future__ import annotations

from typing import Any, Callable, Iterable

from app.agents import keys
from app.agents.runtime import AgentRuntime
from app.repository.repo import Repository
from app.schemas.sop_models import SopArtifact, TestCase

SHORT_CHAT_THRESHOLD = 120  # chars (§3 Bước 1: below this, inference ⇒ review)
BATCH_MIN = 15
BATCH_MAX = 25
DEFAULT_BATCH_TARGET = 20  # inside the Q-03 15–25 band
MAX_BATCHES = 100  # hard ceiling so a stuck model can never loop forever

_SYSTEM_PROMPT = (
    "You are TestArchitectAgent: an ISO/IEEE 29119 test designer. Respond with "
    "ONLY one JSON object matching the SOP artifact schema: "
    '{"sop_version": str, "project_id": str, "stories": [{"story_id": str, '
    '"title": str, "description": str|null, "scenarios": [{"scenario_id": str, '
    '"title": str, "description": str|null, "test_cases": [{"case_id": str, '
    '"title": str, "objective": str, "test_type": "functional"|"negative"|'
    '"boundary"|"security"|"integration"|"regression", "priority": '
    '"Critical"|"High"|"Medium"|"Low", "preconditions": [str], "test_data": {}, '
    '"steps": [{"step_no": int, "action": str, "input_data": any, '
    '"expected_result": str}], "postconditions": [str]}]}]}]}. Every case_id '
    "must be unique. No prose outside the JSON."
)


def _iter_cases(artifact: SopArtifact) -> Iterable[TestCase]:
    for story in artifact.stories:
        for scenario in story.scenarios:
            yield from scenario.test_cases


#: The MCP server a document step may call: reading a page/document as text.
MCP_DOCUMENT_SERVERS: tuple[str, ...] = ("MCP-MARKITDOWN",)


class TestArchitect:
    """Builds SOP artifacts through AgentRuntime, persists them via Repository."""

    # Domain name starts with "Test": keep pytest from probing it as a test class.
    __test__ = False

    def __init__(
        self,
        runtime: AgentRuntime,
        repository: Repository,
        batch_target: int = DEFAULT_BATCH_TARGET,
        mcp_registry=None,
        settings=None,
    ) -> None:
        if not BATCH_MIN <= batch_target <= BATCH_MAX:
            raise ValueError(
                f"batch_target must be {BATCH_MIN}..{BATCH_MAX} (Q-03), got {batch_target}"
            )
        self._runtime = runtime
        self._repository = repository
        self._batch_target = batch_target
        self._mcp_registry = mcp_registry
        self._settings = settings

    def _mcp_rules(self) -> tuple:
        """The global MCP policy rules, re-read per step; ``()`` means deny-all."""
        if self._settings is None:
            return ()
        from app.mcp.connection_keys import read_policy
        from app.mcp.policy import rules_of

        try:
            value = read_policy(self._settings, scope="global", scope_id="")
        except Exception:  # an unreadable policy is deny-all, never allow-all
            return ()
        rules = value[0] if isinstance(value, tuple) else value
        try:
            return tuple(rules_of(rules))
        except Exception:
            return ()

    def generate_from_chat(self, project_id: str, text: str) -> SopArtifact:
        """CHAT_QUICK_CASE: one Story→Scenario→TestCase tree for a chat prompt."""
        short = len(text) < SHORT_CHAT_THRESHOLD
        user = (
            "Generate the ISO/IEEE 29119 Story→Scenario→TestCase tree for this "
            f"chat requirement.\nproject_id: {project_id}\nchat text: {text}"
        )
        # D2/F-013: every key comes from app.agents.keys, never a local frame
        step_key = keys.chat_step_key(project_id, text)
        artifact = self._runtime.run_step(
            step_key, system=_SYSTEM_PROMPT, user=user, schema=SopArtifact,
            skills=("S-EVIDENCE-FIRST",),
        )
        # pin the tenant boundary — never trust a project_id the model invented
        artifact.project_id = project_id
        if short:
            for case in _iter_cases(artifact):
                case.review_flag = "ASSUMPTION_NEEDS_REVIEW"
        self._repository.save_artifact(artifact)
        return artifact

    def generate_artifacts(self, project_id: str, site_model: Any) -> Any:
        """SiteModel -> test artifacts, with no model call on the path (M-011 D5).

        The SiteModel already carries every requirement, so generation is
        deterministic: coverage, Gherkin, cases, bound scripts and API tests are
        written under the project's artifact root and the case set is persisted.
        ``self._runtime`` is never touched.
        """
        from app.generator import generate_all, persist_case_set
        from app.generator.canonical import artifact_root

        project = self._repository.get_project(project_id) or {}
        workspace = str(project.get("workspace_path") or "").strip()
        if not workspace:
            raise ValueError(f"project {project_id!r} has no workspace_path to generate into")
        result = generate_all(
            site_model,
            project_id=project_id,
            artifact_root=artifact_root(workspace, project_id),
        )
        persist_case_set(self._repository, result.case_set)
        return result

    def generate_from_document(
        self,
        project_id: str,
        title: str,
        text: str,
        *,
        doc_id: str | None = None,
        max_batches: int | None = None,
        on_progress: Callable[[dict], None] | None = None,
    ) -> list[SopArtifact]:
        """DOC_INGEST_AND_GENERATE: Auto-Continuation batch loop, persisted per batch.

        AC-19: `max_batches` lets a caller lower the MAX_BATCHES hard ceiling, never
        raise it; a value below 1 is a caller bug and raises ValueError. `on_progress`
        fires once per persisted batch with ``{"batch_index", "cases"}`` — counts only,
        never document text, prompts or secrets. `doc_id` is the caller's persisted
        document id (D2); omitted, the identity is derived from title + text.
        """
        if max_batches is not None and max_batches < 1:
            raise ValueError(f"max_batches must be >= 1, got {max_batches!r}")
        if doc_id is not None:
            keys.validate_doc_id(doc_id)  # a forged id is refused before any call
        generated: set[str] = set()
        batches: list[SopArtifact] = []
        cap = MAX_BATCHES if max_batches is None else min(max_batches, MAX_BATCHES)
        for index in range(cap):
            step_key = keys.document_step_key(
                project_id, title, text, index, doc_id=doc_id
            )
            user = self._document_prompt(
                project_id, title, text, index, sorted(generated)
            )
            artifact = self._runtime.run_step(
                step_key=step_key,
                system=_SYSTEM_PROMPT,
                user=user,
                schema=SopArtifact,
                skills=("S-EVIDENCE-FIRST",),
                mcp_servers=MCP_DOCUMENT_SERVERS if self._mcp_registry is not None else (),
                mcp_registry=self._mcp_registry,
                mcp_rules=self._mcp_rules(),
                mcp_role="test_architect",
            )
            artifact.project_id = project_id
            kept = self._keep_new_cases(artifact, generated)
            if not kept:
                break  # the model repeated everything: nothing new remains (D-04)
            self._repository.save_artifact(artifact)
            batches.append(artifact)
            if on_progress is not None:
                on_progress({"batch_index": index, "cases": kept})
            if kept < self._batch_target:
                break  # partial final batch: the model signalled completion
        return batches

    def _document_prompt(
        self,
        project_id: str,
        title: str,
        text: str,
        batch_index: int,
        generated_codes: list[str],
    ) -> str:
        codes = ", ".join(generated_codes) if generated_codes else "(none yet)"
        return (
            f"project_id: {project_id}\n"
            f"document title: {title}\n"
            f"batch_index: {batch_index}\n"
            f"generated_case_codes: [{codes}]\n"
            f"max_cases: {self._batch_target}\n"
            f"document content:\n{text}\n\n"
            f"Generate the next batch of up to {self._batch_target} test cases "
            "for this document. Do NOT reuse any code listed in "
            "generated_case_codes; continue numbering from the last generated code."
        )

    def _keep_new_cases(self, artifact: SopArtifact, generated: set[str]) -> int:
        """Drop case entries whose code was already generated (D-04: no repeated
        TC-xxx); return how many new cases this batch contributed."""
        known = set(generated)
        kept = 0
        for story in artifact.stories:
            for scenario in story.scenarios:
                fresh: list[TestCase] = []
                for case in scenario.test_cases:
                    if case.case_id in known:
                        continue
                    known.add(case.case_id)
                    fresh.append(case)
                scenario.test_cases = fresh
                kept += len(fresh)
        generated.update(known)
        return kept
