---
id: AM-c19f4711309fc2fd
kind: gotcha
topic: m-011-feature-status-needs-state-tool
tags: []
importance: 0.8
agent: 
created: 2026-12-10T02:39:10.622Z
updated: 2026-12-10T02:39:10.622Z
---

Trong workspace này seat trả lời không có tool ai-kit-state-update và shell bị chặn `ai-kit sdlc state` (identity gate): mọi thay đổi `docs/modules/<M>/_state.md` phải do seat giữ state tool làm. Hệ quả thực tế: M-011 vẫn `in_development` sau khi đã released vì F-036..F-040 chưa từng được ghi validation — cần chạy `sdlc_state_done`/`ai-kit-state-update op=progress` cho từng feature, không thể vá bằng sửa tay hay chạy gate.
