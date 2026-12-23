"""TestSuite application service (M-032 / F-108, design DR-1).

Use-cases over the F-106/F-107 storage seam. Stateless, synchronous, and free
of SQL: every read and write is a repository call. Errors are typed with the
static code the router returns; messages never embed submitted input.
"""
from __future__ import annotations

from typing import Any, Mapping, Optional, Sequence

from app.campaigns.service import CampaignService
from app.repository.repository import (
    Repository,
    SuiteCaseAlreadyMemberError,
    SuiteCaseNotInProjectError,
    SuiteNotFoundError,
    is_unique_conflict,
)


class SuiteError(Exception):
    """Base refusal mapped to a static HTTP status + code by the router."""

    status = 400
    code = "invalid_request"
    # Static 422 field hint (DR-1: every 422 adds ``field``); never submitted input.
    field = ""

    def __init__(self, message: str) -> None:
        super().__init__(message)
        self.message = message


class InvalidRequestError(SuiteError):
    status = 422
    code = "invalid_request"
    field = "body"


class ProjectNotFoundError(SuiteError):
    status = 404
    code = "project_not_found"


class SuiteMissingError(SuiteError):
    status = 404
    code = "suite_not_found"


class SuiteNameConflictError(SuiteError):
    status = 409
    code = "suite_name_conflict"


class MembershipNotFoundError(SuiteError):
    status = 404
    code = "membership_not_found"


class EmptySuiteError(SuiteError):
    status = 409
    code = "empty_suite"


class CaseAlreadyInSuiteError(SuiteError):
    status = 409
    code = "case_already_in_suite"


class CaseNotInProjectError(SuiteError):
    status = 422
    code = "case_not_in_project"
    field = "case_ids"


class MembershipMismatchError(SuiteError):
    status = 422
    code = "membership_mismatch"
    field = "case_ids"


def _view(suite: Mapping[str, Any], cases: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    """Public suite shape: the stored columns plus membership and its count."""
    rows = [
        {"case_id": str(case["case_id"]), "order_no": int(case["order_no"])}
        for case in cases
    ]
    return {
        "id": str(suite["id"]),
        "project_id": str(suite["project_id"]),
        "name": str(suite["name"]),
        "description": suite.get("description"),
        "criteria_json": suite.get("criteria_json") or {},
        "created_at": suite.get("created_at"),
        "updated_at": suite.get("updated_at"),
        "cases": rows,
        "case_count": len(rows),
    }


class SuiteService:
    """Suite use-cases over one repository instance."""

    def __init__(self, repository: Repository) -> None:
        self._repository = repository

    # -- reads ---------------------------------------------------------------
    def list_suites(self, project_id: str) -> list[dict[str, Any]]:
        self._require_project(project_id)
        return [self._view_of(suite) for suite in self._repository.list_suites(project_id)]

    def get_suite(self, suite_id: str, project_id: Optional[str] = None) -> dict[str, Any]:
        try:
            suite = self._repository.get_suite(suite_id, project_id=project_id)
        except KeyError:
            raise SuiteMissingError("suite not found") from None
        return self._view_of(suite)

    # -- writes --------------------------------------------------------------
    def create_suite(
        self,
        project_id: str,
        *,
        name: str,
        description: Optional[str] = None,
        criteria_json: Optional[Mapping[str, Any]] = None,
    ) -> dict[str, Any]:
        self._require_project(project_id)
        try:
            suite = self._repository.create_suite(
                project_id=project_id,
                name=name,
                description=description,
                criteria_json=criteria_json,
            )
        except ValueError:
            raise InvalidRequestError("suite fields are invalid") from None
        except Exception as exc:  # noqa: BLE001 - classified below, never echoed
            if is_unique_conflict(exc):
                raise SuiteNameConflictError("suite name already exists") from None
            raise
        return self._view_of(suite)

    def update_suite(
        self, suite_id: str, *, project_id: str, fields: Mapping[str, Any]
    ) -> dict[str, Any]:
        try:
            self._repository.update_suite(suite_id, project_id=project_id, **dict(fields))
        except KeyError:
            raise SuiteMissingError("suite not found") from None
        except ValueError:
            raise InvalidRequestError("suite fields are invalid") from None
        except Exception as exc:  # noqa: BLE001 - classified below, never echoed
            if is_unique_conflict(exc):
                raise SuiteNameConflictError("suite name already exists") from None
            raise
        return self.get_suite(suite_id, project_id)

    def delete_suite(self, suite_id: str, *, project_id: str) -> str:
        try:
            self._repository.delete_suite(suite_id, project_id=project_id)
        except KeyError:
            raise SuiteMissingError("suite not found") from None
        return suite_id

    # -- membership ----------------------------------------------------------
    def add_cases(
        self, suite_id: str, *, project_id: str, case_ids: Sequence[str]
    ) -> dict[str, Any]:
        try:
            self._repository.add_suite_cases(
                suite_id=suite_id, case_ids=list(case_ids), project_id=project_id
            )
        except SuiteNotFoundError:
            raise SuiteMissingError("suite not found") from None
        except SuiteCaseAlreadyMemberError:
            raise CaseAlreadyInSuiteError("case already in suite") from None
        except SuiteCaseNotInProjectError:
            raise CaseNotInProjectError("case not in suite project") from None
        except ValueError:
            raise InvalidRequestError("case_ids are invalid") from None
        return self.get_suite(suite_id, project_id)

    def remove_case(
        self, suite_id: str, *, project_id: str, case_id: str
    ) -> dict[str, Any]:
        self.get_suite(suite_id, project_id)
        try:
            self._repository.remove_suite_case(suite_id, case_id)
        except KeyError:
            raise MembershipNotFoundError("membership not found") from None
        return self.get_suite(suite_id, project_id)

    def reorder_cases(
        self, suite_id: str, *, project_id: str, case_ids: Sequence[str]
    ) -> dict[str, Any]:
        self.get_suite(suite_id, project_id)
        try:
            self._repository.reorder_suite_cases(suite_id, list(case_ids))
        except KeyError:
            raise SuiteMissingError("suite not found") from None
        except ValueError:
            raise MembershipMismatchError("case_ids must match the current membership") from None
        return self.get_suite(suite_id, project_id)

    # -- run -----------------------------------------------------------------
    def run_suite(self, suite_id: str, *, project_id: Optional[str] = None) -> dict[str, Any]:
        """Design a campaign over the suite's cases (no start, no runner)."""
        try:
            suite = self._repository.get_suite(suite_id, project_id=project_id)
        except KeyError:
            raise SuiteMissingError("suite not found") from None
        resolved_project = str(suite["project_id"])
        case_ids = [str(case["case_id"]) for case in suite.get("cases") or ()]
        if not case_ids:
            raise EmptySuiteError("suite has no cases")
        campaign_id = CampaignService(self._repository).design(resolved_project, case_ids)
        return {
            "campaign_id": str(campaign_id),
            "project_id": resolved_project,
            "status": "designed",
            "case_count": len(case_ids),
            "case_ids": case_ids,
            "run_ids": [],
        }

    # -- internals -----------------------------------------------------------
    def _require_project(self, project_id: str) -> None:
        if not self._repository.get_project(project_id):
            raise ProjectNotFoundError("project not found")

    def _view_of(self, suite: Mapping[str, Any]) -> dict[str, Any]:
        cases = suite.get("cases")
        if cases is None:
            cases = self._repository.list_suite_cases(str(suite["id"]))
        return _view(suite, cases)
