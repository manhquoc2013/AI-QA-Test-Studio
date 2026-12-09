# ADR-009 — Thứ tự nạp builtin < workspace < project, cùng id thì cấp cao thắng + một audit row

**Status:** Accepted · **Module:** M-014 · **Covers:** AC-F048-1, AC-F048-5, AC-F049-3, AC-F050-5

## Context

AC-F048-1 đòi `ResolvedRuleSet` có đúng một `R-01` (nội dung cấp cao nhất) và **mỗi lần ghi đè
đúng một** bản ghi audit nêu `rule_id`, cấp thắng, cấp bị che. AC-F048-5 đòi hai lần nạp trên
cùng cây cho kết quả byte-identical và **không sinh audit trùng**. Luật này áp cho cả ba kind
(BR-F049-3 skill, BR-F050-4 `server_id`).

## Decision

Khoá phân giải là `(kind, id)`. Ba cấp có rank cố định `builtin=0 < workspace=1 < project=2`.

`loader._resolve()` chạy **một lượt**, duyệt cấp theo rank tăng dần và kind/id đã sort, nên kết
quả không phụ thuộc thứ tự `os.scandir`. Một `Override` được ghi khi một id đã tồn tại ở rank
thấp hơn:

```python
Override(kind, plugin_id, loser_level, winner_level, loser_path, winner_path)
```

Audit row: `event="override"`, `plugin_id=<id>`, `target="<loser_level>:<loser_relpath>"`,
`decision="shadowed_by:<winner_level>"`. Một lần ghi đè = đúng một row (ba cấp cùng id ⇒ hai
row: workspace che builtin, project che workspace).

Chống trùng audit giữa hai lần khởi động (AC-F048-5): `audit.append_once()` bỏ qua khi row
cuối cùng của khoá `(event, level, kind, plugin_id, plugin_version, manifest_sha256,
project_id)` y hệt; nạp lại cùng cây ⇒ 0 row mới, `report_digest` giống nhau.

## Rejected

- **Đăng ký trực tiếp vào registry khi quét** (last-write-wins ngầm) — thứ tự phụ thuộc
  filesystem, phá AC-F048-5 và không sinh được row `override`.
- **Phân giải lại mỗi lần đọc** — mỗi lần resolve lại sinh audit trùng; `EffectiveSet` phải
  bất biến trong một lần nạp.

## Consequences

`LoadReport` (bất biến) là nguồn duy nhất cho rule set, skill registry và danh sách MCP spec;
không nơi nào đọc lại `.qa/extensions/` trong lúc chạy pipeline.

## Method

Layer precedence kiểu Helm values / CSS cascade (rank tường minh, thắng theo cấp) kết hợp
last-writer-wins trong cùng một cấp; sắp xếp tất định trước khi phân giải.
