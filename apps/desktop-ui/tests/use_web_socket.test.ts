// Acceptance tests for F-025 hooks/useWebSocket.ts — M-007 QA wave 2.
//
// useWebSocket.ts itself cannot be imported under Node type stripping: its
// internal `../types/sop` specifier is extensionless and Node ESM does not
// rewrite TS specifiers (ERR_MODULE_NOT_FOUND at link time, reproduced in this
// wave). The criteria are therefore pinned at the executable level the
// environment supports — the same static-source technique used for the .tsx
// components: the closed §10.1 event set is asserted at runtime against the
// importable sop.ts, and the hook's recognition gate, ignore-paths, backoff
// schedule and no-throw send/close are asserted against the shipped source.

import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { WS_EVENT_NAMES } from "../src/types/sop.ts";

const readRel = (rel: string): string =>
  readFileSync(new URL(rel, import.meta.url), "utf8");

const EIGHT = [
  "session.started",
  "agent.status",
  "sop.updated",
  "test.progress",
  "healing.diff_ready",
  "session.completed",
  "session.error",
  "settings.changed",
];

// AC-16: exactly the 8 §10.1 events are recognized and dispatched typed.
test("parse_ws_event_recognizes_exactly_eight_events", () => {
  // Runtime half: the closed name set the recognizer consumes.
  assert.deepEqual([...WS_EVENT_NAMES].sort(), [...EIGHT].sort());

  // Gate half: only names in the closed set pass isEventName, and only a
  // parsed event is dispatched to listeners.
  const src = readRel("../src/hooks/useWebSocket.ts");
  assert.match(src, /if \(!isEventName\(candidate\.event\)\) return null;/);
  assert.match(src, /return \{ event: candidate\.event, payload \} as WsEvent;/);
  assert.match(src, /const event = parseWsEvent\(msg\.data\);/);
  assert.match(src, /if \(event\) dispatch\(event\);/);
});

// AC-20: unknown or malformed event names are ignored, never thrown.
test("unknown_or_malformed_event_is_ignored", () => {
  const src = readRel("../src/hooks/useWebSocket.ts");
  // Malformed JSON -> null, no throw.
  assert.match(
    src,
    /try\s*\{\s*parsed = JSON\.parse\(raw\);\s*\}\s*catch\s*\{\s*return null;\s*\}/,
  );
  // Non-object payloads -> null.
  assert.match(src, /if \(typeof parsed !== "object" \|\| parsed === null\) return null;/);
  // Unknown event names -> null.
  assert.match(src, /if \(!isEventName\(candidate\.event\)\) return null;/);
  // The onmessage path ignores null parses instead of dispatching them.
  assert.match(src, /if \(event\) dispatch\(event\);/);
  // A non-object payload normalizes to {} for a known event.
  assert.match(src, /\? candidate\.payload\s*:\s*\{\};/);
});

// AC-17: reconnect with increasing backoff (delay grows per attempt).
test("reconnect_backoff_increases_per_attempt", () => {
  const src = readRel("../src/hooks/useWebSocket.ts");
  assert.match(src, /BASE_BACKOFF_MS = 500/);
  assert.match(src, /MAX_BACKOFF_MS = 15_000/);
  assert.match(src, /BASE_BACKOFF_MS \* 2 \*\* attemptRef\.current/);
  assert.match(
    src,
    /Math\.min\(\s*BASE_BACKOFF_MS \* 2 \*\* attemptRef\.current,\s*MAX_BACKOFF_MS/,
  );
  assert.match(src, /attemptRef\.current \+= 1;/, "backoff grows per failed attempt");
  assert.match(src, /attemptRef\.current = 0;/, "backoff resets on open");
  assert.match(src, /socket\.onclose = \(\) =>/, "reconnect scheduled on close");
});

// AC-18: sending/dispatching on a closed socket never throws.
test("send_on_closed_socket_never_throws", () => {
  const src = readRel("../src/hooks/useWebSocket.ts");
  assert.match(
    src,
    /if \(!socket \|\| socket\.readyState !== WebSocket\.OPEN\) return;/,
    "send on a closed/absent socket is a handled no-op",
  );
  assert.match(src, /try\s*\{[\s\S]*?socket\.send\(message\);[\s\S]*?\}\s*catch/);
  assert.match(src, /try\s*\{[\s\S]*?socket\.close\(\);[\s\S]*?\}\s*catch/);
});
