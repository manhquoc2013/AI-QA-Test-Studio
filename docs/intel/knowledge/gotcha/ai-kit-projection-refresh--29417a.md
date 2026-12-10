---
id: AM-29417a6f4d76b914
kind: gotcha
topic: ai-kit-projection-refresh
tags: []
importance: 0.8
agent: 
created: 2026-12-10T02:39:10.387Z
updated: 2026-12-10T02:39:10.387Z
---

Đồng bộ projection ai-kit: chỉ `ai-kit sdlc query --fresh` thật sự rebuild (.ai-kit/intel.db, gitignored) và cập nhật lại modules.status/features từ docs; `projection-watch --once` trả {"ok":true} nhưng không đổi gì, `sdlc nightly` chết với nightly:unhandled:internal. Module status = hợp của feature status: module chỉ `verified` khi mọi feature của nó verified, và feature status KHÔNG đổi bằng cách chạy `sdlc gate` (gate chỉ ghi _evidence.json).
