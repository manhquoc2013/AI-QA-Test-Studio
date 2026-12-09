---
module: M-014
stage: engineering-solution-designer
status: proposed
depends-on: [M-011, M-013]
schema-version-target: 4
adr: [ADR-008, ADR-009, ADR-010, ADR-011, ADR-012, ADR-013]
revised: "rev2 (2026-12-09) — QA-1/QA-3/QA-4/QA-5 truy nguồn NFR-6/NFR-2/NFR-7/NFR-8 của lean spec rev2, OD-3 đóng; WO-ext-migration trỏ đúng hai tệp F-035 pin literal phiên bản (R5 đóng); rev3 — QA-3 nêu rõ hai số của probe (timeout_ms=2000 mỗi lần, interval_ms=5000 mỗi chu kỳ) khớp OD-4, không ngưỡng nào đổi; rev4 — đóng MF-01..MF-05 của security review (fs scope component-wise, MCP spawn opt-in + env secret-ref, hạ tuyên bố cưỡng chế child thành residual R8, clamp restart + bỏ FK CASCADE, audit append_once + fail-closed) + T-01/02/04/05/10/13/14/15"
---

# Design Plan — M-014 Extension Platform (F-048..F-051)

## Decision record

| # | Quyết định | Chốt | Rejected (1 lý do) | ADR |
|---|---|---|---|---|
| D1 | Manifest schema + layout | JSON, `.qa/extensions/<level>/{rules,skills,mcp}/*.json`; Pydantic v2 `extra="forbid"`; envelope `{schema_version,id,kind,name,version,requires,permissions}` + trường phẳng theo kind; trần cứng 64 KiB/manifest, 200 manifest/lần | YAML — không có parser trong `pyproject.toml:9-13`, thêm `pyyaml` ngoài write-set (OD-1) | 008 |
| D2 | Load order + override | rank `builtin=0 < workspace=1 < project=2`, khoá `(kind,id)`, resolve một lượt đã sort, mỗi lần che đúng **một** row `override`; đè id của `builtin` phát thêm cảnh báo + `manifest_sha256` | ghi đè ngầm lúc quét — thứ tự `scandir` phá AC-F048-5 | 009 |
| D3 | Validation timing | `load_extensions()` là lời gọi **duy nhất**, chạy ở `main.py:36-37` trước mọi stage; plugin lỗi → `rejected[]` + row, **không** exception, không đăng ký một phần | validate lazy lúc dùng — plugin lỗi sẽ nổ giữa pipeline | 008 |
| D4 | Migration 4 + `plugin_audit` | bảng append-only, cột đúng AC-F051-4 (`plugin_id,event,target,decision,at`), 2 trigger `RAISE(ABORT)`, `project_id` **không FK/CASCADE**, `SCHEMA_VERSION=4`; test đọc `migrations.SCHEMA_VERSION` | FK `ON DELETE CASCADE` — CASCADE bắn trigger con làm `DELETE FROM projects` (`repository.py:711`) ABORT | 011 |
| D5 | Quyền fs/network | scope khớp **từng entry, theo component**, trên path đã `resolve()`+`normcase`; containment trong project root chỉ là biên phụ; host LDH exact `(host,port)`, port 1..65535, kiểm lại mỗi hop redirect; deny trước syscall, guard trả fd `O_NOFOLLOW` | chỉ kiểm `is_relative_to(project_root)` — `fs.write:["tests"]` vẫn ghi được `<project>/src/x.py` (MF-01/T-03) | 010 |
| D6 | Vòng đời MCP | Python tự quản Popen + process-group + `_kill_tree` (snapshot PID, taskkill tuyệt đối); **không auto-start** — opt-in `.qa/extensions/enabled-mcp.json` do operator tạo; env con = allowlist + secret ref; `min(declared,3)` restart, `clamp(500,30 000)` backoff | auto-start ở hook load — repo clone từ nguồn ngoài = RCE (T-07), và `dict(os.environ)` đưa `QA_ORCH_TOKEN` tới con (T-08) | 012 |
| D7 | Skill `token_budget` + `requires.mcp` | pre-check trong `hooks.before_step`, chèn ngay **trước** `runtime.py:145`, `charge` tính theo **từng attempt** bằng công thức của runtime, thứ tự `requires.mcp` → ngân sách, giữ `>` | hook nhận `charge` của caller — runtime cộng retry suffix, caller không biết (T-13) | 013 |
| D8 | 3 sample plugin | `app/extensions/builtin/{rules,skills,mcp}/*.json` — seed cấp builtin, nạp được trên cài đặt sạch; sample `mcp` **khai báo mà không bật** | đặt ở repo root `.qa/` — làm bẩn workspace người dùng | 008 |
| D9 | Hook + ownership | 4 hook tối thiểu (`main.py`, `generator/__init__.py`, `agents/runtime.py`, `evidence/store.py`); `main.py` chỉ `load_extensions()`, **không** `start()` | sửa M-011/M-013 — ngoài scope, phá "byte-identical" | 013 |

**OD-1** → resolved: JSON (ADR-008). **OD-2** → resolved: cổng rule ở cuối `generate_all`, trước thực thi M-013 (ADR-013).

## Quality-attribute scenarios

Nguồn số: bảng NFR của lean spec rev3 — mọi ngưỡng dưới đây nay có `NFR-n` đỡ (trước rev2 bảng NFR không có ngưỡng hiệu năng, đó là lý do OD-3 ra đời; rev3 chỉ tách rõ hai số của probe, không đổi ngưỡng).

| ID | Kịch bản | Ngưỡng | Oracle | Nguồn |
|---|---|---|---|---|
| QA-1 | Nạp toàn bộ cây `.qa/extensions/` (≤200 plugin) trên máy dev | ≤ 500 ms, 0 syscall mạng khi nạp | `test_ext_loader.py` đo `time.monotonic` | **NFR-6** |
| QA-2 | Tất định: hai lần nạp cùng cây | `report_digest` và thứ tự finding giống từng byte, 0 row audit mới | AC-F048-5 | AC-F048-5 (+`NFR-5`) |
| QA-3 | Một MCP server chết | peer vẫn `healthy`, registry không ném lỗi; unhealthy sau 2 lần trượt liên tiếp ⇒ phát hiện trong ≤ 2 chu kỳ probe (≤ 10 s với `interval_ms=5000`), mỗi lần probe có timeout riêng `timeout_ms=2000` | AC-F050-2 | **NFR-2** (+ lean-spec OD-4) |
| QA-4 | Stop registry 2 server | 0 PID sống ≤ 6 s (3 s grace rồi kill), start lại sạch | AC-F050-4 | **NFR-7** |
| QA-5 | Ghi audit | p99 ≤ 5 ms/row (một `INSERT` trong `BEGIN IMMEDIATE`), đo ở 10k row | AC-F051-3 | **NFR-8** |

## Seams and contracts

Anchor đã đọc: `migrations.py:29,256-260,269-301` · `main.py:27-45` (`Repository` :36, `AgentRuntime` :37) · `generator/__init__.py` `generate_all` (return ~:170-184) · `agents/runtime.py:137-152` (`charge` **trong vòng attempt** ở :144, so sánh `>` ở :145, `.complete(` duy nhất ở :152) · `evidence/store.py` · `repository.py:708-714` (`DELETE FROM projects` :711), `:876-891` (`write_tx`) · `queue.py:26,30-44` (thread tên `storage-single-writer`, `submit` chặn ở `future.result()`) · `security/secrets.py:23-28,74,112` (`env://`/`keyring://`, `ENV_KEY_PREFIXES`, `ENV_KEY_DENY`, `parse_secret_ref`, `resolve_secret`) · `browser/playwright_binding.py:135-153` (tiền lệ `dict(os.environ)` — **không** bắt chước).

| C | Hợp đồng (đúng dạng consumer sẽ gõ) |
|---|---|
| C1 | `manifest.py` (NEW): `PluginEnvelope(BaseModel)`, `model_config = ConfigDict(extra="forbid")`; union `Annotated[RuleManifest\|SkillManifest\|McpManifest, Field(discriminator="kind")]`; `parse_manifest(raw: bytes) -> PluginEnvelope` raise `ManifestInvalid(reason_code, field, detail)` với `reason_code ∈ {schema_invalid, kind_mismatch, id_invalid, unsupported_format, file_too_large, malformed_json, encoding_invalid, symlink_manifest, absolute_scope, env_literal, restart_out_of_range, pattern_unsafe, over_capacity}`; `detail` đã mask, ≤512. `McpManifest`: `transport: "stdio"`, `env: dict[str, str]` **chỉ secret ref** `^(env\|keyring)://[A-Za-z0-9_./-]+$` (literal ⇒ `env_literal`), `health = {timeout_ms: 2000, interval_ms: 5000, tool: "initialize"}`, `restart = {max_restarts: int 0..3 = 3, backoff_ms: int 500..30_000 = 500}` (ngoài khoảng ⇒ `restart_out_of_range`); `${ENV:NAME}` không thuộc hợp đồng (không AC nào pin), nếu xuất hiện thì là sugar 1:1 của `env://NAME`, canonicalise trước validate. Trần: 64 KiB/manifest trước `json.loads`, mỗi mảng ≤64 phần tử, `pattern` ≤256 và bị từ chối nếu có nested quantifier/backreference (`pattern_unsafe`) |
| C2 | `__init__.py` (NEW): `load_extensions(root, *, project_root=None, project_id=None, audit=None) -> LoadOutcome`; `LoadOutcome(report, status)` với `status ∈ {"ready","extensions_disabled_audit_failed"}`; `LoadReport(loaded, rejected, overrides, digest)` bất biến; trần 200 manifest / 1000 entry / 100 `rejected` (`over_capacity`); `os.scandir(follow_symlinks=False)`; đè id `builtin` ⇒ `Warning('builtin_override')`; thứ tự `(rank, kind, id)` |
| C3 | `permissions.py` (NEW): `ScopeSpec(fs_read, fs_write, hosts)`; `PermissionGuard(scope_root, spec)`; `check_fs(mode, rel) -> OpenedFile` — khớp **component-wise** từng entry của đúng mode (`rel_parts[:len(entry)] == entry`), rồi containment project root như biên phụ, rồi `os.open(..., O_NOFOLLOW)`; raise `PermissionDenied(plugin_id, kind, target)`; `check_net(host, port) -> None` — LDH ASCII, từ chối `<0x21`, `:` `/` `[` `]`, port 1..65535 |
| C4 | `audit.py` (NEW): `PluginAuditWriter(write_tx)`; `append(event, level, kind, plugin_id, target, decision, *, plugin_version=None, detail=None, manifest_sha256=None, actor="system:loader", project_id=None)` — `detail` masked + ≤512, chỉ `{field, reason_code}`; `append_once(...)` **chỉ** cho `loaded`/`override`/`rejected`; `deny`/`restart`/`failed` luôn ghi (100 deny ⇒ 100 row); gọi từ writer thread ⇒ `AuditWriterReentered` (so tên thread `storage-single-writer`) thay vì deadlock; `verify_triggers() -> bool` đếm 2 trigger trong `sqlite_master` |
| C5 | `migrations.py`: `_v4_plugin_audit(conn)`, `_LADDER[4]`, `SCHEMA_VERSION = 4` — DDL như ADR-011, `project_id TEXT` **không** FK, 2 trigger, 2 index |
| C6 | `rules/__init__.py` (NEW): `RuleEngine(report)`; `apply(trigger, artifacts) -> tuple[Finding,...]`; `Finding(rule_id, severity, path, line, message)`; `severity=="block"` ⇒ `RuleBlocked(findings)`; scan theo dòng, dòng >4 KiB bị cắt, pattern compile một lần |
| C7 | `skills/__init__.py` (NEW): `SkillRegistry.prepare(skill_ids, *, mcp_states, charge, remaining_budget) -> PreparedSkills` raise `SkillUnavailable(reason, missing)` khi `requires.mcp` không `healthy` (**kiểm trước**) hoặc `charge > remaining_budget`; registry thuần, không phụ thuộc `AgentRuntime` |
| C8 | `mcp/registry.py` (NEW): `McpRegistry(audit, max_concurrent=2)`; `start(specs, *, enabled: frozenset[str])` — **chỉ** spawn id trong `enabled`, id lạ ⇒ `rejected`/`unknown_server`, không opt-in ⇒ 0 tiến trình + `loaded` `detail={"started": false}`; env con = allowlist `{PATH, SystemRoot, SYSTEMROOT, COMSPEC, PATHEXT, TEMP, TMP, HOME, LANG, LC_ALL}` + `secrets.resolve_secret` (fail-closed); `list_tools()` namespace `"<server_id>.<tool>"`; `stop()` idempotent ⇒ `tracked == 0`; `__enter__/__exit__` + `atexit` |
| C9 | `hooks.py` (NEW): `load(repo, root, project_root=None) -> LoadReport`; `after_generate(report, generated) -> tuple[Finding,...]` (raise `RuleBlocked`, ghi `extensions/blocked.json` = findings + `report_digest`; docstring ghi rõ consumer nào đọc thẳng `artifact_root` phải chạy lại cổng); `before_step(report, runtime, *, step_key, requires_mcp=()) -> None` — đọc `runtime.remaining_budget`, không nhận `charge` từ caller; mọi hàm no-op khi `report` rỗng |
| C10 | Data: `builtin/rules/api-assertion.json` (`R-API-STATUS`), `builtin/skills/evidence-first.json` (`S-EVIDENCE-FIRST`), `builtin/mcp/local-fixture.json` (`MCP-LOCAL-FIXTURE`, khai báo **không** bật) + fixture `tests/test/fixtures/extensions/enabled-mcp.json` |

## Security review closure (rev4)

| MF | Threat | Thay đổi trong plan/ADR | Oracle (closure) |
|---|---|---|---|
| MF-01 | T-03 | D5 + C3 + ADR-010 bước 2: khớp **từng entry scope theo component**, containment là biên phụ; thêm `absolute_scope` ở C1 | `test_ext_permissions.py` — `src/x.py`, `tests-evil`, `../` đều `Deny`, hash đích không đổi |
| MF-02 | T-07+T-08 | D6 + C1 + C8 + ADR-012 §Spawn policy: không auto-start, opt-in `enabled-mcp.json`; `env` chỉ secret ref qua `secrets.resolve_secret`; env con allowlist, **không** `dict(os.environ)`; `${ENV:NAME}` không thuộc hợp đồng (không AC nào pin) — nếu xuất hiện là sugar 1:1 của `env://NAME` | `test_ext_mcp_registry.py::test_no_spawn_without_optin`, `::test_child_env_is_filtered` |
| MF-03 | T-06 | C8 + D6 + ADR-012: tuyên bố "F-051 cưỡng chế fs/network của MCP child" bị **hạ** thành residual **R8**; guard chỉ in-process. Câu chữ trong brief F-050 (§Description/§Out of Scope) do `business-analyst` sửa — xem blockers | brief F-050 dòng 20/48 không còn câu sai (owner: business-analyst) + R8 ghi trong plan |
| MF-04 | T-09+T-12 | C1 + C5 + ADR-008/011: `restart` bound ở validate + `min(declared,3)`/`clamp(500,30 000)` trong `process.py`; `project_id` bỏ FK và CASCADE | `test_ext_mcp_registry.py::test_restart_cap_ignores_manifest_raising`, `test_ext_migration_v4.py::test_project_delete_keeps_audit_rows` |
| MF-05 | T-11+T-12 | C4 + C9 + ADR-011/013: `append_once` chỉ `loaded/override/rejected`; writer-thread ⇒ `AuditWriterReentered`; audit lỗi ⇒ extension không nạp + `main()` = 2; `verify_triggers()` 2 trigger; hạ mức tuyên bố append-only | `test_ext_audit.py` (100 deny ⇒ 100 row, writer thread raise), `test_ext_migration_v4.py` (2 trigger, không `DROP TRIGGER` từ sản phẩm) |
| T-01/T-02 | TB1 | C1 `reason_code` đóng + trần 64 KiB + `scandir(follow_symlinks=False)`; C4 `detail` masked/≤512, không echo value | `test_ext_manifest.py`, `test_ext_loader.py`, `test_ext_audit.py` |
| T-04/T-05 | TB3 | C3 trả fd `O_NOFOLLOW`; LDH + port range + `check_net` mỗi hop, `max_redirects ≤ 3` | `test_ext_permissions.py` |
| T-10 | TB1→TB5 | C1/C6 `pattern_unsafe` + dòng 4 KiB + trần 200/1000/100 | `test_ext_rule_engine.py`, `test_ext_loader.py` |
| T-13 | TB5→A6 | C7/C9 + ADR-013: `remaining_budget` công khai, `charge` theo attempt, thứ tự `requires.mcp` → ngân sách → `.complete(` | `test_ext_hooks.py`, `test_ext_skill_registry.py` |
| T-14 | TB5→A1 | C9 `extensions/blocked.json` + `runtime.py:152` là call site `.complete(` duy nhất | `test_ext_hooks.py` |
| T-15 | TB6 | C2/C4 `manifest_sha256` + level trong `loaded`/`override`, cảnh báo khi đè id builtin, digest trong load-report | `test_ext_loader.py`, `test_ext_builtin_samples.py` |

## Compatibility and rollback

- **Schema:** `plugin_audit` là **additive only** — chưa có reader cũ. Bậc 4 chạy trong một `BEGIN IMMEDIATE`; raise ⇒ rollback về v3. Downgrade không hỗ trợ (build cũ từ chối DB v4 — AC-F051-5). `project_id` không FK nên xoá project **không** chạm audit và không bị trigger chặn.
- **Code:** không có `.qa/extensions/` ⇒ `LoadReport` rỗng, 4 hook no-op ⇒ M-011 `generate_all` và M-013 hành vi **không đổi**. Rollback = revert 4 diff hook (~6 dòng mỗi file).
- **Fail-closed mới:** audit không ghi được ⇒ extension không nạp, `main()` trả 2. Đây là thay đổi hành vi *chỉ khi* `.qa/extensions/` tồn tại.
- **Contract không đổi:** `generate_all(...)` giữ chữ ký và giá trị trả; chỉ *thêm* khả năng raise `RuleBlocked`.

## Work orders

| WO | Owner | Files | Contract | AC | Verify | Done when |
|---|---|---|---|---|---|---|
| WO-ext-manifest | engineering-backend-developer-wave-1 | `services/agent-orchestrator/app/extensions/manifest.py` (NEW), `services/agent-orchestrator/app/extensions/__init__.py` (NEW), `services/agent-orchestrator/tests/test/test_ext_manifest.py` (NEW) | C1 | AC-F048-4, AC-F049-4 | `python -m pytest services/agent-orchestrator/tests/test/test_ext_manifest.py -q` | 64 KiB + JSON lồng sâu + bytes không UTF-8 + `.yaml` + `token_budget` âm + `restart` ngoài khoảng + `env` literal + `(a+)+$` ⇒ `ManifestInvalid` đúng `reason_code`; không `KeyError/TypeError/RecursionError` |
| WO-ext-loader | engineering-backend-developer-wave-1 | `services/agent-orchestrator/app/extensions/loader.py` (NEW), `services/agent-orchestrator/tests/test/test_ext_loader.py` (NEW), `services/agent-orchestrator/tests/test/fixtures/extensions/**` (NEW) | C2, D2 | AC-F048-1, AC-F048-5, AC-F049-3, AC-F050-5 | `python -m pytest services/agent-orchestrator/tests/test/test_ext_loader.py -q` | 3 cấp cùng `R-01` ⇒ 1 rule rank project + đúng 1 row `override`; nạp 2 lần ⇒ `digest` giống, 0 row mới; symlink manifest ⇒ `symlink_manifest`; 10k tệp ⇒ `over_capacity` ≤3 s; đè id builtin ⇒ cảnh báo + `manifest_sha256` |
| WO-ext-permissions | engineering-backend-developer-wave-1 | `services/agent-orchestrator/app/extensions/permissions.py` (NEW), `services/agent-orchestrator/tests/test/test_ext_permissions.py` (NEW) | C3, D5 | AC-F051-1, AC-F051-2 | `python -m pytest services/agent-orchestrator/tests/test/test_ext_permissions.py -q` | scope `tests` ⇒ `src/x.py`, `tests-evil`, `../` đều `Deny`; symlink swap sau check ⇒ 0 byte; `api.internal\r\nX:1`, userinfo, `[::1]`, port 0/65536 ⇒ `Deny` trước socket |
| WO-ext-audit | engineering-backend-developer-wave-1 | `services/agent-orchestrator/app/extensions/audit.py` (NEW), `services/agent-orchestrator/tests/test/test_ext_audit.py` (NEW) | C4, D4 | AC-F051-4 | `python -m pytest services/agent-orchestrator/tests/test/test_ext_audit.py -q` | row đủ `plugin_id,event,target,decision,at`; `detail` chứa `password=` bị mask, ≤512; 100 `deny` ⇒ 100 row; gọi trong writer thread ⇒ `AuditWriterReentered` (không treo); `append_once` chỉ 3 event |
| WO-ext-migration | engineering-backend-developer-wave-1 | `services/agent-orchestrator/app/storage/migrations.py` (edit), `services/agent-orchestrator/tests/test/test_ext_migration_v4.py` (NEW), `services/agent-orchestrator/tests/test/test_explorer_site_model_store.py` (edit), `services/agent-orchestrator/tests/explorer/test_site_model_store.py` (edit), `services/agent-orchestrator/tests/test/test_account_lease.py` (edit) | C5, D4 | AC-F051-3, AC-F051-5 | `python -m pytest services/agent-orchestrator/tests/test/test_ext_migration_v4.py services/agent-orchestrator/tests/test/test_explorer_site_model_store.py services/agent-orchestrator/tests/explorer/test_site_model_store.py services/agent-orchestrator/tests/test/test_account_lease.py -q` | v3→v4 một transaction, chạy lại no-op; đúng 2 trigger sau migrate; `UPDATE`/`DELETE` ABORT còn `INSERT` chạy; xoá project giữ nguyên audit row; ba tệp F-035/F-021 **chỉ** đổi pin phiên bản, 0 thay đổi hành vi: `test_explorer_site_model_store.py:291,295-296,305-306` và `tests/explorer/test_site_model_store.py:65,150,153-154,166` đổi literal `3` → `migrations.SCHEMA_VERSION`; `test_account_lease.py` đổi `:373,394,404,407` literal `3` → `migrations.SCHEMA_VERSION`, `:382` `len(begins) == 1` → `len(begins) == migrations.SCHEMA_VERSION - 2`, `:396` `== 2` → `== migrations.SCHEMA_VERSION - 1` |
| WO-ext-rules | engineering-backend-developer-wave-1 | `services/agent-orchestrator/app/extensions/rules/__init__.py` (NEW), `services/agent-orchestrator/app/extensions/rules/engine.py` (NEW), `services/agent-orchestrator/app/extensions/rules/pattern.py` (NEW), `services/agent-orchestrator/tests/test/test_ext_rule_engine.py` (NEW) | C6 | AC-F048-3 | `python -m pytest services/agent-orchestrator/tests/test/test_ext_rule_engine.py -q` | `(a+)+$`/backreference ⇒ `rejected` `pattern_unsafe`; dòng 1 MiB không treo; finding có `rule_id/path/line`; `block` ⇒ `RuleBlocked` + đúng 1 row |
| WO-ext-skills | engineering-backend-developer-wave-1 | `services/agent-orchestrator/app/extensions/skills/__init__.py` (NEW), `services/agent-orchestrator/app/extensions/skills/registry.py` (NEW), `services/agent-orchestrator/tests/test/test_ext_skill_registry.py` (NEW) | C7 | AC-F049-1, AC-F049-2 | `python -m pytest services/agent-orchestrator/tests/test/test_ext_skill_registry.py -q` | `requires.mcp` failed ⇒ `SkillUnavailable` nêu tên server, 0 token, 0 LLM call (kiểm **trước** ngân sách); `charge==remaining` chạy, `+1` chặn; replay không tính token |
| WO-ext-mcp | engineering-backend-developer-wave-1 | `services/agent-orchestrator/app/extensions/mcp/__init__.py` (NEW), `services/agent-orchestrator/app/extensions/mcp/registry.py` (NEW), `services/agent-orchestrator/app/extensions/mcp/process.py` (NEW), `services/agent-orchestrator/app/extensions/mcp/client.py` (NEW), `services/agent-orchestrator/tests/test/test_ext_mcp_registry.py` (NEW), `services/agent-orchestrator/tests/test/fixtures/stub_mcp_server.py` (NEW) | C8, D6 | AC-F050-1..4 | `python -m pytest services/agent-orchestrator/tests/test/test_ext_mcp_registry.py -q` | thiếu opt-in ⇒ **0 tiến trình con**; con không thấy `QA_ORCH_TOKEN`, literal `sk-…` ⇒ `rejected`; manifest `max_restarts:100000` ⇒ ≤4 spawn rồi `failed`; 2 span PID chồng lấn; sau `stop()` `tracked==0`, cháu detach chết |
| WO-ext-hooks | engineering-backend-developer-wave-1 | `services/agent-orchestrator/app/extensions/hooks.py` (NEW), `services/agent-orchestrator/app/main.py` (edit), `services/agent-orchestrator/app/generator/__init__.py` (edit), `services/agent-orchestrator/app/agents/runtime.py` (edit), `services/agent-orchestrator/app/evidence/store.py` (edit), `services/agent-orchestrator/tests/test/test_ext_hooks.py` (NEW) | C9, D7, D9 | AC-F048-3, AC-F049-1, AC-F049-5 | `python -m pytest services/agent-orchestrator/tests/test/test_ext_hooks.py -q` | audit lỗi ⇒ 0 plugin, `main()` = 2; manifest lỗi ⇒ vẫn exit 0; `charge==budget` chạy, `+1` chặn; block ⇒ `blocked.json` có findings; không extension ⇒ `generate_all` byte-identical. Điểm chèn: `main.py` sau `Repository(conn)` trước `AgentRuntime(...)`, `generator/__init__.py` cuối `generate_all`, `agents/runtime.py` ngay trước so sánh budget + accessor `remaining_budget`, `evidence/store.py` thêm `write_extension_report` |
| WO-ext-samples | engineering-backend-developer-wave-1 | `services/agent-orchestrator/app/extensions/builtin/rules/api-assertion.json` (NEW), `services/agent-orchestrator/app/extensions/builtin/skills/evidence-first.json` (NEW), `services/agent-orchestrator/app/extensions/builtin/mcp/local-fixture.json` (NEW), `services/agent-orchestrator/tests/test/test_ext_builtin_samples.py` (NEW) | C10 | AC-F048-2 | `python -m pytest services/agent-orchestrator/tests/test/test_ext_builtin_samples.py -q` | 3/3 nạp, `rejected` rỗng, rule set có `R-API-STATUS`, sample `mcp` **không** spawn (khai báo mà không bật), `manifest_sha256` trong report |
| WO-ext-verify | engineering-backend-developer-wave-1 | none (report-only) | after WO-ext-* | all | `python -m pytest services/agent-orchestrator/tests/test/test_ext_*.py -q` + `python -m app.main :memory:` từ `services/agent-orchestrator` | tất cả xanh; in `extensions: loaded=3 rejected=0 mcp=1 declared, 0 started`; `python scripts/check_layers.py` exit 0 |

## Acceptance mapping (AC → design element → WO → planned test)

| AC | Design element | WO | Planned test |
|---|---|---|---|
| AC-F048-1 | D2 resolve + row `override` (C2) | WO-ext-loader | `test_ext_loader.py::test_override_three_levels_single_row` |
| AC-F048-2 | D8 seed builtin (C10) | WO-ext-samples | `test_ext_builtin_samples.py::test_clean_install_loads_three_builtin` |
| AC-F048-3 | D9 cổng `after_generate` + `RuleBlocked` (C6/C9) | WO-ext-rules, WO-ext-hooks | `test_ext_rule_engine.py::test_block_severity_reports_location_and_audits` |
| AC-F048-4 | D3 validate trước pipeline, `rejected[]` (C1/C2) | WO-ext-manifest, WO-ext-loader | `test_ext_loader.py::test_invalid_plugin_rejected_valid_ones_loaded_no_raise` |
| AC-F048-5 | D2 sort + `append_once` (C2/C4) | WO-ext-loader | `test_ext_loader.py::test_two_loads_byte_identical_no_duplicate_audit` |
| AC-F049-1 | D7 pre-check ngân sách (C7/C9) | WO-ext-skills, WO-ext-hooks | `test_ext_skill_registry.py::test_budget_exceeded_blocks_before_llm_call` |
| AC-F049-2 | D7 `requires.mcp` gate (C7) | WO-ext-skills | `test_ext_skill_registry.py::test_requires_mcp_refuses_when_server_failed` |
| AC-F049-3 | D2 áp cho skill, `shadowed` | WO-ext-loader | `test_ext_loader.py::test_skill_override_shadowed_once` |
| AC-F049-4 | D1 schema skill | WO-ext-manifest | `test_ext_manifest.py::test_negative_token_budget_and_bad_requires_rejected` |
| AC-F049-5 | D7 giữ toán tử `>` | WO-ext-hooks | `test_ext_hooks.py::test_budget_boundary_equal_allowed_one_over_blocked` |
| AC-F050-1 | D6 spawn 2 song song (C8) | WO-ext-mcp | `test_ext_mcp_registry.py::test_two_servers_healthy_with_overlapping_pid_span` |
| AC-F050-2 | D6 probe + cô lập peer | WO-ext-mcp | `test_ext_mcp_registry.py::test_probe_marks_restarting_and_keeps_peer_healthy` |
| AC-F050-3 | D6 trần restart + fail-closed | WO-ext-mcp | `test_ext_mcp_registry.py::test_restart_cap_fails_closed_and_drops_tools` |
| AC-F050-4 | D6 `_kill_tree` + `stop_all` | WO-ext-mcp | `test_ext_mcp_registry.py::test_stop_leaves_no_live_pid_and_restarts_clean` |
| AC-F050-5 | D2 `server_id` + namespace tool | WO-ext-loader, WO-ext-mcp | `test_ext_mcp_registry.py::test_duplicate_server_id_single_spawn_and_namespaced_tools` |
| AC-F051-1 | D5 `check_fs` trước syscall (C3) | WO-ext-permissions | `test_ext_permissions.py::test_write_outside_scope_denied_file_hash_unchanged` |
| AC-F051-2 | D5 `check_net` | WO-ext-permissions | `test_ext_permissions.py::test_network_denied_before_socket_open` |
| AC-F051-3 | D4 trigger append-only | WO-ext-migration | `test_ext_migration_v4.py::test_audit_table_rejects_update_and_delete` |
| AC-F051-4 | D4 shape + fail-closed (C4) | WO-ext-audit | `test_ext_audit.py::test_row_shape_and_append_failure_aborts_action` |
| AC-F051-5 | D4 bậc 4 transaction/idempotent | WO-ext-migration | `test_ext_migration_v4.py::test_ladder_v4_transactional_idempotent_downgrade_refused` |

## Risks and open decisions

| # | Rủi ro / quyết định mở | Owner |
|---|---|---|
| OD-3 | **RESOLVED (rev2, xác nhận rev3):** lean spec rev3 mint `NFR-6` (≤200 plugin ≤500 ms, 0 syscall mạng), `NFR-7` (0 PID ≤6 s), `NFR-8` (audit `INSERT` p99 ≤5 ms/row ở 10k) và siết `NFR-2` (≤2 chu kỳ probe) — đúng ngưỡng QA-1/QA-4/QA-5/QA-3. QA-2 giữ AC-F048-5 (+`NFR-5`). Overturn: project owner (lean-spec OD-4) | project owner |
| R1 | `pattern` do người dùng khai ⇒ ReDoS. Giảm thiểu: `pattern_unsafe` chặn nested quantifier/backreference, ≤256 ký tự, dòng ≤4 KiB, ≤1 MiB/file | engineering-solution-designer → code-reviewer |
| R2 | Hai implementation vòng đời tiến trình (Rust `qa-supervisor` + Python) có thể lệch (ADR-012) | security review (L path) |
| R3 | Volume `plugin_audit`: `loaded` cho mọi plugin mỗi khởi động. Giảm thiểu: `append_once` + index `(kind, plugin_id, seq DESC)`; đo ở QA-5 | engineering-solution-designer |
| R4 | Người dùng viết `.yaml` bị `rejected` (`unsupported_format`) — thông điệp phải nêu "chỉ hỗ trợ .json" | WO-ext-loader |
| R5 | **ĐÓNG (rev2, bằng chứng trên đĩa):** `tests/test/test_storage.py` **không** có literal version. Hai tệp pin thật là `tests/test/test_explorer_site_model_store.py:291,295-296,305-306` và `tests/explorer/test_site_model_store.py:65,150,153-154,166` | engineering-backend-developer-wave-1 |
| R6 | Hai tệp F-035 tồn tại sẵn (`tests/test/`, `tests/explorer/`) ⇒ chỉ sửa literal, không di chuyển/đổi tên; docstring `test_explorer_site_model_store.py:5-6` còn ghi `== 2` — ngoài phạm vi | code-reviewer |
| R7 | Số `OD-3` mang hai nghĩa: lean spec = hình dạng `plugin_audit` (ADR-011), plan = khoảng trống NFR (đã đóng). Đọc theo ngữ cảnh tệp | software-project-manager |
| **R8** | **Residual (MF-03/T-06):** guard fs/network của F-051 là **in-process**, **không** cưỡng chế tiến trình MCP con — con chạy bằng quyền OS của operator. Biện pháp thật là opt-in + env tối thiểu (ADR-012 §Spawn policy). OS sandbox ngoài scope: `project owner` quyết định nếu muốn | project owner |
| **R9** | **Residual (T-12):** append-only đúng trong biên *mã sản phẩm + lỗi vô ý*; ai ghi được `studio.db` vẫn `DROP TRIGGER` rồi `DELETE` được. Giảm thiểu: `verify_triggers()` lúc nạp, sản phẩm không phát `DROP TRIGGER` | security review |
| **R10** | **Residual (T-09):** Windows dùng `taskkill /T` theo snapshot PID, không phải Job Object ⇒ cháu re-parent có thể sót. Job Object `KILL_ON_JOB_CLOSE` cần `ctypes`, để sau; `stop()` vẫn phải đạt `tracked==0` cho tiến trình đã spawn trực tiếp | engineering-solution-designer |
| **R11** | **Residual (T-14):** artifact bị block vẫn nằm trên đĩa; consumer đọc thẳng `artifact_root` vòng qua cổng. Giảm thiểu: `extensions/blocked.json`, M-013 chỉ nhận `GenerateResult`, `runtime.py:152` là call site `.complete(` duy nhất | code-reviewer |
| **R12** | **Cập nhật hiện trạng (không đổi hợp đồng):** `app/storage/migrations.py` trên đĩa đã có `SCHEMA_VERSION = 4` (`:33`), DDL `plugin_audit` (`:266-288`) và `_LADDER[4] = _v4_plugin_audit` (`:308-312`), nên các anchor dòng cũ trong §seams đã trượt — WO-ext-migration **xác nhận** bậc 4 + 2 trigger thay vì thêm lại. Cột `Files` dùng đường dẫn trần (không hậu tố dòng) để dispatch khớp đúng file; pin dòng nằm ở cột Done-when | orchestrator |
| note | Lean spec gợi ý tên `test_extension_*.py`, plan dùng `test_ext_*.py`. QA wave 1 chốt **một** bộ tên; cột planned test của bảng trên là hợp đồng cho wave 2 | qa-engineer-wave-1 |
