"""Rule pattern policy: compiled once, bounded input, no catastrophic backtracking.

C6 / R1 of the M-014 design plan. A rule ``pattern`` is user-declared text, so it
is the one place where a manifest can smuggle a denial of service into the gate
(T-09/T-10). Two bounds make that impossible:

* the policy check in ``manifest.unsafe_pattern_reason`` rejects nested
  quantifiers and backreferences — the manifest edge already refuses such a
  manifest with ``pattern_unsafe``; this module refuses it *again* before
  ``re.compile`` so an in-code rule cannot bypass the edge;
* the scan bounds the input instead of trusting the pattern: one line is cut at
  :data:`MAX_LINE_CHARS` and one artifact at :data:`MAX_FILE_BYTES`, so the
  matcher's worst case stays a constant multiple of a fixed size.
"""
from __future__ import annotations

import re

from ..manifest import MAX_PATTERN_CHARS, unsafe_pattern_reason

#: A rule sees at most this much of one line (C6, T-10). A longer line is cut,
#: not skipped: the gate still inspects the head of a minified artifact.
MAX_LINE_CHARS = 4096
#: A rule sees at most this much of one artifact (C6, T-10).
MAX_FILE_BYTES = 1024 * 1024


class UnsafePattern(ValueError):
    """The pattern may not be compiled: it is unsafe, too long or malformed."""


def compile_pattern(pattern: str) -> re.Pattern[str]:
    """Compile one rule pattern, or raise :class:`UnsafePattern`.

    Compiled exactly once per rule by ``RuleEngine``; a second compile per
    scanned line is what turns a bounded scan into a quadratic one.
    """
    if not isinstance(pattern, str) or not pattern:
        raise UnsafePattern("rule pattern must be a non-empty string")
    if len(pattern) > MAX_PATTERN_CHARS:
        raise UnsafePattern(f"rule pattern exceeds {MAX_PATTERN_CHARS} characters")
    reason = unsafe_pattern_reason(pattern)
    if reason is not None:
        raise UnsafePattern(reason)
    try:
        return re.compile(pattern)
    except re.error as exc:
        raise UnsafePattern(f"rule pattern does not compile: {exc}") from None
