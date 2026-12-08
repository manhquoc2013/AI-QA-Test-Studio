# Test-Manager Assessment — M-002 Core Storage UAT (scope key: m002-core-storage-uat)

Routing record: `docs/intel/_intake/LANE-1796639321695-c679.json` (lane: test-studio, dispatch_target: test-manager).
Brief: author the Test Studio collection map for M-002 (F-005/F-006/F-007) and seed UAT cases so the release gate can unlock. Authoring only — no campaign run.

## Risk strategy (impact × likelihood → tier)

| Feature | Impact | Likelihood | Tier | Reason |
|---|---|---|---|---|
| F-005 single-writer queue | High — lost update/data corruption at the storage layer every later stage writes through | Medium — new concurrency code, green at technical seams, UAT not yet stamped | Critical (J1), Major (J2) | Data integrity under concurrency; FTS5-off-write-path is a spec invariant (BR-3) |
| F-006 SQLite WAL+FTS5 schema | High — foundation for all persistence; schema defect breaks everything downstream | Medium-low — delivered and verified at technical seams | Critical (J1), Major (J2), Normal (J3) | PRAGMA/DDL contracts are the invariant set of §4.1 |
| F-007 repository/SOP models | High — GĐ1 exit criterion (valid artifact tree in SQLite) hangs on it | Medium — validation logic new | Critical (J1), Major (J2, J3) | Save/load fidelity + validation rejection are the acceptance heart |

## Suite state (canonical medium)

- Suite: `docs/intel/_tests/suite.json`, title "AI-QA Test Studio — Test Suite", revision **1**, ready: true.
- 8 UAT cases authored via the `test` tool (op:write), authored_session ses_7495e593b05e9790094f95aeae9736ede011275099138a93435afc6479b959ca:
  - F-005: `M002-F005-UAT-J1` (Critical), `M002-F005-UAT-J2` (Major)
  - F-006: `M002-F006-UAT-J1` (Critical), `M002-F006-UAT-J2` (Major), `M002-F006-UAT-J3` (Normal)
  - F-007: `M002-F007-UAT-J1` (Critical), `M002-F007-UAT-J2` (Major), `M002-F007-UAT-J3` (Major)
- Every case: Given/When/Then steps, verbatim AC Then-clauses as case-level expected with checkpoint_no, typed `source` (kind: document → 09-uat-journeys.md §journey + feature brief ACs), `oracle_confidence: spec`, `test_type: uat`, feature_id bound, `ci:` label claiming its coverage item.
- Coverage axes: items **8/8 claimed, open: 0, orphan ci: 0**; per feature F-005×2 / F-006×3 / F-007×3; negative/failure-path coverage present in every feature (F-005-J2 forced-failure, F-006-J2 orphan/FK, F-007-J2 invalid payloads) — high-tier features carry their negative and boundary cases.
- UAT prose Vietnamese with diacritics; identifiers, paths, payloads and verbatim oracle quotes kept as-is.
- No execution: authoring-only lane per brief. `docs/intel/_tests/_exports/suite.xlsx` exported as local backup.

## Seed gate: attempted, refused — exact machine evidence

`ai-kit-uat-seed` (module=M-002), both `dry_run: true` and the real run, returned:

```json
{"ok":false,"error":{"code":"MCP_E_NOT_FOUND","message":"No seedable acceptance map for M-002: docs/modules/M-002-core-storage/qa/acceptance-map.json binds each AC to its technical test but carries no Given/When/Then steps, and no test/acceptance/<module-slug>/acceptance-map.json collection map exists.","details":{"module":"M-002","stage_map":"docs/modules/M-002-core-storage/qa/acceptance-map.json","map":null},"fix_hint":"Hand the module scope to test-manager: its case designer (test-author) authors the Test Studio cases from the frozen acceptance criteria in the module's feature briefs. Seed from a collection map only when one exists.","help_command":"ai-kit sdlc uat-seed --help","error_fingerprint":"uat-seed:MCP_E_NOT_FOUND:impl"}}
```

Precondition: the ATDD collection map `test/acceptance/<module-slug>/acceptance-map.json` must exist as input, carrying Given/When/Then per case. No module in this workspace has ever had one (glob `**/test/acceptance/*/acceptance-map.json` → none).

## Why the collection map cannot be authored from this seat (machine-verified, three routes)

1. **Direct write** (`write` → `test/acceptance/core-storage/acceptance-map.json`): DENIED by seat permission — `Acting seat: test-manager`; permitted edit patterns are `docs/intel/_work/test-manager/*.md` and the session scratch dir; effective denying pattern `*`.
2. **`write_artifact`** (SDLC canonical-artifact writer): `Unknown SDLC stage 'test-author'` — known stages are only engineering-* pipeline stages; none targets `test/acceptance/`.
3. **Dispatched `test-author` child** (`task` output_artifact = the map): REFUSED by the engine — `@test-author is NOT permitted to write test/acceptance/core-storage/acceptance-map.json — it has NO file-write grant for a deliverable (only its direct-assignment report folder: docs/intel/_work/test-author/*.md). Its deliverables are authored through the test tool... no seat may exist for that path.`
4. General-author dispatch shape (`general_fallback` without subagent_type/suite): not admitted ("Dispatching needs ... either subagent_type or the nested suite object"); no general capability exists in the catalogue.

Also checked and excluded: `test` op:export writes only `docs/intel/_tests/_exports/suite.xlsx` (verified); `ai-kit` wrapper verbs are query/resolve/describe only; no shell/browser/computer in this session to run `ai-kit sdlc uat-seed --help`; `feature-uat-status` preset shows `total_uat_cases: 0` for F-005 — the SDLC projection does not read the Studio suite directly, so the seed is genuinely required.

## Recovery options (for the parent)

1. Grant the test-manager (or test-author) seat a write pattern for `test/acceptance/<module-slug>/acceptance-map.json`; the complete map content is drafted below — write it and re-run `ai-kit-uat-seed --module M-002`.
2. Route the file write to the engineering-qa-engineer lane if its acceptance-write grant covers `test/acceptance/` (its module qa/ grant does not).
3. Extend `ai-kit uat-seed` to derive the collection map from the authored Test Studio suite (`docs/intel/_tests/suite.json`) when `test/acceptance/<module-slug>/acceptance-map.json` is absent.
4. Resolve the exact gate path/schema by running `ai-kit sdlc uat-seed --help` (any seat with bash).

## Drafted collection map (final content; write verbatim to `test/acceptance/core-storage/acceptance-map.json`)

```json
{
  "module_id": "M-002",
  "module_slug": "core-storage",
  "cases": [
    {
      "id": "M002-F005-UAT-J1",
      "feature_id": "F-005",
      "title": "F-005-J1 — Concurrent writers serialize; reads stay correct under load (AC-1, AC-4)",
      "priority": "Critical",
      "ac_ids": ["AC-1", "AC-4"],
      "preconditions": "Môi trường Python của services/agent-orchestrator có app/storage/db.py, app/repository/queue.py, app/repository/repository.py; một file SQLite mới sẵn sàng. Ca ở seam Python/SQLite — chưa có surface HTTP/browser (09-uat-journeys.md).",
      "given": "Mở kết nối database bằng storage.open_connection (WAL, busy_timeout = 5000) và chạy initialize_schema (db.py:74-94). Dựng một Repository trên kết nối đó với một SingleWriterQueue dùng chung (repository.py:87-91).",
      "when": [
        "Từ hai luồng caller gửi các ghi song song — save_artifact (batch 15 case) và update_case_run_state — lặp nhiều vòng.",
        "Trong khi các ghi chạy, một luồng đọc thực thi load_tree / search_chunks trên cùng database.",
        "(failure path) Ép một thao tác ném lỗi giữa chừng khi ghi rồi kiểm tra hàng đợi vẫn phục vụ; sau đó gọi close() và gửi submit()."
      ],
      "then": [
        "AC-1 Then (verbatim): the single-writer queue serializes them and both writes are committed with no lost update and a consistent database. Machine check: mọi write đã gửi trả về kết quả không có exception; tổng số dòng cuối cùng bằng tổng mọi lần ghi (không lost update); PRAGMA integrity_check trả về ok.",
        "AC-4 Then (verbatim): the read returns correct results and the write commits; any lock wait respects busy_timeout = 5000. Machine check: kết quả đọc đúng trong khi các write commit; không có SQLITE_BUSY wait vượt quá 5000 ms.",
        "Failure path: exception của thao tác lỗi được ghi vào Future của thao tác đó; các write đã commit trước đó còn nguyên; worker vẫn phục vụ (queue.py:62-63). Sau close(), submit() ném QueueClosed (queue.py:40-41)."
      ]
    },
    {
      "id": "M002-F005-UAT-J2",
      "feature_id": "F-005",
      "title": "F-005-J2 — Batch persistence keeps flowing; FTS5 maintenance stays off the write path (AC-2, AC-3, AC-5)",
      "priority": "Major",
      "ac_ids": ["AC-2", "AC-3", "AC-5"],
      "preconditions": "Kết nối đã khởi tạo schema và Repository qua SingleWriterQueue như F-005-J1; quyền chạy fts.rebuild_fts trên một kết nối bảo trì riêng.",
      "given": "Kết nối đã mở với schema khởi tạo; ghi nhận số dòng test_cases hiện tại.",
      "when": [
        "Validate và ghi batch #1 gồm 15–25 case qua Repository.save_artifact.",
        "Ghi batch #2 liên tiếp (15–25 case) trên cùng kết nối.",
        "Ghi lại mọi câu SQL mà đường ghi phát ra (trace kết nối) trong khi cả hai batch chạy.",
        "Chạy FTS5 rebuild tường minh qua fts.rebuild_fts trên một kết nối bảo trì riêng — không qua hàng đợi.",
        "Ép rebuild thất bại hoặc bị ngắt, rồi gửi batch #3."
      ],
      "then": [
        "AC-2 Then (verbatim): the path issues no FTS5 rebuild or optimize statement; rebuild/optimize is reachable only through a separate explicit operation. Machine check: trace đường ghi không chứa FTS5 special insert VALUES('rebuild') / VALUES('optimize'); rebuild/optimize chỉ tới được qua fts.rebuild_fts / fts.optimize_fts trên kết nối riêng của caller (fts.py:11-30).",
        "AC-3 Then (verbatim): all cases of both batches are persisted in SQLite and the second batch does not fail because of the first. Machine check: số dòng test_cases bằng tổng hai batch; SaveSummary counts khớp (repository.py:144-145).",
        "AC-5 Then (verbatim): the batch write still succeeds because rebuild/optimize runs outside the write path. Machine check: batch #3 commit (số dòng tăng), không có exception nổi lên.",
        "Failure path: rebuild bị ngắt chỉ ném lỗi trên kết nối bảo trì; batch write kế tiếp vẫn commit bình thường. Nếu bản thân batch write lỗi giữa transaction, toàn bộ batch rollback, không còn gì dở dang (repository.py:140-142) và các batch trước còn nguyên."
      ]
    },
    {
      "id": "M002-F006-UAT-J1",
      "feature_id": "F-006",
      "title": "F-006-J1 — Startup initializes the §4.1 schema idempotently under the §4.1 PRAGMAs (AC-6, AC-7, AC-9, AC-12)",
      "priority": "Critical",
      "ac_ids": ["AC-6", "AC-7", "AC-9", "AC-12"],
      "preconditions": "Một file SQLite mới (fresh_file) chưa có schema; storage layer khả dụng tại services/agent-orchestrator/app/storage/db.py.",
      "given": "Một file SQLite mới chưa có schema.",
      "when": [
        "Chạy storage.open_connection(fresh_file) rồi initialize_schema.",
        "Chạy initialize_schema lần nữa trên cùng file (replay khởi động).",
        "Kiểm tra các giá trị PRAGMA của kết nối.",
        "Liệt kê bảng và index trong sqlite_master; insert các dòng bỏ qua cột có default rồi đọc lại."
      ],
      "then": [
        "AC-6 Then (verbatim): exactly the 9 tables of §4.1 exist — projects, source_documents, document_chunks, document_chunks_fts, test_stories, test_scenarios, test_cases, execution_runs, healing_patches — and running initialization again on the same file succeeds without error or duplication. Machine check: sqlite_master chứa đúng 9 tên bảng (db.py:20-71); lần chạy lại initialize_schema không ném lỗi và không nhân đôi bảng nào.",
        "AC-7 Then (verbatim): journal_mode is WAL, synchronous is NORMAL, foreign_keys is ON and busy_timeout is 5000. Machine check: PRAGMA journal_mode == wal, PRAGMA synchronous == 1 (NORMAL), PRAGMA foreign_keys == 1, PRAGMA busy_timeout == 5000 (db.py:11-16).",
        "AC-9 Then (verbatim): idx_cases_scenario, idx_cases_binding, idx_cases_run_status and idx_runs_project exist exactly as declared in §4.1. Machine check: đúng 4 tên index trong sqlite_master (db.py:66-70).",
        "AC-12 Then (verbatim): test_cases.binding_status = 'UNBOUND', review_flag = 'VERIFIED', last_run_status = 'PENDING', projects.target_framework = 'playwright-python' and document_chunks.token_estimate = 0. Machine check: giá trị đọc lại bằng đúng default khai báo (db.py:48-51, 22-24, 31-32).",
        "Failure path: PRAGMA áp dụng lỗi → open_connection đóng kết nối và re-raise (db.py:85-87), không trả về kết nối cấu hình dở; lỗi DDL chặn khởi động; re-initialization dùng IF NOT EXISTS nên replay không thể nhân đôi."
      ]
    },
    {
      "id": "M002-F006-UAT-J2",
      "feature_id": "F-006",
      "title": "F-006-J2 — Foreign keys reject orphans and cascade the project subtree (AC-10, AC-11)",
      "priority": "Major",
      "ac_ids": ["AC-10", "AC-11"],
      "preconditions": "Kết nối mở qua storage.open_connection (foreign_keys=ON), schema đã khởi tạo; một project với documents, chunks, stories → scenarios → cases, một execution_run tham chiếu một case, và một healing_patch.",
      "given": "Kết nối qua storage.open_connection với foreign_keys=ON và schema đã khởi tạo.",
      "when": [
        "Thử INSERT vào test_cases với scenario_id trỏ tới dòng test_scenarios không tồn tại.",
        "Dựng project với documents, chunks, stories → scenarios → cases, một execution_run tham chiếu một case, và một healing_patch.",
        "DELETE dòng project.",
        "DELETE một test_case mà execution_run đang tham chiếu."
      ],
      "then": [
        "AC-10 Then (verbatim): the insert is rejected and no row is written. Machine check: insert ném sqlite3.IntegrityError; số dòng test_cases không đổi.",
        "AC-11 Then (verbatim): its documents, chunks, stories, scenarios, cases, runs and patches are cascade-deleted; and given an execution_run referencing a test_case that is deleted, the run row remains with case_id set to NULL. Machine check: sau khi xoá project, 0 dòng còn lại trong source_documents, document_chunks, test_stories, test_scenarios, test_cases, execution_runs, healing_patches của project đó.",
        "Machine check (AC-11, SET NULL): dòng execution_runs còn tồn tại với case_id IS NULL (db.py:55).",
        "Failure path: kết nối mở ngoài storage.open_connection chạy với foreign_keys OFF → orphan có thể xuất hiện; đây là vi phạm invariant mà storage layer không bao giờ được phát ra, và check trên sẽ bắt được."
      ]
    },
    {
      "id": "M002-F006-UAT-J3",
      "feature_id": "F-006",
      "title": "F-006-J3 — The FTS5 index tokenizes with unicode61 and diacritic folding (AC-8)",
      "priority": "Normal",
      "ac_ids": ["AC-8"],
      "preconditions": "Schema đã khởi tạo; quyền đọc sqlite_master trên database.",
      "given": "Schema đã khởi tạo.",
      "when": [
        "Kiểm tra DDL của document_chunks_fts trong sqlite_master."
      ],
      "then": [
        "AC-8 Then (verbatim): it uses tokenize = 'unicode61 remove_diacritics 2' with chunk_id and project_id as UNINDEXED columns. Machine check: sqlite_master.sql của document_chunks_fts chứa tokenize = 'unicode61 remove_diacritics 2' và chunk_id UNINDEXED, project_id UNINDEXED (db.py:33-35).",
        "Failure path: nếu khai báo tokenizer bị thay đổi (hoặc khoảng trắng quanh tokenize = bị đổi), gấp dấu tiếng Việt sẽ âm thầm biến mất và retrieval AC-17 sẽ hỏng ở hạ nguồn."
      ]
    },
    {
      "id": "M002-F007-UAT-J1",
      "feature_id": "F-007",
      "title": "F-007-J1 — A valid SOP artifact lands as an UNBOUND tree and loads back exactly (AC-13, AC-18)",
      "priority": "Critical",
      "ac_ids": ["AC-13", "AC-18"],
      "preconditions": "Project đã tồn tại trong SQLite; artifact §4.2 hợp lệ (Story → Scenario → TestCases) sẵn sàng; Repository khởi tạo qua SingleWriterQueue (F-005).",
      "given": "Project đã tồn tại và artifact §4.2 hợp lệ (Story → Scenario → TestCases).",
      "when": [
        "Parse §4.2 SopArtifact bằng các Pydantic model.",
        "Gọi Repository.save_artifact(artifact) lên project đó.",
        "Gọi Repository.load_tree(project_id)."
      ],
      "then": [
        "AC-13 Then (verbatim): test_stories, test_scenarios and test_cases rows are created with correct parent-child links and every new case persisted with binding_status = 'UNBOUND'. Machine check: SaveSummary counts bằng số node của artifact (repository.py:144-145); FK mỗi con khớp id cha; mọi case lưu trữ đều binding_status = 'UNBOUND' kể cả khi payload khai báo khác — đường ghi ép nó (repository.py:126-127, 132).",
        "AC-18 Then (verbatim): the hierarchy is reconstructed exactly — stories contain their scenarios, scenarios contain their cases — with no lost or re-parented nodes. Machine check: output load_tree bằng đúng cấu trúc cây đã lưu — cùng stories, cùng membership scenario, cùng membership case, không node nào bị đổi cha (repository.py:185-213).",
        "Failure path: đối số không phải SopArtifact ném TypeError trước khi chạy gì (repository.py:97-98); exception giữa cây rollback toàn bộ batch, không còn gì dở dang (repository.py:140-142)."
      ]
    },
    {
      "id": "M002-F007-UAT-J2",
      "feature_id": "F-007",
      "title": "F-007-J2 — Invalid cases are rejected by validation, nothing is written (AC-14, AC-19)",
      "priority": "Major",
      "ac_ids": ["AC-14", "AC-19"],
      "preconditions": "Kết nối đã khởi tạo schema; số dòng test_cases hiện tại đã ghi nhận trước khi thử.",
      "given": "Kết nối đã khởi tạo; ghi nhận số dòng test_cases hiện tại.",
      "when": [
        "Parse một TestCase thiếu trường steps (trường bắt buộc §3).",
        "Parse một TestCase có test_type ngoài danh sách đóng của §3 (ví dụ \"exploratory\").",
        "Parse các case có binding_status / review_flag ngoài literal cho phép, và một case hợp lệ bỏ qua cả hai flag."
      ],
      "then": [
        "AC-14 Then (verbatim): validation fails and no row is written to SQLite. Machine check: Pydantic ném ValidationError (steps là trường bắt buộc — sop_models.py:44; test_type là Literal đóng — sop_models.py:36-38); số dòng test_cases trong SQLite không đổi sau các lần từ chối.",
        "AC-19 Then (verbatim): binding_status accepts only 'UNBOUND' or 'BOUND' and defaults to 'UNBOUND', and review_flag accepts only 'VERIFIED' or 'ASSUMPTION_NEEDS_REVIEW'. Machine check: chỉ 'UNBOUND'/'BOUND' parse được cho binding_status (default 'UNBOUND'); chỉ 'VERIFIED'/'ASSUMPTION_NEEDS_REVIEW' parse được cho review_flag (default 'VERIFIED') (sop_models.py:14-15, 40-41).",
        "Failure path: nếu caller bypass Pydantic bằng raw dict, guard TypeError của repository là biên thứ hai chặn ghi (repository.py:97-98)."
      ]
    },
    {
      "id": "M002-F007-UAT-J3",
      "feature_id": "F-007",
      "title": "F-007-J3 — Roundtrip preserves fields; review flags and diacritic-insensitive search persist (AC-15, AC-16, AC-17)",
      "priority": "Major",
      "ac_ids": ["AC-15", "AC-16", "AC-17"],
      "preconditions": "Artifact ví dụ §4.2 sẵn sàng; một document có nội dung mang dấu tiếng Việt để index.",
      "given": "Artifact ví dụ §4.2 và document có nội dung mang dấu tiếng Việt.",
      "when": [
        "Roundtrip artifact ví dụ §4.2: parse vào model, model_dump(mode=\"json\") trở lại JSON.",
        "Lưu một case sinh từ chat đầu vào mơ hồ với review_flag = 'ASSUMPTION_NEEDS_REVIEW' và một case khớp yêu cầu tường minh với 'VERIFIED'.",
        "add_document_chunks cho document chứa dấu tiếng Việt, rồi search_chunks(project_id, <từ không dấu>)."
      ],
      "then": [
        "AC-15 Then (verbatim): all fields — preconditions, test_data, steps (step_no/action/input_data/expected_result), postconditions and automation_ref — are preserved unchanged. Machine check: JSON roundtrip bằng đầu vào từng trường một, gồm cả steps lồng nhau và automation_ref (sop_models.py:18-47).",
        "AC-16 Then (verbatim): review_flag = 'ASSUMPTION_NEEDS_REVIEW' is persisted; and given a case that clearly matches explicit requirements or document content, review_flag = 'VERIFIED'. Machine check: review_flag của dòng đã lưu bằng đúng flag khai báo (đường ghi chuyển thẳng nó — repository.py:133-135).",
        "AC-17 Then (verbatim): the matching chunks are returned with rank, and a query term without diacritics matches indexed content containing the diacritic form of the same word. Machine check: search_chunks trả về các dòng mang rank (bm25) xếp tăng dần, và từ truy vấn không dấu khớp nội dung có dấu (repository.py:219-229).",
        "Failure path: nếu review flag bị rơi, các case ASSUMPTION_NEEDS_REVIEW sẽ âm thầm vào luồng VERIFIED và bỏ qua hàng chờ human review; nếu rank thiếu hoặc không được sắp, retrieval sẽ đưa chunk không liên quan cho TestArchitect (§3)."
      ]
    }
  ]
}
```

## Progress

- [x] Intake: routing record, journeys, acceptance map, feature briefs, suite state
- [x] Author suite via test op:write — 8 UAT cases + coverage items (revision 1)
- [x] Seed uat_cases via ai-kit-uat-seed — ATTEMPTED (dry-run + real), refused MCP_E_NOT_FOUND (map precondition)
- [x] Collection-map write routes — exhausted: seat write denied, write_artifact unknown stage, test-author dispatch refused, general dispatch unsupported
- [x] Snapshot persisted (this file); verdict emitted
