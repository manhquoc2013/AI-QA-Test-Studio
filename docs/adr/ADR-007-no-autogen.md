# ADR-007 — Bỏ AutoGen, dùng `AgentRuntime` nội bộ cho agent orchestrator

**Status:** Accepted
**Date:** 2026-12-07
**Deciders:** project lead (quyết định Q-02) / ghi nhận bởi M-001 F-002
**Scope:** `services/agent-orchestrator` (Python) — toàn bộ tầng điều phối multi-agent.

## Context

Đặc tả v2.0.0-DETAILED (`docs/MASTER_SPECIFICATION.md`) mô tả orchestrator Python ở hai chỗ không
nhất quán: phần tổng quan và cây monorepo vẫn ghi "Python Multi-Agent Orchestrator (AutoGen +
SOP Artifacts)", trong khi bảng quyết định §13 **Q-02** đã chọn **bỏ AutoGen**. AutoGen trong kho
tham khảo `knowledges/AutoGen/` là framework đã **ARCHIVED** (upstream ngừng phát triển), nên đặt
runtime lên nó đồng nghĩa nhận rủi ro thư viện hết bảo trì, khó debug và khó replay từng bước.
Quy ước dự án (`AGENTS.md`, mục "Không có AutoGen" — **D-02**) đã cấm dùng AutoGen và yêu cầu một
bản ghi quyết định chính thức; tệp này là bản ghi đó.

Ràng buộc kèm theo không được phép nới lỏng: **SecretMasker chạy trước mọi lời gọi LLM**
(zero-leak outbound, KB-006 / ADR-006) và **không copy mã từ `knowledges/`** vào sản phẩm (D-10) —
`knowledges/AutoGen/` chỉ được đọc để tham khảo.

## Decision

1. **Không dùng AutoGen** trong sản phẩm. AutoGen không xuất hiện trong manifest, import, hay
   tiến trình runtime nào; thư mục `knowledges/AutoGen/` chỉ là tài liệu tham khảo.
2. **`AgentRuntime` nội bộ** là tầng điều phối duy nhất: orchestration là code của dự án, không
   phải hành vi của một framework ngoài.
3. **4 vai agent:** `Orchestrator`, `TestArchitect`, `BrowserCoder`, `RunnerHealer`.
4. **`TaskStep` DAG** nằm **sau interface `AgentRuntime`**: mỗi bước là một node DAG, cho phép
   tuần tự hoá, replay và debug từng step thay vì dựa vào hội thoại tự do giữa các agent.
5. **Giao tiếp qua SOP JSON Artifact:** agent trao đổi artifact có schema (`Pydantic`) theo SOP,
   không chat tự do giữa agent (bất biến kiến trúc số 2; khái niệm SOP kế thừa MetaGPT — chỉ ở
   mức khái niệm, không lấy mã).
6. **Adapter OpenAI-compatible** cho mọi lời gọi model (Q-03): model chọn theo cấu hình, chạy được
   cả local lẫn cloud mà không sửa code lõi.
7. **`SecretMasker` chạy trước mọi lời gọi LLM** và trước khi ghi log, dùng họ placeholder chuẩn
   `REDACTED_*` cho API key, JWT, password, connection string và private key (danh sách nguyên văn
   nằm ở `AGENTS.md`, mục "Không sửa" — không lặp lại ở đây để tài liệu này không thành nơi chứa
   giá trị đã bị mask).

## Consequences

**Tích cực**
- Không phụ thuộc thư viện đã archived; vòng đời runtime do dự án kiểm soát.
- Debug/replay từng `TaskStep`; artifact có schema nên kiểm thử được ở biên.
- Một interface `AgentRuntime` thay cho hành vi của framework → đổi adapter LLM không đụng tầng
  orchestration.

**Chi phí và giới hạn**
- Dự án tự chịu trách nhiệm về những thứ framework thường cho sẵn: retry/backoff, tracing, quản lý
  context, song song hoá bước. Đây là **trần chủ đích** ở wave-1: cơ chế nào thêm vào phải qua một
  ADR mới, không nhét vào `AgentRuntime`.
- Mô hình SOP JSON là hợp đồng nội bộ: đổi schema là **contract change**, phải theo quy trình
  expand → migrate → contract.
- Phần tổng quan và cây monorepo trong `docs/MASTER_SPECIFICATION.md` vẫn còn chữ "AutoGen" ở các
  chỗ mô tả; tệp đó nằm ngoài phạm vi sửa của dev (xem Open gaps trong báo cáo wave-1). Khi có
  mâu thuẫn, nội dung ADR này là nguồn quyết định.

**Điều đảo ngược (reversal trigger)**
ADR này bị thay thế khi: có bằng chứng cho thấy một framework orchestration ngoài đang được
upstream phát triển trở lại **và** đáp ứng được barrier replay/zero-leak hiện hành, hoặc dự án chuyển sang
nền tảng chạy agent khác. Khi đó viết ADR mới thay thế ADR-007, không sửa lặng lẽ.

## Nguồn (sources)

- **Q-02**, `docs/MASTER_SPECIFICATION.md` §13 (bảng quyết định): "**Bỏ AutoGen**; giữ 4 vai
  (`Orchestrator/TestArchitect/BrowserCoder/RunnerHealer`) + `TaskStep` DAG sau interface
  `AgentRuntime`, giao tiếp qua SOP JSON Artifact."
- **Q-03**, cùng §13: adapter **OpenAI-compatible**, model chọn theo cấu hình.
- **D-02**, `AGENTS.md`: "Không có AutoGen (D-02): agent runtime là nội bộ (`AgentRuntime`), gọi
  model qua adapter OpenAI-compatible. Nguồn quyết định: **Q-02**."
- **D-10**, `AGENTS.md`: không copy mã từ `knowledges/`.
- Quy ước ADR: workspace chưa có template ADR, dùng thực hành ADR chuẩn (Context / Decision /
  Consequences + Status).