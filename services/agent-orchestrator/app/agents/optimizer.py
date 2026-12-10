"""Optimizer — run only the cases a campaign cannot reuse (M-013 / F-047).

A case is deferred only when it has a prior PASS on the *same resolved build*
and the *same pinned case set* as the campaign being optimised; every other
case is selected, including one that never ran. The output is deterministic:
``selected``/``deferred`` are sorted by case id (AC-53).
"""
from __future__ import annotations

from typing import Any, Iterable

from app.campaigns.verdict import PASS


class Optimizer:
    def __init__(self, repo: Any) -> None:
        self.repo = repo

    def select(self, campaign_id: str, case_ids: Iterable[str]) -> dict[str, list[str]]:
        campaign = self.repo.get_campaign(None, campaign_id)
        latest: dict[str, dict[str, Any]] = {}
        for run in self.repo.list_project_case_runs(campaign["project_id"]):
            latest[run["case_id"]] = run

        selected: list[str] = []
        deferred: list[str] = []
        for case_id in sorted(str(case) for case in case_ids):
            run = latest.get(case_id)
            reusable = (
                run is not None
                and run["verdict"] == PASS
                # F-8 / OD-2, applied exactly as ``resume`` does: both the
                # consuming campaign and the producing run must be on a
                # git-resolved build. An equal ``caller_supplied`` or
                # ``unresolved`` sha is unverified, so it defers nothing
                # (design:9, design:25).
                and campaign["build_identity"] == "git"
                and run["build_identity"] == "git"
                and bool(campaign["build_sha"])
                and run["build_sha"] == campaign["build_sha"]
                and run["case_set_hash"] == campaign["case_set_hash"]
            )
            (deferred if reusable else selected).append(case_id)
        return {"selected": selected, "deferred": deferred}
