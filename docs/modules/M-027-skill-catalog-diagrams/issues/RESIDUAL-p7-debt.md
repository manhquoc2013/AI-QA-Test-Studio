# M-027 / F-091 — security residuals closed after release

Closure record for the two Low findings of
`security/06-security-review.md` (S-01, S-02). Recorded 2026-12-21; source change
under intake `docs/intel/_intake/TRI-1797850947212-407a.json`.

| ID | Finding | Closure | Evidence |
|---|---|---|---|
| S-01 | catalog loader bypassed the extension loader's hardened reads (followed symlinks, unbounded size) | `app/api/skills_catalog_router.py` now reads every builtin and mapping manifest through `extensions.loader._read_manifest_bytes` (`symlink_manifest`, `MAX_MANIFEST_BYTES` 64 KiB ceiling before parse) | `tests/test/test_skill_catalog_residuals.py` (symlinked mapping + >64 KiB mapping cases) |
| S-02 | mapping entry with a builtin skill id silently replaced builtin metadata | `load_catalog_entries` now rejects a mapped id that collides with a builtin id with `ManifestInvalid("schema_invalid")` (422 at the route) | `tests/test/test_skill_catalog_residuals.py` (collision case) |
