---
id: AM-410052dd06531b3c
kind: gotcha
topic: ai-qa-test-studio/seat-write-boundary
tags: []
importance: 0.8
agent: 
created: 2026-11-30T04:30:46.732Z
updated: 2026-11-30T04:30:46.732Z
---

AI-QA-Test-Studio: per-seat write boundary mặc định của engineering-backend-developer/frontend-developer chỉ là docs/** (docs/modules/**/dev/**, docs/intel/_work/...). Muốn pipeline ghi được mã sản phẩm phải thêm override agents.<seat>.permissions (edit allow cho services/**, apps/**, crates/**, scripts/**), và override này có APPLY MODE = dispose-instance — chỉ có hiệu lực sau khi dispose/reopen instance. Suite-dispatch cho software.backend có triage_ref bị route về pmo-software-project-manager, nên muốn dev child chạy thì đi qua manager, không dispatch thẳng seat dev.
