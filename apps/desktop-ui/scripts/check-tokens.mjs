#!/usr/bin/env node
/*
 * Design-token gate for apps/desktop-ui — M-020/F-070, token contract §5.
 *
 * Run from apps/desktop-ui:  node scripts/check-tokens.mjs
 *
 * Rules (a failing rule exits 1 and names the file:line):
 *  (1) namespace  — every custom property declared in src/** and every var()
 *                   reference must be `--theme-*`. No v1 alias, no palette
 *                   layer: light/dark are two value sets of the same names.
 *  (2) colour     — no literal colour (hex / rgb() / hsl()) outside
 *                   src/styles/tokens.css.
 *  (3) roles      — 20 colour roles are declared in the three theme blocks
 *                   (media dark, [data-theme="dark"], [data-theme="light"]) and
 *                   in the `:root` base; the 17 non-colour roles are declared
 *                   exactly once, in `:root`.
 *  (4) selector   — the dark media block is `:root:not([data-theme="light"])`,
 *                   so the cascade is media < [data-theme="dark"] <
 *                   [data-theme="light"], and each block carries color-scheme.
 *  (5) contrast   — danger / warning / success reach >= 4.5:1 on their
 *                   `*-soft` background in BOTH themes, and the text roles
 *                   reach 4.5:1 on `--theme-bg-panel`.
 */

import { readFileSync, readdirSync, statSync } from "node:fs";
import { dirname, join, relative, sep } from "node:path";
import { fileURLToPath } from "node:url";

const HERE = dirname(fileURLToPath(import.meta.url));
const APP_ROOT = join(HERE, "..");
const SRC = join(APP_ROOT, "src");
const TOKENS = join(SRC, "styles", "tokens.css");

const COLOUR_ROLES = [
  "--theme-bg-canvas",
  "--theme-bg-panel",
  "--theme-bg-inset",
  "--theme-bg-overlay",
  "--theme-line-1",
  "--theme-line-2",
  "--theme-fg-1",
  "--theme-fg-2",
  "--theme-fg-3",
  "--theme-accent",
  "--theme-accent-soft",
  "--theme-accent-fg",
  "--theme-danger",
  "--theme-danger-soft",
  "--theme-warning",
  "--theme-warning-soft",
  "--theme-success",
  "--theme-success-soft",
  "--theme-focus",
  "--theme-shadow-floating",
];

const NON_COLOUR_ROLES = [
  "--theme-space-1",
  "--theme-space-2",
  "--theme-space-3",
  "--theme-space-4",
  "--theme-space-5",
  "--theme-space-6",
  "--theme-radius-sm",
  "--theme-radius-md",
  "--theme-radius-pill",
  "--theme-font-sans",
  "--theme-font-mono",
  "--theme-text-xs",
  "--theme-text-sm",
  "--theme-text-md",
  "--theme-text-lg",
  "--theme-text-xl",
  "--theme-line-body",
];

const DARK_MEDIA_SELECTOR = ':root:not([data-theme="light"])';

const failures = [];
const notes = [];

function fail(message) {
  failures.push(message);
}

function rel(file) {
  return relative(APP_ROOT, file).split(sep).join("/");
}

function walk(dir, out = []) {
  for (const entry of readdirSync(dir)) {
    const full = join(dir, entry);
    if (statSync(full).isDirectory()) walk(full, out);
    else out.push(full);
  }
  return out;
}

function lineOf(text, index) {
  let line = 1;
  for (let i = 0; i < index && i < text.length; i += 1) if (text[i] === "\n") line += 1;
  return line;
}

function stripComments(css) {
  return css.replace(/\/\*[\s\S]*?\*\//g, (block) => block.replace(/[^\n]/g, " "));
}

/** Body of the first `selector { ... }` whose selector starts `selectorText`. */
function blockBody(css, selectorText, from = 0) {
  const start = css.indexOf(selectorText, from);
  if (start === -1) return null;
  const open = css.indexOf("{", start + selectorText.length);
  if (open === -1) return null;
  let depth = 0;
  for (let i = open; i < css.length; i += 1) {
    if (css[i] === "{") depth += 1;
    else if (css[i] === "}") {
      depth -= 1;
      if (depth === 0) return { start, body: css.slice(open + 1, i) };
    }
  }
  return null;
}

function declarations(body) {
  const out = new Map();
  for (const match of body.matchAll(/(--[A-Za-z0-9-_]+)\s*:\s*([^;{}]+);/g)) {
    out.set(match[1], match[2].trim());
  }
  return out;
}

/** Index of a rule whose selector sits at the start of a line (not inside another selector). */
function atLineStart(css, selectorText) {
  const escaped = selectorText.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
  const match = new RegExp(`(^|\\n)${escaped}\\s*\\{`).exec(css);
  return match ? match.index + (match[1] ? 1 : 0) : -1;
}

// ── Rule 1 + 2: namespace and colour literals across src/** ───────────────

const files = walk(SRC);
const COLOUR_LITERAL = /#[0-9a-fA-F]{3,8}\b|\brgba?\(|\bhsla?\(/;
let colourLiteralCount = 0;

for (const file of files) {
  if (!/\.(css|ts|tsx)$/.test(file)) continue;
  const text = readFileSync(file, "utf8");
  const name = rel(file);
  const isTokens = file === TOKENS;

  for (const match of text.matchAll(/var\(\s*(--[A-Za-z0-9-_]+)/g)) {
    if (!match[1].startsWith("--theme-")) {
      fail(`${name}:${lineOf(text, match.index)} var(${match[1]}) is outside the --theme- namespace`);
    }
  }

  for (const match of text.matchAll(/(^|[\s;{"'])(--[A-Za-z0-9-_]+)\s*:/gm)) {
    if (!match[2].startsWith("--theme-")) {
      fail(`${name}:${lineOf(text, match.index)} declares custom property ${match[2]} outside --theme-`);
    }
  }

  for (const match of text.matchAll(/["'](--[A-Za-z0-9-_]+)["']\s*:/g)) {
    if (!match[1].startsWith("--theme-")) {
      fail(`${name}:${lineOf(text, match.index)} inline style key ${match[1]} is outside --theme-`);
    }
  }

  if (!isTokens) {
    for (const match of text.matchAll(new RegExp(COLOUR_LITERAL, "g"))) {
      colourLiteralCount += 1;
      fail(
        `${name}:${lineOf(text, match.index)} colour literal "${match[0]}" — colour lives only in src/styles/tokens.css`,
      );
    }
  }
}

// ── Rule 3 + 4: block structure, role coverage, selector ─────────────────

const tokensRaw = readFileSync(TOKENS, "utf8");
const css = stripComments(tokensRaw);

const mediaIndex = css.indexOf("@media (prefers-color-scheme: dark)");
if (mediaIndex === -1) {
  fail("tokens.css: no `@media (prefers-color-scheme: dark)` block");
}
const mediaBody = mediaIndex === -1 ? "" : css.slice(mediaIndex);
if (mediaIndex !== -1 && !mediaBody.includes(DARK_MEDIA_SELECTOR)) {
  fail(`tokens.css: dark media block must select \`${DARK_MEDIA_SELECTOR}\``);
}

const rootIndex = atLineStart(css, ":root");
if (rootIndex === -1) fail("tokens.css: no `:root { ... }` base block");
const rootBody = rootIndex === -1 ? "" : blockBody(css, ":root", rootIndex)?.body ?? "";
if (rootIndex !== -1 && mediaIndex !== -1 && rootIndex > mediaIndex) {
  fail("tokens.css: the `:root` base block must come before the dark media block");
}

const darkAttrIndex = atLineStart(css, '[data-theme="dark"]');
const lightAttrIndex = atLineStart(css, '[data-theme="light"]');
const darkAttr = darkAttrIndex === -1 ? null : blockBody(css, '[data-theme="dark"]', darkAttrIndex);
const lightAttr =
  lightAttrIndex === -1 ? null : blockBody(css, '[data-theme="light"]', lightAttrIndex);

if (!darkAttr) fail('tokens.css: no `[data-theme="dark"]` block');
if (!lightAttr) fail('tokens.css: no `[data-theme="light"]` block');

const blocks = [
  { label: ":root", body: rootBody, base: true },
  { label: `@media dark / ${DARK_MEDIA_SELECTOR}`, body: darkAttr ? (blockBody(mediaBody, DARK_MEDIA_SELECTOR)?.body ?? "") : "", base: false },
  { label: '[data-theme="dark"]', body: darkAttr ? darkAttr.body : "", base: false },
  { label: '[data-theme="light"]', body: lightAttr ? lightAttr.body : "", base: false },
];

const themeBlocks = blocks.filter((block) => !block.base);

for (const block of blocks) {
  const decl = declarations(block.body);
  for (const role of COLOUR_ROLES) {
    if (!decl.has(role)) fail(`tokens.css: ${block.label} is missing colour role ${role}`);
  }
  for (const [prop] of decl) {
    if (!COLOUR_ROLES.includes(prop) && !NON_COLOUR_ROLES.includes(prop)) {
      fail(`tokens.css: ${block.label} declares unknown token ${prop}`);
    }
  }
  if (!/color-scheme\s*:/.test(block.body)) {
    fail(`tokens.css: ${block.label} must carry color-scheme`);
  }
  if (!block.base) {
    for (const role of NON_COLOUR_ROLES) {
      if (decl.has(role)) {
        fail(`tokens.css: non-colour role ${role} must be declared once in :root, not in ${block.label}`);
      }
    }
  }
}

const rootDecl = declarations(rootBody);
for (const role of NON_COLOUR_ROLES) {
  if (!rootDecl.has(role)) fail(`tokens.css: :root is missing non-colour role ${role}`);
}

// ── Rule 5: contrast ─────────────────────────────────────────────────────

function parseColour(value) {
  const hex = value.trim().match(/^#([0-9a-fA-F]{3}|[0-9a-fA-F]{6})$/);
  if (hex) {
    const raw = hex[1];
    const full = raw.length === 3 ? raw.split("").map((c) => c + c).join("") : raw;
    return [0, 2, 4].map((i) => parseInt(full.slice(i, i + 2), 16));
  }
  const rgb = value.trim().match(/^rgba?\(\s*([\d.]+)[\s,]+([\d.]+)[\s,]+([\d.]+)/);
  if (rgb) return [rgb[1], rgb[2], rgb[3]].map(Number);
  return null;
}

function luminance([r, g, b]) {
  const channel = (v) => {
    const s = v / 255;
    return s <= 0.03928 ? s / 12.92 : ((s + 0.055) / 1.055) ** 2.4;
  };
  return 0.2126 * channel(r) + 0.7152 * channel(g) + 0.0722 * channel(b);
}

function ratio(fg, bg) {
  const a = luminance(fg);
  const b = luminance(bg);
  const [hi, lo] = a > b ? [a, b] : [b, a];
  return (hi + 0.05) / (lo + 0.05);
}

const PAIRS = [
  ["--theme-fg-1", "--theme-bg-canvas", "fg-1 on bg-canvas"],
  ["--theme-fg-1", "--theme-bg-panel", "fg-1 on bg-panel"],
  ["--theme-fg-1", "--theme-bg-inset", "fg-1 on bg-inset"],
  ["--theme-fg-2", "--theme-bg-canvas", "fg-2 on bg-canvas"],
  ["--theme-fg-2", "--theme-bg-panel", "fg-2 on bg-panel"],
  ["--theme-fg-2", "--theme-bg-inset", "fg-2 on bg-inset"],
  ["--theme-fg-1", "--theme-accent-soft", "fg-1 on accent-soft"],
  ["--theme-accent-fg", "--theme-accent", "accent-fg on accent"],
  ["--theme-danger", "--theme-bg-panel", "danger on bg-panel"],
  ["--theme-warning", "--theme-bg-panel", "warning on bg-panel"],
  ["--theme-success", "--theme-bg-panel", "success on bg-panel"],
  ["--theme-danger", "--theme-danger-soft", "danger on danger-soft"],
  ["--theme-warning", "--theme-warning-soft", "warning on warning-soft"],
  ["--theme-success", "--theme-success-soft", "success on success-soft"],
];

const MIN_RATIO = 4.5;
const themeValues = {
  light: declarations(blocks.find((b) => b.label === '[data-theme="light"]').body),
  dark: declarations(blocks.find((b) => b.label === '[data-theme="dark"]').body),
};

const contrastRows = [];
for (const [theme, decl] of Object.entries(themeValues)) {
  for (const [fgName, bgName, what] of PAIRS) {
    const fgValue = decl.get(fgName);
    const bgValue = decl.get(bgName);
    if (!fgValue || !bgValue) continue;
    const fg = parseColour(fgValue);
    const bg = parseColour(bgValue);
    if (!fg || !bg) {
      fail(`tokens.css: cannot compute contrast for ${what} (${theme}): ${fgName}=${fgValue}, ${bgName}=${bgValue}`);
      continue;
    }
    const value = ratio(fg, bg);
    contrastRows.push({ theme, what, fgName, fgValue, bgName, bgValue, value });
    if (value < MIN_RATIO) {
      fail(
        `tokens.css: contrast ${value.toFixed(2)}:1 < ${MIN_RATIO}:1 — ${what} (${theme}): ${fgName} ${fgValue} on ${bgName} ${bgValue}`,
      );
    }
  }
}

// ── Report ───────────────────────────────────────────────────────────────

const light = contrastRows.filter((row) => row.theme === "light");
const dark = contrastRows.filter((row) => row.theme === "dark");

console.log("check-tokens: F-070 theme token contract (§5)");
console.log(`  src scanned         : ${files.length} files under src/**`);
console.log(`  namespace           : every declaration and var() is --theme-*`);
console.log(
  `  colour roles        : ${COLOUR_ROLES.length} × ${themeBlocks.length} theme blocks (+ :root base)`,
);
console.log(`  non-colour roles    : ${NON_COLOUR_ROLES.length} × once in :root`);
console.log(`  dark media selector : ${DARK_MEDIA_SELECTOR}`);
console.log(`  colour literals     : ${colourLiteralCount} outside tokens.css`);
console.log("");
console.log(`  contrast floor      : ${MIN_RATIO}:1`);
console.log(
  `  ${"pair".padEnd(34)}| ${"light".padStart(16)} | ${"dark".padStart(16)}`,
);
console.log(`  ${"-".repeat(34)}+${"-".repeat(18)}+${"-".repeat(18)}`);
for (const row of light) {
  const twin = dark.find((d) => d.what === row.what);
  const fmt = (r) => `${r.value.toFixed(2)}:1  ${r.fgValue} on ${r.bgValue}`;
  console.log(
    `  ${row.what.padEnd(34)}| ${fmt(row).padStart(16)} | ${twin ? fmt(twin).padStart(16) : "-".padStart(16)}`,
  );
}
console.log("");

for (const note of notes) console.log(`note: ${note}`);
if (failures.length > 0) {
  console.error(`check-tokens: FAILED (${failures.length})`);
  for (const failure of failures) console.error(`  - ${failure}`);
  process.exitCode = 1;
} else {
  console.log("check-tokens: OK — namespace, roles, selector and contrast hold in both themes.");
  process.exitCode = 0;
}
