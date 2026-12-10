"""M-013 campaign lifecycle (F-052) and verdict machine (F-053).

``CampaignService`` drives design → start → record → resume → status over the
repository's single-writer queue; ``verdict`` holds the pure rule tables. The
campaign schema helper is re-exported here because it is defined beside the
base schema in ``app.storage.db`` (design OD-3).
"""
from app.campaigns.service import CampaignService, case_set_hash, ensure_campaign_schema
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

__all__ = [
    "CampaignService",
    "case_set_hash",
    "ensure_campaign_schema",
    "derive_verdict",
    "aggregate_verdict",
    "PASS",
    "FAIL",
    "BLOCKED",
    "INDETERMINATE",
    "UNKNOWN",
    "VERDICTS",
]
