// M-019 wave-1 acceptance oracle — Settings > Skills (F-067/F-068/F-069 UI half).
//
// Run: node --test apps/desktop-ui/tests/skills_settings.test.ts
//
// Style follows mcp_connections.test.ts and reasoning_settings.test.ts: a .tsx
// component cannot be rendered by Node type-stripping, so the behavioural checks
// import the pure model module (no JSX) and the wiring checks read the component
// source. Expected red today: the skills model module does not exist yet, so every
// behavioural case fails with the paths it looked for, and the wiring cases fail
// because src/components/skills/ is empty.
import assert from "node:assert/strict";
import test from "node:test";
import { existsSync, readFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";

const here = dirname(fileURLToPath(import.meta.url));
const skillsDir = join(here, "..", "src", "components", "skills");
const settingsDir = join(here, "..", "src", "components", "settings");

const MODEL_CANDIDATES = [join(skillsDir, "skillsSettings.ts")];
const SECTION_CANDIDATES = [
  join(skillsDir, "SkillsSection.tsx"),
  join(settingsDir, "SkillsSection.tsx"),
];

function firstExisting(paths: string[], what: string): string {
  const found = paths.find((path) => existsSync(path));
  assert.ok(found, `${what} must exist at one of: ${paths.join(", ")}`);
  return found as string;
}

async function loadModel(): Promise<Record<string, unknown>> {
  const path = firstExisting(MODEL_CANDIDATES, "the pure skills settings model module");
  const module = (await import(pathToFileURL(path).href)) as Record<string, unknown>;
  return module;
}

function read(path: string, what: string): string {
  assert.ok(existsSync(path), `${what} must exist at ${path}`);
  return readFileSync(path, "utf8");
}

const INVENTORY = {
  skills: [
    {
      skill_id: "SK-9",
      version: "1.2.0",
      effective_level: "project",
      source_path: "d:/ws/proj/.qa/extensions/project/skills/SK-9",
      sha256: "a".repeat(64),
      size_bytes: 120,
      pinned: true,
      shadowed_sources: [
        {
          level: "workspace",
          path: "d:/ws/shared/.qa/extensions/workspace/skills/SK-9",
          sha256: "b".repeat(64),
          version: "1.0.0",
        },
      ],
    },
    {
      skill_id: "SK-1",
      version: "1.0.0",
      effective_level: "builtin",
      source_path: "services/agent-orchestrator/app/extensions/builtin/skills/SK-1",
      sha256: "c".repeat(64),
      size_bytes: 20,
      pinned: false,
      shadowed_sources: [],
    },
  ],
  rejected: [
    { level: "project", path: "d:/ws/proj/.qa/extensions/project/skills/broken.json", reason_code: "manifest_invalid" },
  ],
  digest: "9f2c",
};

test("AC-6 the skills list row carries effective source, shadow and pin state", async () => {
  const model = await loadModel();
  const build = model.skillRows as (payload: unknown) => any[];
  assert.equal(typeof build, "function", "skillsSettings.ts must export skillRows(payload)");
  const rows = build(INVENTORY);

  assert.equal(rows.length, 2, "one row per effective skill, rejected rows are separate");
  const pinned = rows[0];
  assert.equal(pinned.id, "SK-9");
  assert.equal(pinned.version, "1.2.0");
  assert.equal(pinned.effectiveLevel, "project", "the row shows the effective level");
  assert.match(String(pinned.effectiveLabel), /project/i, "the effective level has a readable label");
  assert.match(String(pinned.sourcePath), /project\/skills\/SK-9/, "the row shows the effective path");
  assert.equal(pinned.pinned, true);
  assert.ok(String(pinned.pinLabel ?? "").length > 0, "a pinned row carries a pin badge label");
  assert.equal(pinned.shadowed.length, 1, "the shadowed workspace copy is on the row");
  assert.equal(pinned.shadowed[0].level, "workspace");
  assert.match(String(pinned.shadowedLabel), /workspace/i, "the shadow label names the level");

  const plain = rows[1];
  assert.equal(plain.pinned, false);
  assert.equal(plain.shadowed.length, 0);
});

test("AC-9 a pinned skill cannot be upgraded from the list until it is unpinned", async () => {
  const model = await loadModel();
  const build = model.skillRows as (payload: unknown) => any[];
  assert.equal(typeof build, "function", "skillsSettings.ts must export skillRows(payload)");
  const rows = build(INVENTORY);

  assert.equal(rows[0].upgradeDisabled, true, "a pinned row offers no upgrade");
  assert.equal(rows[1].upgradeDisabled, false, "an unpinned row offers the upgrade control");
});

test("AC-11 an unloadable skill keeps its own rejected row with the reason", async () => {
  const model = await loadModel();
  const build = model.rejectedRows as (payload: unknown) => any[];
  assert.equal(typeof build, "function", "skillsSettings.ts must export rejectedRows(payload)");
  const rows = build(INVENTORY);

  assert.equal(rows.length, 1);
  assert.match(String(rows[0].path), /broken\.json$/);
  assert.match(String(rows[0].reasonLabel), /manifest_invalid|invalid|không hợp lệ/i, "the reason is shown");
});

test("AC-12 to AC-15 every closed selection reason renders a readable label", async () => {
  const model = await loadModel();
  const label = model.rejectionLabel as (code: string) => string;
  assert.equal(typeof label, "function", "skillsSettings.ts must export rejectionLabel(code)");

  for (const code of ["when_not_matched", "mcp_not_healthy", "budget_exceeded", "unknown_skill"]) {
    const text = label(code);
    assert.ok(text.length > 0, `${code} must render something`);
    assert.notEqual(text, code, `${code} must render a readable label, not the raw code`);
  }
  const unknown = label("brand_new_code");
  assert.match(unknown, /brand_new_code/, "an unknown code is never swallowed silently");
});

test("AC-2 to AC-4 a refused install shows the reason code and the offending entry", async () => {
  const model = await loadModel();
  const text = model.installRefusalText as (report: unknown) => string;
  assert.equal(typeof text, "function", "skillsSettings.ts must export installRefusalText(report)");

  const rendered = text({
    status: "refused",
    reason_code: "path_escape",
    skill_id: "SK-3",
    offending_entry: "../evil/SKILL.json",
  });
  assert.match(rendered, /path_escape/, "the reason code is shown");
  assert.match(rendered, /\.\.\/evil\/SKILL\.json/, "the offending entry is shown");
  assert.doesNotMatch(rendered, /undefined|null/, "no missing field leaks into the text");
});

test("AC-1 the settings surface wires the skills section to the install and list routes", () => {
  const section = read(firstExisting(SECTION_CANDIDATES, "the skills settings section"), "SkillsSection.tsx");
  assert.match(section, /skillRows\(/, "the list renders through the shared model");
  assert.match(section, /rejectionLabel\(|rejectedRows\(/, "rejections render through the model");
  assert.match(
    section,
    /\/skills\/install|\/extensions\/skills/,
    "the import control targets an install/list route",
  );
  assert.match(section, /type=["']file["']|Import|Nhập/i, "the section offers an import control");

  const dialog = read(join(settingsDir, "SettingsDialog.tsx"), "SettingsDialog.tsx");
  assert.match(dialog, /SkillsSection|id:\s*["']skills["']/, "Settings registers the skills surface");
});

// ---------------------------------------------------------------------------
// AC-1 / D-7 (wave 2): the consent surface and the wire the router reads.
// ---------------------------------------------------------------------------

test("AC-1 consent renders the masked excerpt, requires_mcp and permissions before Import", () => {
  const section = read(firstExisting(SECTION_CANDIDATES, "the skills section"), "SkillsSection.tsx");
  assert.match(section, /reviewSkill\(/, "a Review call produces the consent facts before Import");
  for (const field of ["prompt_excerpt", "requires_mcp", "permissions", "sha256", "entry_count"]) {
    assert.match(section, new RegExp(field), `the consent surface renders ${field}`);
  }
  assert.match(
    section,
    /disabled=\{[^}]*reviewed/,
    "Import stays disabled until the reviewed package is the one on screen",
  );
  assert.doesNotMatch(
    section,
    /dangerouslySetInnerHTML/,
    "the excerpt is rendered as text, so the server's SecretMasker output is not re-parsed as markup",
  );
});

test("AC-1 the client sends scope and project_root in the body the router reads", () => {
  // The client is an ESM module with an extensionless `../../runtime` import, so
  // node's type-stripping cannot import it; the wire is asserted on its source,
  // the same way this file asserts the component wiring.
  const client = read(firstExisting([join(skillsDir, "skillsClient.ts")], "the skills HTTP client"), "skillsClient.ts");
  const scopeBody = client.match(/function scopeBody[\s\S]*?\n\}/);
  assert.ok(scopeBody, "scopeBody is the one place the scope pair is built");
  const scopeBodySource = scopeBody ? scopeBody[0] : "";
  assert.match(scopeBodySource, /scope:\s*options\.scope/);
  assert.match(scopeBodySource, /project_root:\s*options\.projectRoot/);
  const review = client.slice(
    client.indexOf("export function reviewSkill"),
    client.indexOf("export function installSkill"),
  );
  assert.match(review, /dry_run:\s*true/, "Review is a dry run: nothing lands before Import");
  const install = client.slice(
    client.indexOf("export function installSkill"),
    client.indexOf("export function previewUpgrade"),
  );
  assert.doesNotMatch(install, /dry_run/, "Import is the real write");
  assert.doesNotMatch(client, /(^|[^_])root:\s*(takeRoot|options)/m, "the root comes from app state");
});

test("D-7 apply carries the previewed digest and token the router verifies", () => {
  const client = read(firstExisting([join(skillsDir, "skillsClient.ts")], "the skills HTTP client"), "skillsClient.ts");
  const apply = client.slice(
    client.indexOf("export function applyUpgrade"),
    client.indexOf("export function uninstallSkill"),
  );
  assert.match(apply, /apply_token:\s*diff\.apply_token/);
  assert.match(apply, /from_version:\s*diff\.from_version/);
  assert.match(apply, /to_version:\s*diff\.to_version/);
  assert.match(
    apply,
    /source_sha256:\s*diff\.source_sha256/,
    "apply_upgrade refuses a diff without source_sha256; the client must send the previewed digest",
  );
});

test("AC-9 the panel can pin and unpin a version and shows the current pin", () => {
  const section = read(firstExisting(SECTION_CANDIDATES, "the skills section"), "SkillsSection.tsx");
  assert.match(section, /pinSkill\(/, "each row can pin a version through the client");
  assert.match(section, /unpinSkill\(/, "a pinned row can be unpinned");
  assert.match(section, /pinLabel\(|\.pinned/, "the current pin is rendered from the read model");
  assert.match(section, /version/i, "the version field feeds the pin call");

  const client = read(firstExisting([join(skillsDir, "skillsClient.ts")], "the skills HTTP client"), "skillsClient.ts");
  const pin = client.slice(
    client.indexOf("export function pinSkill"),
    client.indexOf("export function unpinSkill"),
  );
  assert.match(pin, /version/, "the pin body carries the version");
  assert.match(pin, /scopeBody\(options\)/, "the pin body carries the same scope pair as every verb");
  const unpin = client.slice(
    client.indexOf("export function unpinSkill"),
    client.indexOf("export function selectionTraces"),
  );
  assert.match(unpin, /"DELETE"/, "unpin is a DELETE on the pin route");
});
