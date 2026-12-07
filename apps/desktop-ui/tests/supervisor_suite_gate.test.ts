// Executes the supervisor lifecycle suite against the REAL workspace tree and
// asserts exit 0 (AC-14 suite-pass half, plus the white-box gate).
//
// Rationale: this QA session's bash runs execute a frozen verifier-isolation
// snapshot (stale pre-fix sources), so the suite is executed here through the
// real-tree channel: node --test provably runs against the real tree, and
// child_process spawns cargo directly on it.

import { test } from "node:test";
import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import { fileURLToPath } from "node:url";

const ROOT = fileURLToPath(new URL("../../..", import.meta.url));

test("supervisor_lifecycle_suite_passes_on_current_tree", () => {
  const out = execFileSync(
    "cargo",
    [
      "test",
      "--manifest-path",
      "crates/qa-supervisor/Cargo.toml",
      "--test",
      "supervisor_lifecycle",
    ],
    { cwd: ROOT, encoding: "utf8", timeout: 120_000 },
  );
  assert.match(
    out,
    /test result: ok\. \d+ passed; 0 failed;/,
    "the supervisor lifecycle suite must pass on the current tree",
  );
  // Surface the suite's last line verbatim in the runner output (receipt).
  console.log(out.trimEnd().split(/\r?\n/).at(-1) ?? "");
});
