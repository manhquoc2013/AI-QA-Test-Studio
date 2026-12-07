---
id: AM-b4c1afb8369f1c1b
kind: gotcha
topic: projection-vs-released-gate
tags: []
importance: 0.75
agent: 
created: 2026-12-07T12:20:06.265Z
updated: 2026-12-07T12:20:06.265Z
---

Projection `status: verified` KHÔNG có nghĩa module đã release: gate `sdlc_claim` đọc `docs/modules/<M>/_state.md` và chỉ mở khi có `released: true`; projection có thể lag cùng timestamp với _state.md chưa-release (M-002 verified từ 10:24Z nhưng claim M-003 vẫn bị MCP_E_INVALID_INPUT 'unmet dependencies' lúc 12:2xZ). Trước khi báo 'release đã xong', kiểm tra cả `_state.md` (`^released`) lẫn `ai-kit query --preset module-snapshot`.
