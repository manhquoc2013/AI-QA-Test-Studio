---
id: F-034
name: Flow Graph
slug: flow-graph
module-id: M-010
status: proposed
classification: local
priority: medium
created: 2026-12-08T12:05:08Z
last-updated: 2026-12-09T03:23:09Z
locked-fields: []
version: 1
consumed_by_modules: []
source-paths:
  - services/agent-orchestrator/app/explorer/flow_graph.py
  - services/agent-orchestrator/tests/test/test_explorer_flow_graph.py
  - services/agent-orchestrator/tests/explorer/test_flow_graph_samples.py
---
# Feature: Flow Graph

## Description

`app/explorer/flow_graph.py` dựng đồ thị luồng từ inventory (F-031) và element model (F-032): node là trang, edge là bộ ba `(from_page, trigger_element, to_url)` với `to_page_id` resolve được về một trang trong inventory. Bất biến của tính năng là truy vết: mỗi edge phải trỏ về đúng element sinh ra nó (`trigger_element_id`) và đúng URL đích — edge không truy vết được bị loại và ghi lý do vào `orphan_edges` thay vì lặng lẽ bỏ. Đồ thị phát hiện chu trình điều hướng (A→B→A) và trả danh sách chu trình thay vì treo, đồng thời xếp hạng entry theo số inbound + `entry_url` với thứ tự tất định. Edge trỏ ra ngoài phạm vi crawl giữ `to_page_id = NULL` và `external = true`, không sinh node giả.

## Business Intent

Flow graph là thứ M-011 dùng để chọn luồng cần phủ: thiếu truy vết về element thì test sinh ra không bấm được đúng chỗ, và một chu trình không bị phát hiện sẽ làm coverage matrix lặp vô hạn. Xếp hạng entry cho biết luồng nào quan trọng nhất để ưu tiên sinh test trước.

## Flow Summary

Main: `inventory + element_models` → với mỗi trang, mỗi phần tử điều hướng được (`link`, `button` submit) → resolve `to_url` về `to_page_id` trong inventory → tạo node/edge → phát hiện chu trình (DFS màu trắng/xám/đen, ghi đường đi) → tính inbound count → xếp hạng entry (điểm = inbound, hoà thì URL alphabet; `entry_url` luôn hạng 1). Alternate: `to_url` không có trong inventory → edge `external=true`, `to_page_id=NULL`, không tạo node. Error: element không có `page_id` hợp lệ hoặc URL đích rỗng → edge vào `orphan_edges` kèm lý do, không làm hỏng đồ thị.

## Acceptance Criteria

- AC-1 (Must): Given inventory + element model của fixture site, when dựng flow graph, then mỗi edge có `trigger_element_id` trỏ tới một element tồn tại và `to_url` không rỗng; số edge mồ côi bằng 0 và mọi edge bị loại đều có lý do trong `orphan_edges`. Nguồn: plan §2 P1 F-034 "Mỗi edge truy vết được về element + URL đích".
- AC-2 (Must): Given fixture có vòng điều hướng A→B→A, when dựng đồ thị, then chu trình được báo trong `cycles[]` với đường đi đầy đủ, lời gọi kết thúc bình thường (không treo, không đệ quy vô hạn). Nguồn: "phát hiện chu trình".
- AC-3 (Must): Given đồ thị có nhiều trang vào, when xếp hạng entry, then `entry_url` đứng hạng 1, các trang còn lại xếp theo inbound giảm dần và hoà điểm xếp theo URL alphabet — chạy hai lần cho cùng thứ hạng. Nguồn: "xếp hạng entry" [derived: quy tắc hoà do BA đặt để bảo đảm tất định].
- AC-4 (Must): Given 3 luồng mẫu (đăng nhập, tìm kiếm, thanh toán), when dựng đồ thị, then tập edge của mỗi luồng khớp đúng tập edge kỳ vọng khai báo trong fixture. Nguồn: cổng "test 3 luồng mẫu".
- AC-5 (Must): Given một link trỏ ra ngoài phạm vi crawl hoặc tới URL 404, when dựng đồ thị, then edge tồn tại với `to_page_id = NULL` và `external = true`, và không có node giả nào được tạo. Nguồn: [derived: `flow_edges.to_page_id` cho phép NULL trong DDL migration 2].

## In Scope

- `app/explorer/flow_graph.py`: node/edge, truy vết element + URL đích, phát hiện chu trình, xếp hạng entry, `orphan_edges`.
- 3 fixture luồng mẫu dùng làm cổng.

## Out of Scope

- Sinh scenario/case từ flow — M-011 (F-037).
- Đo coverage theo flow — M-011 (F-036).
- Luồng cần đăng nhập/captcha ngoài session "record once" — open decision OD-1.
- Trọng số entry theo heuristic nghiệp vụ (chỉ inbound + alphabet).

## Roles + Permissions

| Role | Level | Notes |
|---|---|---|
| F-031 inventory / F-032 element model | provider | Cấp node và trigger element |
| F-034 flow graph | producer | Xuất `flows`, `flow_edges` cho F-035 |
| M-011 (F-036, F-037) | consumer | Dùng edge + entry ranking để sinh coverage/scenario |
| QA/CI | verifier | Chạy cổng 3 luồng mẫu |

## Entities

- `Flow {name, entry_page_id, edges[]}`.
- `FlowEdge {from_page_id, to_page_id|NULL, trigger_element_id, external}`.
- `CyclePath {page_ids[]}`; `OrphanEdge {from_page_id, reason}`; `EntryRank {page_id, score}`.

## Business Rules

| ID | Rule | Applies-to | Source |
|---|---|---|---|
| F-034-BR-1 | Mỗi edge truy vết được về element sinh ra + URL đích; edge mồ côi bị loại kèm lý do | flow graph | plan §2 P1 F-034 |
| F-034-BR-2 | Chu trình phải được phát hiện và báo, không treo | flow graph | plan §2 P1 F-034 |
| F-034-BR-3 | Xếp hạng entry tất định; `entry_url` luôn hạng 1 | flow graph | plan §2 P1 F-034 [derived: quy tắc hoà] |
| F-034-BR-4 | Edge ra ngoài phạm vi crawl giữ `to_page_id = NULL` + `external = true`, không tạo node giả | flow graph | DDL migration 2 (`to_page_id` nullable) |

## Testing Strategy

Cổng: `python -m pytest services/agent-orchestrator/tests/explorer/test_flow_graph_samples.py -q` trên 3 luồng mẫu + 1 fixture có chu trình. Negative control: xoá `trigger_element_id` của một edge → AC-1 fail; fixture vòng A→B→A → AC-2 fail nếu không báo chu trình; đảo thứ tự chèn node → AC-3 fail nếu thứ hạng đổi. 0 `pytest.skip`: fixture tĩnh, không có lý do skip. Đề xuất của BA; QA wave 1 chốt.
