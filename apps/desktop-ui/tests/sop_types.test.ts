// Acceptance tests for F-025 types/sop.ts — M-007 QA wave 2 (AC-15).
//
// sop.ts is JSX-free with no internal imports, so it executes under Node 26
// type stripping; the runtime half asserts the closed §10.1 event-name set.
// Type shapes are pinned against the shipped source (node type-stripping does
// not typecheck), mirroring the M-005 workspace-contract pattern.

import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { WS_EVENT_NAMES } from "../src/types/sop.ts";

const readRel = (rel: string): string =>
  readFileSync(new URL(rel, import.meta.url), "utf8");

test("sop_types_match_section_4_2_contract", () => {
  // Runtime half: the closed set of §10.1 event names is exactly 8.
  assert.deepEqual(
    [...WS_EVENT_NAMES].sort(),
    [
      "agent.status",
      "healing.diff_ready",
      "session.completed",
      "session.error",
      "session.started",
      "settings.changed",
      "sop.updated",
      "test.progress",
    ].sort(),
  );

  // Type half: pin the §4.2 SOP artifact / Run / Heal shapes in the source.
  const src = readRel("../src/types/sop.ts");

  const sop = src.match(/interface SopArtifact \{[\s\S]*?\}/);
  assert.ok(sop, "SopArtifact interface must be declared");
  for (const field of ["sop_version:", "project_id:", "stories:"]) {
    assert.ok(sop[0].includes(field), `SopArtifact must declare ${field}`);
  }
  assert.match(src, /interface Story \{[\s\S]*?scenarios: Scenario\[\];/);
  assert.match(src, /interface Scenario \{[\s\S]*?test_cases: TestCase\[\];/);

  const tc = src.match(/interface TestCase \{[\s\S]*?\}/);
  assert.ok(tc, "TestCase interface must be declared");
  for (const field of [
    "case_id:",
    "title:",
    "objective:",
    "test_type:",
    "priority:",
    "binding_status:",
    "review_flag:",
    "preconditions:",
    "test_data:",
    "steps:",
    "postconditions:",
  ]) {
    assert.ok(tc[0].includes(field), `TestCase must declare ${field}`);
  }

  assert.match(src, /type BindingStatus = "UNBOUND" \| "BOUND";/);
  assert.match(src, /type ReviewFlag = "VERIFIED" \| "ASSUMPTION_NEEDS_REVIEW";/);
  assert.match(
    src,
    /type RunStatus = "PENDING" \| "PASSED" \| "FAILED" \| "HEALED" \| "SKIPPED";/,
  );

  const patch = src.match(/interface HealingPatch \{[\s\S]*?\}/);
  assert.ok(patch, "HealingPatch interface must be declared");
  for (const field of ["case_id:", "file_path:", "confidence:", "unified_diff:"]) {
    assert.ok(patch[0].includes(field), `HealingPatch must declare ${field}`);
  }
});
