//! AC-1 — workspace-level Cargo contract. Pins the manifest facts the
//! `cargo check --workspace --all-targets` gate consumes: the 4 workspace
//! crates as members (the three M-005 crates plus the std-only `qa-supervisor`),
//! resolver "2", edition 2021, and zero external (non-path) dependencies in any
//! workspace manifest. The exit-0 half of AC-1 is proven by executing that
//! command itself (wave-2 gate receipt); this test turns red when a member,
//! resolver, edition or dependency declaration drifts.

use std::path::PathBuf;

const MEMBERS: [&str; 4] = [
    "qa-core-py",
    "qa-runner-mcp",
    "qa-workspace-mcp",
    "qa-supervisor",
];

/// The dependency-free leaf crates: they must never declare a dependency section.
const LEAVES: [&str; 2] = ["qa-core-py", "qa-supervisor"];

fn root_manifest() -> PathBuf {
    PathBuf::from(env!("CARGO_MANIFEST_DIR"))
        .join("../..")
        .join("Cargo.toml")
}

fn crate_manifest(name: &str) -> PathBuf {
    PathBuf::from(env!("CARGO_MANIFEST_DIR"))
        .join("..")
        .join(name)
        .join("Cargo.toml")
}

fn read(path: &PathBuf) -> String {
    std::fs::read_to_string(path).unwrap_or_else(|e| panic!("must read {}: {e}", path.display()))
}

/// The non-comment, non-empty entries of one `[section]` block.
fn section_entries(manifest: &str, section: &str) -> Vec<String> {
    let mut out = Vec::new();
    let mut in_section = false;
    for raw in manifest.lines() {
        let line = raw.trim();
        if line.starts_with('[') {
            in_section = line == section;
            continue;
        }
        if !in_section || line.is_empty() || line.starts_with('#') {
            continue;
        }
        out.push(line.to_owned());
    }
    out
}

#[test]
fn cargo_check_workspace_all_targets_exit_0() {
    let root = read(&root_manifest());

    // Members: exactly the workspace crates, as crates/<name>.
    let mut members: Vec<String> = Vec::new();
    let mut in_members = false;
    for raw in root.lines() {
        let line = raw.trim();
        if line.starts_with("members") {
            in_members = true;
            continue;
        }
        if !in_members {
            continue;
        }
        if line.starts_with(']') {
            break;
        }
        members.push(line.trim_matches(&['[', ']', ',', '"', ' '][..]).to_owned());
    }
    let mut expected: Vec<String> = MEMBERS.iter().map(|m| format!("crates/{m}")).collect();
    members.sort();
    expected.sort();
    assert_eq!(
        members, expected,
        "workspace members must be exactly {MEMBERS:?}"
    );

    // resolver "2" and edition 2021 pinned at the workspace level.
    assert!(
        root.contains("resolver = \"2\""),
        "workspace resolver must be \"2\""
    );
    assert!(
        root.contains("edition = \"2021\""),
        "workspace edition must be 2021"
    );

    // Zero external dependencies: every declared dependency in every manifest
    // is a workspace-local path dependency on qa-core-py; the root declares no
    // workspace dependencies at all.
    assert!(
        section_entries(&root, "[workspace.dependencies]").is_empty(),
        "workspace root must declare no dependencies"
    );
    for member in MEMBERS {
        let manifest = read(&crate_manifest(member));
        for section in ["[dependencies]", "[dev-dependencies]"] {
            for entry in section_entries(&manifest, section) {
                assert!(
                    entry.contains("path = ") && entry.contains("qa-core-py"),
                    "manifest {member} section {section}: entry {entry:?} must be the \
                     workspace-local qa-core-py path dependency"
                );
            }
        }
    }
    // The std-only leaves declare no dependency sections at all.
    for leaf in LEAVES {
        let manifest = read(&crate_manifest(leaf));
        for section in ["[dependencies]", "[dev-dependencies]"] {
            assert!(
                section_entries(&manifest, section).is_empty(),
                "{leaf} must stay dependency-free ({section} is declared)"
            );
        }
    }
}
