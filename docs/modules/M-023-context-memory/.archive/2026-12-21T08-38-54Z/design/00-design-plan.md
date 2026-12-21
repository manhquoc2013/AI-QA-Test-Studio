---
module: M-023
stage: engineering-solution-designer
verdict: Pass
feature: F-080 Context Compression (P7.1); F-081 giữ proposed, ngoài phạm vi
source: ba/00-lean-spec.md; _features/F-080-context-compression/feature-brief.md; TRI-1797650030486-a282; kế hoạch P7 §4 + phụ lục §D/§F; docs/adr/ADR-020-context-compression-order.md
seam: services/agent-orchestrator/app/agents/runtime.py:652-763
---
# Design Plan — M-023 F-080 Context Compression

## Decision record
- **Context & forces:** pre-call hook hiện là mask hai vế → skill gate → `attempt_charge`/budget → adapter (`runtime.py:652-763`); prompt log/JSON lặp đẩy token/chi phí; `SecretMasker` là ranh giới zero-leak (ADR-006); yêu cầu opt-in mặc định tắt, không bảng/migration, không đổi M-017, không copy `knowledges/` (D-10).
- **Chosen OD-1 (mask → compress → budget):** cố định trong mỗi attempt; compressor chỉ nhận text đã mask; `attempt_charge`, cổng budget, `_ext_before_step` và `call_kwargs` adapter dùng text sau nén; ghi hồ sơ `docs/adr/ADR-020-context-compression-order.md` (Accepted). Reversal: chỉ lật nếu ADR-006/ADR-013 bị thay — không lật thứ tự trong P7.1.
- **Chosen OD-2 (thuật toán):** LZ77-style greedy back-reference (`Method`: LZ77 lossless — Ziv & Lempel 1977) trên văn bản stdlib: mỗi vùng lặp ≥24 ký tự sau lần xuất hiện đầu được thay bằng marker `[[CTX:B:<offset>:<length>]]` trỏ về offset trong text đã escape; literal `[[CTX:` trong input escape thành `[[CTX:ESC]]`; `restore` giải marker rồi giải escape ⇒ `restore(compress(x))==x`. Placeholder `[REDACTED_*]` (5 token, `secret_masker.PLACEHOLDERS`) là đảo không nén: không match nào bắt đầu/kết thúc/kéo qua chúng ⇒ byte và số đếm từng loại bất biến. Tất định (dict giữ vị trí đầu, quét trái→phải); không lợi ⇒ trả nguyên văn. Rejected: `zlib`/`base64` (LLM không đọc được), dedupe theo dòng (trượt JSON một dòng), tóm tắt/ML (lossy, cấm). Reversal: nếu QA wave 2/campaign thật cho thấy chất lượng trả lời giảm hoặc <20% trên fixture thật ⇒ thay transform sau cùng interface `compress`/`restore`.
- **Chosen OD-3 (M-017):** `prompt_chars` cho `TaskSignals` (level/effort/trail) giữ đo trên text đã mask **trước** nén ⇒ level/effort/charge/trail y hệt giữa `off` và `lossless`; không sửa `complexity.py`/`reasoning_settings.py`.
- **Chosen OD-4 (metrics/trace):** `CompressionTrace` (NamedTuple, alias `CompressionMetrics`) một record mỗi attempt trên `runtime.compression_traces` (property alias đọc: `compression_metrics`, `compression_decisions`): `step_key, attempt, mode, tokens_before, tokens_after, tokens_saved, event, outcome`; `event="compression.failed"` chỉ khi fallback; `outcome` ∈ `off|compressed|fallback`; chỉ int/enum/step_key, không prompt/secret, không persist DB. Luôn ghi record kể cả `mode=off` (`before==after`, `saved=0`) để AC-1/AC-2 đo được.

## Quality-attribute scenarios
| ID | Scenario | Target đo | Nguồn |
|---|---|---|---|
| NFR-1 | `mode=lossless`, fixture log/JSON lặp ≥10k token (`tokens_before`) | `tokens_after ≤ 0.80 × tokens_before`, `tokens_saved > 0`, trace đủ 3 số | phụ lục §D F-080(1); NFR-1 |
| NFR-2 | prompt sau mask có đủ 5 loại `[REDACTED_*]` | đếm từng loại trước = sau, round-trip byte-đúng 100%, leak-scan 0 secret raw trong prompt/metrics/trace | ADR-006; §A.4; NFR-2 |
| NFR-3 | compressor raise hoặc verify false; và `mode=off` | 0 step FAILED vì nén, adapter nhận nguyên bản đã mask, `compression.failed`, `tokens_charged` = baseline; `mode=off` delta 0 (byte/charge/M-017) | §D F-080(1)(3); NFR-3 |
| NFR-4 | cùng input 2 lần; đo thời gian | output giống hệt; thuần stdlib, 0 lời gọi LLM/mạng/model; 1 settings resolve M-015 mỗi attempt (như `read_override`); latency ms chưa có số trong spec → open decision | NFR-4 |

## Seams & contracts
- **`app/agents/context_compression.py` (NEW, chỉ stdlib + `app.settings.registry` + `app.security.secret_masker`):** `COMPRESSION_KEY="context_compression.mode"`, `MODES=("off","lossless")`, `DEFAULT_MODE="off"`, `FAILED_EVENT="compression.failed"`, `MIN_MATCH=24`, `WINDOW=16`, `MARKER_OPEN="[[CTX:"`, `CONTEXT_COMPRESSION_SETTING_KEYS`/alias `COMPRESSION_SETTING_KEYS` = `(SettingKey(key=COMPRESSION_KEY, type="enum", enum=MODES, default=DEFAULT_MODE, secret=False, restart=False, description=...),)`; `compress(text: str) -> str`, `restore(text: str) -> str` (alias `compress_text`/`restore_text`), `compress_pair(system: str, user: str) -> tuple[str, str]` (gọi `compress` qua global module để monkeypatch được), `verify(orig_system, orig_user, out_system, out_user) -> bool` (kiểu `str`, đếm 5 placeholder khớp, `restore(out)==orig`, `len(out)<=len(orig)`), `read_mode(settings, *, project_id=None, workspace_id=None) -> str` (ladder project→workspace→global như `read_override`; key vắng/lỗi/giá trị lạ ⇒ `"off"`), `CompressionTrace`/`CompressionMetrics`.
- **`app/agents/runtime.py` (edit trong `run_step` 652-763 + `__init__`):** thêm `self.compression_traces: list[CompressionTrace] = []` + 2 property alias; mỗi attempt, sau khi dựng `prompt_user` đã mask và **trước** `charge`: giữ `prompt_chars = len(masked_system)+len(prompt_user)` (OD-3); `mode = self._compression_mode()` (gọi `read_mode` với `self._settings`/scope ids, lỗi ⇒ `"off"`); `mode=="lossless"` ⇒ `try: send_system, send_user = context_compression.compress_pair(masked_system, prompt_user); if not verify(...): raise ValueError(...) except Exception: send=(masked_system,prompt_user); event="compression.failed"; outcome="fallback"`; `off` ⇒ `send=(masked_system,prompt_user)`; `tokens_before=estimate_tokens(masked_system,prompt_user)`, `tokens_after=estimate_tokens(send_system,send_user)`, `tokens_saved=before-after`; append trace; `charge=self.attempt_charge(send_system,send_user,wire_max_tokens)`; `_ext_before_step(system=send_system, user=send_user)`; budget gate như cũ; `call_kwargs={"system":send_system,"user":send_user,...}`. Fallback/`off`: charge đúng baseline; `reasoning_decisions`/`records`/`selection_traces`/`_tokens_used` không đổi công thức.
- **`app/api/server.py` (edit):** `from app.agents.context_compression import CONTEXT_COMPRESSION_SETTING_KEYS`; thêm `+ CONTEXT_COMPRESSION_SETTING_KEYS` vào `SHIPPED_SETTING_KEYS` (`server.py:111-118`); `DEFAULT_SETTING_KEYS` giữ `()` (`registry.py:340`); `create_app(settings_keys=CONTEXT_COMPRESSION_SETTING_KEYS)` là đường test AC-7. Không sửa `registry.py`/`settings_router.py`: registry đã trả `SettingValueError("enum_violation")` → 422 trước transaction (`registry.py:192-202`, `settings_router.py:470-476`).
- **Verified anchors:** `secret_masker.py:48-54` (5 placeholder), `registry.py:192-202` (enum), `registry.py:380-387` (mẫu enum key `ui.theme`), `runtime.py:99-101` (`estimate_tokens`), `:333-338` (`attempt_charge`), `:652-763` (pre-call), `server.py:111-118` (`SHIPPED_SETTING_KEYS`), `:253-269` (`create_app`).
- **Security self-check:** (1) ghi key: operator → `PUT /settings/context_compression.mode` với Bearer `QA_ORCH_TOKEN` (TM-1 `_require_settings_token`); M-015 store tự kiểm lại enum/scope/CAS + audit trước transaction (422 `enum_violation`, 0 row); token lưu env, cấp mỗi lần chạy, thu hồi bằng restart — không đổi. (2) ra adapter LLM: text đã mask → compressor thuần → `verify` → adapter; trace chỉ số/enum/step_key; tắt bằng `mode=off`; không boundary/credential mới.
- **Không có `design-contract.md`** (F-080 backend-only, 0 màn hình; nếu cần owner là ui-ux design stage). Oracle QA wave 1 (dev **không sửa**): `services/agent-orchestrator/tests/test/test_context_compression.py`, `test_compression_zero_leak.py`.

## Compatibility & rollback
- **Additive only:** không đổi schema/bảng/dữ liệu bền (`SCHEMA_VERSION=6`, không chạm `migrations.py`), không route/WS event mới, không sửa `app/cli`, `app/ingestion`, `app/extensions/skills`, `app/evidence/report.py`, `campaign_report.py`; F-081 ngoài phạm vi (giữ `proposed`).
- Không có persisted/public shape cần expand→migrate→contract. Rollback: `PUT /settings/context_compression.mode="off"` hoặc xoá key (default `off`) hoặc bỏ tuple khỏi `SHIPPED_SETTING_KEYS` (revert); `mode=off`/key vắng/catalog rỗng = hành vi byte-identical pre-feature.

## Work orders
| WO | Owner | Files | Contract | AC | Verify | Done when |
|---|---|---|---|---|---|---|
| WO-f080-context-compression | engineering-backend-developer-wave-1 | `services/agent-orchestrator/app/agents/context_compression.py` (NEW), `services/agent-orchestrator/app/agents/runtime.py`, `services/agent-orchestrator/app/api/server.py` | #seams--contracts (module API, trace shape, settings wiring) | F-080-AC-1..AC-7 | `python -m pytest tests/test/test_context_compression.py tests/test/test_compression_zero_leak.py -q`; regression `python -m pytest tests/test/test_reasoning_runtime.py tests/test/test_reasoning_policy.py tests/test/test_settings_api.py tests/test/test_settings_registry.py tests/test/test_gap_runtime_skill_mask.py tests/test/test_agent_runtime_contracts.py tests/test/test_settings_ui_theme.py -q` (cwd `services/agent-orchestrator`); `python -m ruff check app tests`; `python scripts/check_layers.py` | AC-1..AC-7 xanh trên 2 oracle (không sửa chúng); `mode=off` byte-identical; `compression_traces` đủ field; fallback + `compression.failed`; key enum 422 `enum_violation` 0 row; không file nào ngoài danh sách |

## Acceptance mapping
| AC | Design element | Oracle |
|---|---|---|
| AC-1 | `read_mode` default `"off"` cho off/absent/catalog rỗng; `send=(masked_system,prompt_user)`; trace off `before==after`, `saved=0` | `test_context_compression.py` |
| AC-2 | `compress_pair` + marker `[[CTX:B:o:l]]` (MIN_MATCH=24); `tokens_before/after` bằng `estimate_tokens` | `test_context_compression.py` (fixture lặp ≥10k token) |
| AC-3 | `compress`/`restore` + escape `[[CTX:ESC]]`, tất định | `test_context_compression.py` (round-trip, 2 lần) |
| AC-4 | placeholder islands + `verify` đếm/round-trip; transform thuần trên text đã mask | `test_compression_zero_leak.py` (5 placeholder, leak-scan) |
| AC-5 | bắt `Exception` + `verify` false ⇒ fallback, `event="compression.failed"`, charge baseline | `test_context_compression.py` (compressor lỗi/verify false) |
| AC-6 | thứ tự mask → compress → charge/budget/`_ext_before_step` → adapter; `prompt_chars` pre-compression | `test_context_compression.py` (order, budget pass sau nén, M-017 unchanged) |
| AC-7 | `CONTEXT_COMPRESSION_SETTING_KEYS` + `SHIPPED_SETTING_KEYS`; registry enum 422 | `test_context_compression.py`; regression `test_settings_api`/`test_settings_registry`/`test_settings_ui_theme` |

## Risks & open decisions
- **R1 chất lượng LLM:** marker là tham chiếu offset; model thấy nội dung lặp một lần — rủi ro nếu câu trả lời cần phần lặp; theo dõi ở QA wave 2/campaign thật; lật bằng transform khác sau `compress`/`restore` (owner: engineering-solution-designer + product owner).
- **R2 fixture QA chưa có khi viết plan** (QA wave 1 chạy song song, sở hữu 2 file oracle): nếu vùng lặp <24 ký tự hoặc không byte-đúng ⇒ hạ `MIN_MATCH` (vẫn lossless), đo lại NFR-1 (owner: backend developer).
- **R3 latency:** spec không đặt số ms cho 40k–100k ký tự; đo ở QA wave 2; owner business-analyst chốt target (đề xuất <100 ms cho 40k ký tự).
- **R4 tên gọi:** QA wave 1 không đọc plan; tên chọn khớp key (`app.agents.context_compression`, `compress`/`restore`, `runtime.compression_traces` + alias) — nếu oracle dùng tên khác thì hoà giải bằng alias ở phía dev, không sửa oracle (owner: backend developer + QA wave 1).
- **R5 ADR/out-of-scope:** ADR-018/019 chưa có file (owner P7.0/P7.2); ADR-020 đã ghi ở plan này; F-081 vẫn `proposed`, không design/code trong P7.1 (owner PM/BA).
