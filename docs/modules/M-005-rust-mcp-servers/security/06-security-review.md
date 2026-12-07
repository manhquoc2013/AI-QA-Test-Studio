---
feature-id: M-005
stage: utility-security-auditor-review
agent: utility-security-auditor
verdict: Pass
last-updated: 2026-12-07
---
# Security Review — M-005 Rust MCP Servers (post-implementation)
## Scope
- Surface: crates/qa-core-py (json/sha256/lib.rs, contracts/ipc.schema.json, tests/contract_shape.rs), crates/qa-runner-mcp/src/main.rs, crates/qa-workspace-mcp/src/main.rs. Method: OWASP GenAI LLM Top 10 2026 (https://genai.owasp.org/resource/owasp-genai-llm-top-10-2026/) for the tool seam + ASVS 5.0 L2 ch.4/5/12/13/14 by name. Boundaries B-1..B-5 of 03-threat-model.md:12-16 re-traced in code.
- No runtime probes: this seat holds no shell tool (capability_status). Evidence: full source read (line-cited) + brief receipts (3× cargo check exit 0; contract_shape 2 passed = AC-7/AC-8). AC-13/AC-21 oracles are owner-run, in Must-fix.
- Out of scope: macOS tree-kill (Q-05/GĐ4), orchestrator secrecy (M-002), secrets-in-tails (caller pre-LLM hook).
## TM-1..TM-7 verification
| ID | Verdict | Evidence (file:line) |
| TM-1 | Pass | Root canonicalized once (ws main.rs:495-504); `..`/abs rejected (:515-529); canonicalize + component prefix, case-insensitive Windows (:546-565,:594-624); no-follow open, FILE_FLAG_OPEN_REPARSE_POINT (:639-659). Unix residual → F-2 |
| TM-2 | Pass | One no-follow open for hash+write (ws main.rs:756); hash from same handle (:757-762); 64-hex compare (:746-751,:818-820); write via same handle (:791-796) |
| TM-3 | Pass | Command::new(cmd).args(args), no shell (runner main.rs:435-439); cwd canonicalized + root-confined (:696-709); timeout 1..=3600 (:56,:344-356); 64 KiB tails (:54,:827-839) |
| TM-4 | Pass | taskkill via %SystemRoot%\System32 (:601-607); /PID /T /F; reap via try_wait Some (:484) + join (:490); detached-grandchild limit documented (:17-20) |
| TM-5 | Pass | Depth 64 pre-parse (json.rs:15,:226,:272); all-Result parse, no panic paths; 1 MiB frame caps + drain (runner main.rs:52,:162-189; ws main.rs:50,:139-171); arrays → -32600 (lib.rs:172-175); one-line responses, \n escaped (json.rs:525-541) |
| TM-6 | Pass | Exact-set test on the real file via CARGO_MANIFEST_DIR (contract_shape.rs:16-22,:33-75,:77-109); runner loads schema at runtime, enforces required → -32602 (runner main.rs:46-49,:303-313); ws embeds at build (ws main.rs:70) + per-tool enforce (:352-380) |
| TM-7 | Pass | Id charset [A-Za-z0-9._-]{1,64} + `.`/`..` refusal (runner main.rs:788-799); symlink walk pre-mkdir (:721-731); canonical + prefix post-create (:734-737); collect confines all paths (:556-571,:744-762) |
## Findings
| ID | Boundary | Finding | CWE | CVSS v4.0 | Sev | Path and preconditions | Compensating | Remediation | Owner |
| F-1 | B-3 | run_tests stalls the single-threaded server the full timeout_sec after child exit: monitor sleeps to deadline and main joins it (runner main.rs:466,:490) → next request delayed ≤3600 s. AV:L AC:L AT:N PR:N UI:N; VA:L — sole caller stalls only its own session, no cross-boundary gain | CWE-400 | CVSS:4.0/AV:L/AC:L/AT:N/PR:N/UI:N/VC:N/VI:N/VA:L/SC:N/SI:N/SA:N | Low | tools/call run_tests (:325) → spawn → try_wait Some break (:484) → join blocks to deadline. Pre: any stdio caller (Q-04) | none | Wake monitor on child exit (Condvar/flag) or skip join when status reaped | WO-F017 |
| F-2 | B-2 | Symlink-swap TOCTOU open on non-Windows: no-follow is Windows-only (ws main.rs:645-649); Unix open follows a swapped link, post-open check sees target type (:651-654). Downgraded from TM-2 Medium: same-user FS writer already reads/clobbers directly; Windows is shipping target; documented (:634-638), gated GĐ4 | CWE-367 | CVSS:4.0/AV:L/AC:H/AT:N/PR:N/UI:N/VC:L/VI:L/VA:N/SC:N/SI:N/SA:N | Low | resolve() canonicalize+contains (ws main.rs:546-565) → open_no_follow; swap in the window. Pre: concurrent local writer | none on Unix | GĐ4: O_NOFOLLOW on Unix or refuse non-Windows at startup | F-018/GĐ4 |
## Dismissed candidates
| Candidate | Why not a finding | Evidence |
| Shell metachar injection | Literal argv, no cmd/sh | runner main.rs:435-439 |
| `..`/absolute escape | Rejected pre-join; canonicalize+prefix | ws main.rs:515-529,:546-565 |
| Batch array dispatch | Non-object → -32600 | lib.rs:172-175 |
| Parser stack/memory DoS | Depth 64; 1 MiB caps | json.rs:15,226,272; runner main.rs:52; ws main.rs:50 |
| taskkill PATH hijack | Full path via SystemRoot | runner main.rs:601-607 |
| Evidence traversal | Charset + walk + prefix | runner main.rs:788-799,:714-739 |
| Multi-file/half-applied patch | Second header refused; exact counts | ws main.rs:930-933,:977-990 |
| Schema drift | Single source; exact-set test | contract_shape.rs:33-75 |
| Supply chain | Zero external deps; 3 consumers (grep) | Cargo.toml ×3:7-11 |
## Must-fix items
| ID | Owner | Closure oracle |
| F-1 | WO-F017 | 100 ms command + timeout_sec=60 → latency < ~2 s; next request immediate |
| F-2 | F-018/GĐ4 | Unix: swapped link refused, or platform refused at startup |
## key_findings
- TM-1..TM-7 verified in code as tabled; no Critical/High. AC-13/AC-21 runtime oracles unexecuted here (no shell tool) — owners run them.
- Open Lows F-1 (WO-F017), F-2 (F-018/GĐ4), both with oracles above.
- Should-fix: unbounded read_to_end (ws main.rs:806-809); ws required-params enforced in code not schema-driven (:352-380), drift caught by test; duplicate keys first-wins (json.rs:104-109) vs design last-wins — conformance note.
- Deploy with QA_WORKSPACE_ROOT set: else runner cwd unconfined (runner main.rs:696-709), ws root = cwd (ws main.rs:496-498). intel-drift: n/a.
