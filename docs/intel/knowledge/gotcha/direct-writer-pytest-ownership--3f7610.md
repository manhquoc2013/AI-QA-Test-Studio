---
id: AM-3f76108f5a731906
kind: gotcha
topic: direct-writer-pytest-ownership
tags: []
importance: 0.7
agent: 
created: 2026-12-17T03:51:39.871Z
updated: 2026-12-17T03:51:39.871Z
---

Direct-suite backend/frontend writer seats cannot run repo pytest test files themselves (test commands are owned by the test seat), so a writer settle that declares a pytest command fails with 'declared verification was not run' even when the source edits landed; the owner must run the pytest files with test_runner/bash and verify the edits directly.
