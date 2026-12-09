# ADR-008 — Manifest extension là JSON tại `.qa/extensions/{builtin,workspace,project}/{rules,skills,mcp}/`

**Status:** Accepted · **Module:** M-014 (F-048..F-051) · **Resolves:** lean-spec OD-1

## Context

OD-1 trong `ba/00-lean-spec.md` để ngỏ định dạng manifest ("YAML → dict → Pydantic"), với
điều khoản: JSON chỉ dùng khi designer chứng minh cần. Bằng chứng thu thập được:

- `services/agent-orchestrator/pyproject.toml:9-13` khai `dependencies` = pydantic, fastapi,
  uvicorn — **không có YAML parser**; Python 3.12 stdlib không có YAML.
- Thêm `pyyaml` phải sửa `pyproject.toml`, file nằm ngoài write-set của M-014 (chỉ
  `app/extensions/**` + 4 hook seam + migration 4), và là dependency one-way door.
- `docs/MASTER_SPECIFICATION.md:33` chỉ nói "JSON/YAML Artifact có schema Pydantic" — không
  bắt YAML cho extension.

## Decision

Manifest là **JSON**, đọc bằng `json.loads` (stdlib), validate bằng Pydantic v2 với
`model_config = ConfigDict(extra="forbid")`.

```text
<root>/.qa/extensions/builtin/{rules,skills,mcp}/*.json     # seed đi kèm app (app/extensions/builtin/)
<root>/.qa/extensions/workspace/{rules,skills,mcp}/*.json   # workspace root
<root>/.qa/extensions/project/{rules,skills,mcp}/*.json     # project workspace_path
```

Envelope chung (mọi kind), `kind` là discriminator của `Union[RuleManifest, SkillManifest,
McpManifest]`:

```json
{"schema_version": 1, "id": "R-01", "kind": "rule", "name": "...", "version": "1.0.0",
 "description": "...", "requires": {"mcp": [], "skills": []},
 "permissions": {"fs": {"read": [], "write": []}, "network": {"hosts": []}}}
```

`id` khớp `^[A-Za-z][A-Za-z0-9]*(-[A-Za-z0-9]+)*$` (≤ 64) để `rule_id`/`skill_id`/`server_id`
trong AC dùng nguyên văn. Trường riêng theo kind, phẳng (không bọc `spec`):

| kind | trường bắt buộc |
|---|---|
| `rule` | `selectors: list[str]` (≥1), `trigger: before_generate\|after_generate\|before_execute\|after_execute`, `severity: info\|warning\|block`, `pattern: str` (≤256) |
| `skill` | `token_budget: int ≥1`, `instructions: str` (≤8 KiB) |
| `mcp` | `command: str`, `args: list[str]`, `env: map[str, str]` — **chỉ secret ref** `env://NAME` / `keyring://service/key` (không literal, T-08), `transport: "stdio"`, `health: {timeout_ms: 2000, interval_ms: 5000, tool: "initialize"}`, `restart: {max_restarts: int = 3 (0..3), backoff_ms: int = 500 (500..30_000)}` |

Tệp `.yaml`/`.yml` trong cây ⇒ một `rejection` reason `unsupported_format` (không im lặng bỏ
qua, không exception).

## Rejected

- **YAML + PyYAML** — thêm một dependency ngoài write-set, +1 supply-chain surface, trong khi
  cấu trúc manifest phẳng.
- **Tự viết YAML-subset parser** — `AP-ARCH-REINVENT`: parser tự chế trên input không tin cậy,
  sai quoting/block scalar, mỗi lỗi là một lỗ surface.
- **TOML qua `tomllib`** — có trong stdlib nhưng union theo `kind` + mảng lồng khó đọc hơn, và
  không phải fallback BA đã nêu.

## Consequences

Người viết plugin dùng JSON; mọi ví dụ tài liệu phải là `.json`. **Reversal trigger:** nếu có
≥2 yêu cầu thật dùng YAML, thêm `pyyaml>=6` vào `pyproject.toml` và một nhánh trong
`_parse_manifest(path)` — phần còn lại của loader không đổi.

## Method

JSON Schema–style validation bằng Pydantic v2 model + discriminated union; phạm vi nạp theo
layer (precedence liệt kê tường minh, xem ADR-009).

## rev4 — giới hạn kích thước và reason code (T-01, T-02, T-10)

Đầu vào là **không tin cậy**, nên validate phải có trần cứng trước khi parse:

| Trần | Giá trị | Lý do |
|---|---|---|
| kích thước một manifest | 64 KiB, kiểm bằng `stat` **trước** `json.loads` | `MemoryError`/treo |
| một dòng artifact khi rule scan | 4 KiB (dòng dài hơn bị cắt và đánh dấu) | ReDoS một dòng 1 MiB (T-10) |
| manifest / entry / row `rejected` mỗi lần nạp | 200 / 1000 / 100 → reason `over_capacity` | flood (T-10) |
| `args`, `selectors`, `env`, `hosts` | 64 phần tử mỗi mảng | memory/DoS |
| `detail_json` trong audit | 512 ký tự, **masked**, chỉ `{field, reason_code}` | rò credential qua thông điệp lỗi (T-02) |

Bộ `reason_code` đóng, mọi lỗi parse/validate đều rơi vào một mã (không `KeyError`/`TypeError`/
`RecursionError` thoát ra): `schema_invalid`, `kind_mismatch`, `id_invalid`, `unsupported_format`,
`file_too_large`, `malformed_json` (gồm `RecursionError`), `encoding_invalid` (`UnicodeDecodeError`),
`symlink_manifest`, `absolute_scope`, `env_literal`, `restart_out_of_range`, `pattern_unsafe`,
`over_capacity`. Quét cây bằng `os.scandir(follow_symlinks=False)`; một manifest là symlink ⇒
`symlink_manifest`, không đi theo.
