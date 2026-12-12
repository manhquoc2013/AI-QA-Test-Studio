"""The defaults the product offers: MCP servers and system skills.

Nothing here is started, installed or vendored. The list is *declarative* — the
workbench shows it so a person can add a connection or install a skill in one
action, and the extension loader still spawns nothing until an operator opts in
(F-048 AC-2: a declared server is never started by loading it).

Two rules shaped this file:

* **D-10** — no code from ``knowledges/`` is copied into the product. Each skill
  entry names the reference-library path and the scope to install it at; the
  package itself stays a reference until someone installs it into a workspace.
* **Verified commands only** — every command below is the one its upstream
  publishes: Context7 and Playwright MCP from their own install lines, MarkItDown
  from the ``markitdown-mcp`` console script, Browser-use from its MCP registry
  ``server.json`` (``uvx browser-use --cli-mcp``), Archify from its skill page.

On Windows an ``npx``-based stdio server needs ``cmd /c`` in front of it, so each
entry that spawns Node carries both forms instead of pretending one works
everywhere.
"""
from __future__ import annotations

from typing import Any

from fastapi import APIRouter

router = APIRouter(prefix="/catalog", tags=["catalog"])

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

#: System skills offered with the product. `install` is the command a person
#: runs, or `reference_path` is where the pack already sits in the reference
#: library; either way nothing is copied into the repo by this declaration.
DEFAULT_SKILLS: tuple[dict[str, Any], ...] = (
    {
        "id": "headroom",
        "name": "Headroom",
        "purpose": "Giữ ngữ cảnh trong ngân sách token: cắt tỉa theo mức ưu tiên thay vì cắt thô.",
        "reference_path": "knowledges/skills/headroom",
        "requires_mcp": [],
        "scope": "project",
    },
    {
        "id": "anthropic-cybersecurity-skills",
        "name": "Anthropic cybersecurity skills",
        "purpose": "Rà bảo mật theo checklist: auth, secret, injection, đường thoát dữ liệu.",
        "reference_path": "knowledges/skills/anthropic-cybersecurity-skills",
        "requires_mcp": [],
        "scope": "project",
    },
    {
        "id": "ai-memory",
        "name": "AI memory",
        "purpose": "Ghi nhớ quyết định và bẫy giữa các phiên thay vì hỏi lại người dùng.",
        "reference_path": "knowledges/skills/ai-memory",
        "requires_mcp": [],
        "scope": "project",
    },
    {
        "id": "scientific-agent-skills",
        "name": "Scientific agent skills",
        "purpose": "Kỷ luật bằng chứng cho nghiên cứu: nguồn, phép đo, và giới hạn của kết luận.",
        "reference_path": "knowledges/skills/scientific-agent-skills",
        "requires_mcp": [],
        "scope": "project",
    },
    {
        "id": "automa",
        "name": "Automa",
        "purpose": "Kịch bản tự động hoá giao diện dạng khối, ghép được với Playwright MCP.",
        "reference_path": "knowledges/skills/automa",
        "requires_mcp": ["playwright"],
        "scope": "project",
    },
    {
        "id": "archify",
        "name": "Archify",
        "purpose": "Sinh sơ đồ kiến trúc/luồng/chuỗi tương tác từ mô tả hoặc bằng chứng trong repo.",
        "install": "npx -y skills@latest add https://github.com/tt-a1i/archify --skill archify",
        "requires_mcp": [],
        "scope": "project",
        "notes": "Bản MCP của Archify là streamable-http (https://www.archifyai.com/api/mcp) nên không khai báo ở mục MCP.",
    },
)


@router.get("/defaults")
def defaults() -> dict[str, Any]:
    """What the workbench may offer, with every entry still opt-in."""
    return {
        "mcp": [dict(entry) for entry in DEFAULT_MCP_SERVERS],
        "skills": [dict(entry) for entry in DEFAULT_SKILLS],
        "started": [],
        "note": "Danh mục chỉ để khai báo: chưa server nào được spawn, chưa skill nào được cài.",
    }
