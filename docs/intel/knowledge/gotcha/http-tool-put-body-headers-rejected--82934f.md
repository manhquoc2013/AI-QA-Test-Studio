---
id: AM-82934f5363bb0462
kind: gotcha
topic: http-tool-put-body-headers-rejected
tags: []
importance: 0.8
agent: 
created: 2026-12-12T08:07:04.480Z
updated: 2026-12-12T08:07:06.246Z
---

Never send `http` PUT/PATCH with both `body` and `headers`: it is rejected before execution with InvalidInput 'Expected array | undefined' at [headers], and retrying just opens the circuit breaker. Evidence: GET with the identical headers shape succeeds (input-repair coerces the string to an array); with `body` present the repair does not fire. Four variants incl. schema reload via tool_search all failed identically. Route bearer-protected writes to a dispatcher that can issue them.
