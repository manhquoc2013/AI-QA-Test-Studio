---
module-id: M-019
module-name: Skill Packages
stage: business-analyst
status: accepted-pending
generated-at: 2026-12-11T00:00:00Z
depends-on: [M-015, M-014, M-018]
features: [F-067, F-068, F-069]
sources: [module-brief.md §Purpose, TRI-1796972100667-a371, MODULE_PLAN.md §1.2, ADR-010, M-014 F-049]
---

# Lean Spec — M-019 Skill Packages

## Scope và non-goals

**Trong phạm vi:** cài skill package từ thư mục/`.zip` có biên kiểm đường dẫn–kích thước–checksum và rollback (F-067); quản trị nguồn hiệu lực/shadowed, upgrade có diff, pin, uninstall (F-068); cổng chọn skill lúc chạy `when` → `requires.mcp` → `token_budget` kèm lý do loại (F-069). Nguồn: "import dir/zip có chống zip-slip/symlink, size cap, checksum và rollback; hiển thị nguồn hiệu lực/shadowed, upgrade có diff và pin; chỉ chọn skill khi điều kiện when/requires.mcp/token_budget thoả, kèm lý do khi không chọn" — `module-brief.md` §Purpose.
**Non-goals:** marketplace/cài qua mạng, ký số plugin, vòng đời MCP server (M-018), suy luận `intent` (M-017), đa phiên bản song song của một `skill_id`, schema migration.
**Biên cốt lõi:** M-019 **mở rộng** seam đã ship của M-014 F-049 (`app/extensions/loader.py` ba cấp + `app/extensions/skills/registry.py` cổng MCP/ngân sách), không dựng lại resolve hay cổng thứ hai. UI chỉ là **nội dung** mục Kỹ năng; shell Configuration Center thuộc M-020 F-072.

## Actors và flows

**Actors:** Operator (writer, local, không auth/RBAC — Q-04); Install/Management service (writer trong `<level>/skills/`); Extension loader F-049 (reader); MCP state M-018 (reader); Agent runtime M-009 (caller của cổng); Audit F-051 (writer); QA (reader).
**Main:** Settings > Kỹ năng → chọn dir/zip + cấp `workspace|project` → chuẩn hoá & containment từng entry → trần entry/byte → parse `SKILL.json` → checksum → staging cùng ổ đĩa → đổi tên nguyên tử → audit `allow` → reload F-049 → danh sách hiện `effective_level` + `shadowed_sources` + `pinned` → upgrade: diff trước, áp dụng sau khi xác nhận. Mỗi bước chạy: gom ứng viên → `when` → `requires.mcp` → `token_budget` → `SelectionOutcome` → cộng `charge` → gọi model → trace bước.
**Alternate:** không khai checksum ⇒ ghi `sha256` tính được; cùng nội dung đã cài ⇒ `already_installed`; skill không khai `when` ⇒ eligible; không ứng viên nào thoả ⇒ bước chạy với `selected=[]`, không lỗi.
**Error:** `path_escape`/`symlink_escape`/`size_exceeded`/`manifest_missing`/`schema_invalid`/`checksum_mismatch`/`duplicate_conflict`/`io_error` ⇒ cây đích không đổi, staging xoá, một audit row `deny`; upgrade/gỡ lỗi giữa đường ⇒ `rolled_back`, `digest` `LoadReport` trước = sau; gỡ `builtin` ⇒ `builtin_read_only`; cổng chọn skill không ném lỗi ra runtime.

## Acceptance index

| Feature | AC (priority) — edge cho ca bất hạnh |
|---|---|
| F-067 Install & Validate | AC-1 (Must); AC-2 (Must — path-traversal/symlink-escape); AC-3 (Must — boundary size cap `>`); AC-4 (Must — integrity/checksum); AC-5 (Must — partial-failure/rollback) |
| F-068 Manage, Scope & Version | AC-6 (Must — precedence ba cấp); AC-7 (Must — preview-trước-khi-ghi); AC-8 (Must — partial-failure/rollback); AC-9 (Must — pin precedence/unpin); AC-10 (Must — uninstall lộ bản cấp dưới + builtin read-only); AC-11 (Must — determinism + rejected-row) |
| F-069 Execution Conditions | AC-12 (Must — when mismatch/match); AC-13 (Must — dependency unavailable, 0 token); AC-14 (Must — boundary `>` hai lớp ngân sách); AC-15 (Must — enumerative reason, unknown id); AC-16 (Must — gate precedence, một lý do); AC-17 (Must — empty-set + trace đọc lại) |

## Business rules và NFR (cross-feature)

| ID | Rule / chất lượng | Ngưỡng đo được | Nguồn |
|---|---|---|---|
| BR-1 | Mọi đường dẫn vào/ra package resolve rồi kiểm containment **theo component**; `..`, tuyệt đối, ổ đĩa khác, symlink/reparse ra ngoài bị từ chối. | 0 escape trên 100% ca traversal. | ADR-010; "chống zip-slip/symlink" |
| BR-2 | Ghi skill là giao dịch: staging cùng ổ đĩa + đổi tên nguyên tử + rollback; không để package nửa vời. | `digest(LoadReport)` trước = sau ở 100% ca lỗi giữa đường. | "rollback" |
| BR-3 | Đúng một audit row (`allow`/`deny`/`upgrade`/`uninstall`/`pin`) cho mỗi thao tác, mang đường dẫn chuẩn hoá + `reason_code` thuộc tập đóng. | Số row = 1 mỗi ca. | F-051; ADR-010 |
| BR-4 | Pin thắng mọi lần nạp và nằm trong settings ladder (`skills.pins`), không phải cấp nạp thứ tư. | 100% ca pin: `version` hiệu lực = pin. | "upgrade có diff và pin"; MODULE_PLAN §1.2 |
| BR-5 | Cổng chọn skill: `when` → `requires.mcp` → `token_budget`, dừng ở lý do đầu, chạy trước lời gọi model. | 0 token, 0 lời gọi model cho skill bị loại; 1 `reason_code`/ứng viên. | "when/requires.mcp/token_budget thoả"; thứ tự cũ đóng băng ở `registry.py` |
| NFR-1 Reliability | Rollback + cài lặp idempotent. | 0 mất dữ liệu ở ca lỗi; cài lặp = `already_installed`. | "rollback" |
| NFR-2 Security/Audit | Không ghi ngoài `<level>/skills/`; `builtin` read-only; một row/tha tác. | 0 byte ngoài đích ở mọi ca bị từ chối; trace đủ `selected[]`/`rejected[]`. | ADR-010; `package_boundary` (triage risk) |
| NFR-3 Performance/Determinism [derived] | Import ≤ 10 MiB/2000 entry ≤ 500 ms (p95); cổng chọn ≤ 5 ms cho 50 skill; cùng input ⇒ cùng bytes. | 10 lần trên máy dev, p95; 2 lần chạy giống nhau từng byte. | `[derived]` — assumption, xem OD-2 |

## Constraints và biên dữ liệu/quyền

- Không thêm migration/bảng: key mới (`skills.install_max_bytes`, `skills.install_max_entries`, `skills.pins`) khai trong `DEFAULT_SETTING_KEYS` của M-015 F-054 (ladder `global < workspace < project`, v6) — MODULE_PLAN §1.2.
- Cấp cài ∈ `{workspace, project}` theo `LEVELS` của F-049; `builtin` là code ship, chỉ đọc; scope settings `global` không có cây extension nên không phải đích cài.
- Hợp đồng F-049 giữ nguyên (tên hằng số/lý do, alias `app.extensions.skill_registry`, `override`/`rejected` của `LoadReport`); M-018 chỉ cấp trạng thái MCP. Ghi trong `app/skills/**` (mới), `app/settings/registry.py`, `app/api/**`, `src/components/skills/**`; không chạm shell settings của F-072.

## Open decisions

| ID | Câu hỏi | Owner |
|---|---|---|
| OD-1 | Ranh giới primitive giữa mục Kỹ năng và F-072 khi F-072 thay primitive chung. | solution designer + M-020 owner |
| OD-2 | Trần mặc định 10 MiB / 2000 entry có đúng ý product (đang dùng làm assumption). | product owner |
| OD-3 | Từ vựng `when` (`intent`/`step`/`tags`) — nguồn giá trị do M-017/M-009 cấp. | solution designer + M-017 owner |
| OD-4 | Pin mặc định ghi ở scope `project` hay `workspace` khi operator không chọn. | solution designer |
| OD-5 | Route cho cài/quản trị (`/skills/install` mới hay mở rộng `/extensions`). | solution designer |
