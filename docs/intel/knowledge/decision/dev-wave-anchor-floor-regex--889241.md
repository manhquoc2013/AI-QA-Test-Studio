---
id: AM-8892411e8c5a2d0c
kind: decision
topic: dev-wave-anchor-floor-regex
tags: []
importance: 0.9
agent: 
created: 2026-12-07T04:52:08.924Z
updated: 2026-12-07T04:52:08.924Z
---

dev_wave_anchor_floor classifies source-paths entries by the regex /(\.test\.|\.spec\.)[cm]?[jt]sx?$|(^|[\/])test[\/]/: only JS/TS-family *.test.*/*.spec.* basenames or a SINGULAR test/ directory segment count as test files. tests/ (plural), test_*.py, *_test.rs classify as source — cargo and pytest conventions never anchor. Declare one singular test/ path per feature in source-paths before recording a developer-wave Pass.
