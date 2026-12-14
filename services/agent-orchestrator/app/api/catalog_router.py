"""The defaults the product offers: MCP servers and system skills.

Nothing here is started, installed or vendored. The list is *declarative* — the
workbench shows it so a person can add a connection or install a skill in one
action, and the extension loader still spawns nothing until an operator opts in
(F-048 AC-2: a declared server is never started by loading it).

Two rules shaped this file:

* **Built-in, not offered for install** — every skill the product uses ships as
  a manifest inside the package (``extensions/builtin/skills/*.json``) and is
  loaded by the extension loader at startup. The catalogue reads those
  manifests, so a row says what is actually on disk and whether the loader
  accepted it (``builtin`` / ``active``) instead of advertising an install line
  for something the agent cannot reach.
* **D-10** — no code from ``knowledges/`` is copied into the product. A manifest
  is this project's own prompt text; ``reference_path`` stays as provenance and
  nothing from the reference library is vendored or imported.
* **Verified commands only** — every command below is the one its upstream
  publishes: Context7 and Playwright MCP from their own install lines, MarkItDown
  from the ``markitdown-mcp`` console script, Browser-use from its MCP registry
  ``server.json`` (``uvx browser-use --cli-mcp``), Archify from its skill page.

On Windows an ``npx``-based stdio server needs ``cmd /c`` in front of it, so each
entry that spawns Node carries both forms instead of pretending one works
everywhere.
"""
from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path
from typing import Any, Optional

from fastapi import APIRouter

from app.extensions.loader import PACKAGE_BUILTIN, READY, load_extensions

router = APIRouter(prefix="/catalog", tags=["catalog"])

#: Where the skills shipped with this build live. A manifest here loads at
#: level ``builtin`` on every start, so it needs no install and cannot be
#: uninstalled — which is exactly what the workbench should show.
BUILTIN_SKILLS_DIR = PACKAGE_BUILTIN / "skills"

#: MCP servers whose transport this build can spawn (stdio). A hosted HTTP MCP
#: (Archify's render API, Context7's HTTP endpoint) is listed as a skill or a note
#: instead, so the catalogue never offers a transport the loader cannot open.
DEFAULT_MCP_SERVERS: tuple[dict[str, Any], ...] = (
    {
        "id": "context7",
        "name": "Context7",
        "purpose": "Tra cứu tài liệu phiên bản mới nhất của thư viện thay vì dựa vào dữ liệu huấn luyện cũ.",
        "transport": "stdio",
        "command": ["npx", "-y", "@upstash/context7-mcp"],
        "windows_command": ["cmd", "/c", "npx", "-y", "@upstash/context7-mcp"],
        "http_endpoint": "https://mcp.context7.com/mcp",
        "source": "https://github.com/upstash/context7",
        "notes": "Bản HTTP không dùng được ở build này (loader chỉ mở stdio).",
    },
    {
        "id": "playwright",
        "name": "Playwright MCP",
        "purpose": "Trình duyệt thật để agent mở trang, bấm, điền form, chụp màn hình và chạy smoke test.",
        "transport": "stdio",
        "command": ["npx", "@playwright/mcp@latest"],
        "windows_command": ["cmd", "/c", "npx", "@playwright/mcp@latest"],
        "source": "https://github.com/microsoft/playwright-mcp",
        "notes": "Nặng token ở phiên đầu (~5k); bật khi cần đo giao diện.",
    },
    {
        "id": "markitdown",
        "name": "MarkItDown",
        "purpose": "Chuyển PDF/Word/Excel/HTML sang Markdown để đưa vào kho tri thức mà không mất bảng.",
        "transport": "stdio",
        "command": ["uvx", "markitdown-mcp"],
        "windows_command": ["uvx", "markitdown-mcp"],
        "source": "https://github.com/microsoft/markitdown",
        "notes": "Console script `markitdown-mcp` của gói pypi cùng tên.",
    },
    {
        "id": "browser-use",
        "name": "Browser-use",
        "purpose": "Điều khiển trình duyệt theo mục tiêu (fill form, trích dữ liệu) qua MCP.",
        "transport": "stdio",
        "command": ["uvx", "browser-use", "--cli-mcp"],
        "windows_command": ["uvx", "browser-use", "--cli-mcp"],
        "source": "https://github.com/browser-use/browser-use",
        "notes": "Lấy từ `server.json` của MCP registry: pypi `browser-use`, hint `uvx`, arg `--cli-mcp`.",
    },
)

#: The catalogue slug, the shipped manifest id, and the purpose a person reads.
#: The manifest owns name/version/budget/``requires``; this table owns the slug
#: earlier releases already used, so a rename in the package never breaks the
#: row a person is looking at. Provenance (``reference_path``/``install``/notes)
#: stays visible, but it no longer stands in for "where the skill comes from".
_SKILL_ROWS: tuple[dict[str, Any], ...] = (
    {
        "id": "evidence-first",
        "manifest_id": "S-EVIDENCE-FIRST",
        "purpose": "Thu bằng chứng cho từng khẳng định trước khi báo pass; không có bằng chứng thì báo FAILED.",
    },
    {
        "id": "headroom",
        "manifest_id": "S-HEADROOM",
        "purpose": "Giữ ngữ cảnh trong ngân sách token: cắt tỉa theo mức ưu tiên thay vì cắt thô.",
        "reference_path": "knowledges/skills/headroom",
    },
    {
        "id": "anthropic-cybersecurity-skills",
        "manifest_id": "S-CYBERSECURITY",
        "purpose": "Rà bảo mật theo checklist: auth, secret, injection, đường thoát dữ liệu.",
        "reference_path": "knowledges/skills/anthropic-cybersecurity-skills",
    },
    {
        "id": "ai-memory",
        "manifest_id": "S-AI-MEMORY",
        "purpose": "Ghi nhớ quyết định và bẫy giữa các phiên thay vì hỏi lại người dùng.",
        "reference_path": "knowledges/skills/ai-memory",
    },
    {
        "id": "scientific-agent-skills",
        "manifest_id": "S-SCIENTIFIC",
        "purpose": "Kỷ luật bằng chứng cho nghiên cứu: nguồn, phép đo, và giới hạn của kết luận.",
        "reference_path": "knowledges/skills/scientific-agent-skills",
    },
    {
        "id": "automa",
        "manifest_id": "S-AUTOMA",
        "purpose": "Kịch bản tự động hoá giao diện dạng khối, ghép được với Playwright MCP.",
        "reference_path": "knowledges/skills/automa",
    },
    {
        "id": "archify",
        "manifest_id": "S-ARCHIFY",
        "purpose": "Sinh sơ đồ kiến trúc/luồng/chuỗi tương tác từ mô tả hoặc bằng chứng trong repo.",
        "install": "npx -y skills@latest add https://github.com/tt-a1i/archify --skill archify",
        "notes": "Bản MCP của Archify là streamable-http (https://www.archifyai.com/api/mcp) nên không khai báo ở mục MCP.",
    },
)


@lru_cache(maxsize=1)
def _accepted_skills() -> dict[str, Any]:
    """The skill plugins the extension loader accepts from the shipped package.

    Read once per process: the package does not change while the service runs.
    A manifest the loader rejects stays in the catalogue with ``active: false``
    — a person sees the skill is shipped but not usable — rather than vanishing.
    """
    try:
        outcome = load_extensions(PACKAGE_BUILTIN)
    except Exception:  # noqa: BLE001 - the catalogue must never break the API
        return {}
    if outcome.status != READY:
        return {}
    return {
        item.plugin_id: item for item in outcome.report.loaded if item.kind == "skill"
    }


def _shipped_manifest(manifest_id: str, accepted: dict[str, Any]) -> Optional[Path]:
    """The file a manifest id ships as, by id rather than by filename.

    The filename is not the id (``S-CYBERSECURITY`` ships as
    ``anthropic-cybersecurity.json``), so the accepted plugin's own path wins and
    a scan by id covers a manifest the loader rejected.
    """
    plugin = accepted.get(manifest_id)
    path = getattr(plugin, "path", None)
    if path:
        return Path(path)
    for candidate in sorted(BUILTIN_SKILLS_DIR.glob("*.json")):
        try:
            payload = json.loads(candidate.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if payload.get("id") == manifest_id:
            return candidate
    return None


def _source_label(path: Optional[Path]) -> Optional[str]:
    """The package-relative path a person reads next to the row."""
    if path is None:
        return None
    try:
        return path.relative_to(BUILTIN_SKILLS_DIR.parents[3]).as_posix()
    except ValueError:  # pragma: no cover - a path outside the service tree
        return path.name


def _skill_entry(row: dict[str, Any], accepted: dict[str, Any]) -> dict[str, Any]:
    """One catalogue row: what ships, where it sits, and whether it is loaded."""
    path = _shipped_manifest(row["manifest_id"], accepted)
    manifest: dict[str, Any] = {}
    if path is not None and path.is_file():
        try:
            manifest = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            manifest = {}
    requires = manifest.get("requires") or {}
    entry: dict[str, Any] = {
        "id": row["id"],
        "manifest_id": row["manifest_id"],
        "name": manifest.get("name") or row["id"],
        "purpose": row["purpose"],
        "requires_mcp": list(requires.get("mcp") or []),
        "scope": "builtin",
        "builtin": path is not None,
        "active": row["manifest_id"] in accepted,
        "source": _source_label(path),
        "version": manifest.get("version"),
        "token_budget": manifest.get("token_budget"),
    }
    for extra in ("reference_path", "install", "notes"):
        if row.get(extra):
            entry[extra] = row[extra]
    return entry


@lru_cache(maxsize=1)
def builtin_skills() -> tuple[dict[str, Any], ...]:
    """The skills this build ships, in catalogue order, with their real state."""
    accepted = _accepted_skills()
    return tuple(_skill_entry(row, accepted) for row in _SKILL_ROWS)


@router.get("/defaults")
def defaults() -> dict[str, Any]:
    """What this build ships, plus the MCP servers a person may still opt into."""
    return {
        "mcp": [dict(entry) for entry in DEFAULT_MCP_SERVERS],
        "skills": [dict(entry) for entry in builtin_skills()],
        "started": [],
        "note": (
            "Kỹ năng đóng gói sẵn trong bản cài và nạp khi dịch vụ khởi động — "
            "không cần cài thêm. MCP server vẫn chỉ để khai báo: chưa server nào được spawn."
        ),
    }
