# Báo cáo kiểm thử QA — Wave 2 (verification)

- **Module:** M-006 Browser Self-Healing
- **Stage:** engineering-qa-engineer-wave-2
- **Revision:** 864cc5432bef2d4a35ab5dc930360b67d4af1629 (HEAD tại thời điểm chạy, khớp validation revision)
- **Phạm vi:** verification only — không sửa code/test; ngoại lệ duy nhất: gỡ `due_stage` trong `qa/acceptance-map.json`.

## 1. Kết quả 4 cổng (chạy thật, receipt từng lệnh)

| Cổng | Lệnh (workdir) | Exit | Receipt | Dòng cuối (nguyên văn) |
|---|---|---|---|---|
| G1 | `pytest tests/test_a11y_snapshot.py tests/test_pom_codegen.py tests/test_self_healing.py tests/test_evidence_store.py -q` (services/agent-orchestrator) | 0 | run_call_00_X40txc4Um6eeOPOVS0ad7284 | `40 passed in 0.23s` |
| G2 | `pytest tests/test_browser_coder.py tests/test_healing_patch_persistence.py -q` (services/agent-orchestrator) | 0 | run_call_00_u1S8jVRo26LBJPgqqh7A8529 | `24 passed, 1 warning in 1.91s` |
| G3 | `pytest tests/test_secret_masker.py tests/test/test_storage.py tests/test_ingestion.py tests/test/test_sop_models.py -q` (services/agent-orchestrator) | 0 | run_call_02_11ymOgfdWc9Q2V4sn4Te1741 | `103 passed in 0.87s` |
| G4 | `python scripts/check_layers.py` (repo root) | 0 | build (exit 0, 511ms) | `check_layers: OK — 32 file(s) scanned, imports clean` |

Ghi chú:
- G2: lượt chạy đầu bị runner reuse receipt của session developer (17 phút trước, cùng nội dung tệp — không có write nào kể từ đó). Đã chạy lại với `fresh` để stage này có receipt riêng, kết quả y hệt (24 passed). Warning duy nhất là `PytestCollectionWarning` về `class TestCase(BaseModel)` trong `app/schemas/sop_models.py` (có `__init__` nên pytest không collect) — vô hại, chỉ giải thích chữ "1 warning" ở dòng cuối.
- G4: ký tự `—` hiển thị lệch encoding trong console cmd.exe win32, nội dung thật là "check_layers: OK — 32 file(s) scanned, imports clean".
- Kết quả khớp đúng kỳ vọng success criteria: G1 40 passed, G2 24 passed, G3 103 passed, G4 OK.

## 2. Probe riêng cho 4 entry mang due_stage

Chạy thật từng test đúng node-id của 4 entry trước khi gỡ cờ:

```
pytest tests/test_browser_coder.py::test_bind_maps_matching_elements_to_BOUND \
  tests/test_browser_coder.py::test_automation_ref_has_framework_page_object_and_test_file \
  tests/test_pom_codegen.py::test_test_file_compiles_and_skips_unbound \
  tests/test_self_healing.py::test_persist_tier_emits_pending_patch_with_unified_diff -q
```

- Exit 0 — dòng cuối: `4 passed in 0.28s` (receipt run_call_01_AaIASQpcSRWhT7zJtSzE5734)
- AC-8 (`test_bind_maps_matching_elements_to_BOUND`) và AC-9 (`test_automation_ref_has_framework_page_object_and_test_file`): due_stage cũ `engineering-code-reviewer` — stage đã Pass; probe 2/2 thực thi được.
- AC-14 (`test_test_file_compiles_and_skips_unbound` trong test_pom_codegen.py) và AC-21 (`test_persist_tier_emits_pending_patch_with_unified_diff` trong test_self_healing.py): due_stage cũ `engineering-qa-engineer-wave-2` — chính stage này; probe 2/2 thực thi được.

## 3. Đối chiếu acceptance-map.json ↔ đĩa

- **40 entry** (grep `"ac_id"` = 40 trên đĩa; tệp 42 dòng = mở `[` + 40 entry + đóng `]`).
- **File tồn tại:** mọi `file` trong map đều có trên đĩa (glob `services/agent-orchestrator/tests/**/*.py`, 17 tệp .py).
- **test_name khớp:** so khớp từng entry với 119 `def test_*` grep được trên đĩa — 40/40 khớp (có 10 def trong các tệp G1–G3 không nằm trong map; map chỉ cần phủ entry của nó).
- **Gỡ due_stage:** đã xóa `,"due_stage":"..."` khỏi đúng 4 entry AC-8, AC-9, AC-14, AC-21 sau khi probe xác nhận thực thi. `git diff` xác nhận chỉ 4 dòng đổi, các entry khác nguyên vẹn. grep `due_stage` trong `acceptance-map.json` = 0 khớp (6 khớp còn lại của thư mục qa nằm trong `07-qa-report-w1.md` cũ, không thuộc map).
- `ai-kit verify` (structure / cross_references / legacy_residue): ✅ OK, 0 finding.
- Ranh giới tôn trọng: không sửa test/code, không đụng `apps/**`, `crates/**`, `docs/intel/**`; thay đổi duy nhất là `qa/acceptance-map.json` (được phép theo brief).

## 4. Kết luận acceptance

- Cả 4 cổng exit 0 với receipt do chính stage này chạy, dòng cuối khớp kỳ vọng.
- acceptance-map: 40 entry, 0 `due_stage` còn treo, mọi entry trỏ tệp tồn tại và test_name khớp đĩa.
- **Kết luận: PASS — module M-006 đạt acceptance cho wave 2.**
