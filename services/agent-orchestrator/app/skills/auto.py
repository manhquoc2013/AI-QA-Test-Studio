"""Pick the declared skill whose own description fits this request (F-069 bridge).

The registry can gate a *named* skill set, but a step that names nothing used to
get nothing. This module answers the other half of the question — "which of the
predeclared skills does this request talk about?" — without a model call and
without a second vocabulary to drift:

* a skill's own words are its ``id``, ``name``, ``description`` and any ``when``
  values it declares;
* a word two different skills both publish cannot decide between them, so it is
  dropped (the shared word ``lại`` must not drag Automa into every request);
* a match needs at least two surviving words, so one common word is never enough.

Vietnamese is matched diacritics-off, so ``sơ đồ kiến trúc`` and
``so do kien truc`` are the same request.
"""
from __future__ import annotations

import re
import unicodedata
from typing import Any, Iterable

#: Words that carry no skill signal. Folded (no diacritics) and lowercase.
STOPWORDS = frozenset(
    """
    va cua cho cac mot khi thi voi khong co de la trong nay do nhung duoc
    nguoi ban toi minh chung ta hoac nhu tren duoi sau truoc ra vao len xuong
    noi roi vay nua rat cung da dang se bi boi tai theo ve den tu hay ma
    moi phai thay thanh buoc lai nay kia do day the and for with from that
    this are was were has have had not but you your can will would should
    more when then only also into its their they them there here what which
    who how all any each every some such than too very just about over under
    """.split()
)
#: A word shorter than this is too ambiguous to score ("đồ", "vẽ", "có").
MIN_WORD = 3
#: Two surviving words are the floor; one is coincidence.
MIN_HITS = 2
#: How many skills one request may pull in. Two keeps the appended prompt small.
MAX_SKILLS = 2

_WORD = re.compile(r"[^\W\d_]+", re.UNICODE)


def fold(text: str) -> str:
    """Lowercase with the diacritics removed: ``Sơ đồ`` → ``so do``."""
    decomposed = unicodedata.normalize("NFD", str(text or ""))
    bare = "".join(ch for ch in decomposed if unicodedata.category(ch) != "Mn")
    return bare.replace("đ", "d").replace("Đ", "D").lower()


def words(text: str) -> set[str]:
    """The comparable words of ``text``: folded, stop-words and short ones out."""
    return {
        word
        for word in _WORD.findall(fold(text))
        if len(word) >= MIN_WORD and word not in STOPWORDS
    }


def _when_values(manifest: Any) -> list[str]:
    when = getattr(manifest, "when", None)
    if when is None:
        return []
    found: list[str] = []
    for name in ("intent", "step", "tags"):
        value = getattr(when, name, None)
        if not value:
            continue
        items = [value] if isinstance(value, str) else list(value)
        found.extend(str(item) for item in items)
    return found


def skill_terms(manifest: Any) -> set[str]:
    """Every word a manifest publishes about itself, ``when`` values included."""
    parts = [
        getattr(manifest, "id", ""),
        getattr(manifest, "name", ""),
        getattr(manifest, "description", ""),
        " ".join(_when_values(manifest)),
    ]
    return words(" ".join(str(part or "") for part in parts))


def match_skills(
    manifests: Iterable[Any],
    text: str,
    *,
    limit: int = MAX_SKILLS,
    min_hits: int = MIN_HITS,
) -> tuple[str, ...]:
    """Ids of the manifests that talk about ``text``, best first, at most ``limit``.

    Ordering is deterministic: more surviving words first, then the skill id, so
    the same request always appends the same prompt (a trace must be replayable).
    """
    request = words(text)
    if not request:
        return ()
    terms = {str(getattr(skill, "id", "")): skill_terms(skill) for skill in manifests}
    shared: dict[str, int] = {}
    for vocabulary in terms.values():
        for word in vocabulary:
            shared[word] = shared.get(word, 0) + 1

    scored: list[tuple[int, str]] = []
    for skill_id, vocabulary in terms.items():
        hits = {word for word in vocabulary & request if shared.get(word) == 1}
        if len(hits) >= max(int(min_hits), 0):
            scored.append((-len(hits), skill_id))
    scored.sort()
    return tuple(skill_id for _score, skill_id in scored[: max(int(limit), 0)])


__all__ = [
    "MAX_SKILLS",
    "MIN_HITS",
    "STOPWORDS",
    "fold",
    "match_skills",
    "skill_terms",
    "words",
]
