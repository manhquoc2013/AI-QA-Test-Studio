"""Case binding pass (F-041 / AC-1..AC-6): every case carries a data decision.

The pass is all-or-nothing: it plans every case first (so a named refusal writes
nothing), then assigns the contracts. Order and derivation are deterministic —
no wall clock, no RNG — so two binds of the same input render identical bytes.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Mapping

from app.data.personas import PersonaRecord, PersonaStore  # noqa: F401 - re-exported seam
from app.schemas.test_data import (
    DataContract,
    InvalidDataContractError,
    contract_dict,
    derive_seed_key,
    normalise_contract,
)

STRUCTURAL_TEST_DATA: tuple[str, ...] = ("scenario_id", "flow_id", "step_no")
MISSING_CONTRACT_REASON = "case carries no data_contract"
STATUSES: tuple[str, str, str] = ("BOUND", "CONTRACT_ONLY", "MISSING_CONTRACT")


class UnknownPersonaError(ValueError):
    """The case names a ``persona_ref`` the persona store does not know."""


@dataclass(frozen=True)
class _Plan:
    case: Any
    contract: dict[str, Any]
    review_flag: str
    test_data: dict[str, Any]


def contract_status(case: Any) -> str:
    contract = getattr(case, "data_contract", None)
    if contract is None:
        return "MISSING_CONTRACT"
    if isinstance(contract, Mapping):
        return str(contract.get("status") or "MISSING_CONTRACT")
    return str(getattr(contract, "status", None) or "MISSING_CONTRACT")


def status_counts(cases: Any) -> dict[str, int]:
    """Only statuses that occur, in the declared order (AC-1 summary counts)."""
    tally = {status: 0 for status in STATUSES}
    for case in cases:
        tally[contract_status(case)] = tally.get(contract_status(case), 0) + 1
    return {status: tally[status] for status in STATUSES if tally[status]}


class CaseBinder:
    def __init__(self, personas: Any) -> None:
        self._personas = personas

    def _persona(self, persona_ref: str) -> Any:
        getter = getattr(self._personas, "get", None)
        persona = None if getter is None else getter(persona_ref)
        if persona is None and isinstance(self._personas, Mapping):
            persona = self._personas.get(persona_ref)
        if persona is None:
            raise UnknownPersonaError(f"unknown persona_ref {persona_ref!r}")
        return persona

    def _plan(self, case: Any) -> _Plan:
        raw = getattr(case, "data_contract", None)
        test_data = dict(getattr(case, "test_data", None) or {})
        if raw is None:
            structural = {key: test_data[key] for key in STRUCTURAL_TEST_DATA if key in test_data}
            contract = DataContract(
                status="MISSING_CONTRACT", missing_reason=MISSING_CONTRACT_REASON
            )
            return _Plan(case, contract_dict(contract), "ASSUMPTION_NEEDS_REVIEW", structural)

        contract = normalise_contract(raw)
        persona_ref = contract.persona_ref.strip()
        seed_key = contract.seed_key
        if persona_ref:
            self._persona(persona_ref)
            seed_key = derive_seed_key(
                getattr(case, "case_key", ""), persona_ref, contract.provider, contract.dataset_kind
            )
        status = "BOUND" if persona_ref and contract.dataset_key else "CONTRACT_ONLY"
        final = contract.model_copy(
            update={"seed_key": seed_key, "status": status, "missing_reason": None}
        )
        return _Plan(case, contract_dict(final), str(getattr(case, "review_flag", "VERIFIED")), test_data)

    def bind(self, case_set: Any) -> Any:
        plans = [self._plan(case) for case in case_set.cases]
        for plan in plans:
            plan.case.data_contract = plan.contract
            plan.case.review_flag = plan.review_flag
            plan.case.test_data = plan.test_data
        case_set.data_contract_counts = status_counts(case_set.cases)
        return case_set


def bind_case_set(case_set: Any, personas: Any) -> Any:
    """Bind ``personas`` (a PersonaStore or a ``{key: persona}`` mapping)."""
    return CaseBinder(personas).bind(case_set)
