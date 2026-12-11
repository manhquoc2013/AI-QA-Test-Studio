//! AC-7 / SC-15 (Rust side): the qa-core-py tool-name constants equal the tool
//! set declared in contracts/ipc.schema.json, and every tool declares its
//! pinned required-param set inside an `input_schema` of `type: object`.
//!
//! The schema is read via THIS crate's own json module (CARGO_MANIFEST_DIR).

use std::collections::BTreeSet;
use std::path::PathBuf;

use qa_core_py::json::{self, JsonValue};
use qa_core_py::{
    ALL_TOOL_NAMES, TOOL_APPLY_PATCH, TOOL_COLLECT_EVIDENCE, TOOL_LIST_FILES, TOOL_PREVIEW_DIFF,
    TOOL_READ_FILE, TOOL_RUN_TESTS, TOOL_SNAPSHOT,
};

fn load_schema() -> JsonValue {
    let path = PathBuf::from(env!("CARGO_MANIFEST_DIR"))
        .join("contracts")
        .join("ipc.schema.json");
    let text = std::fs::read_to_string(path).expect("contracts/ipc.schema.json must exist");
    json::parse(&text).expect("ipc.schema.json must be valid JSON")
}

fn required_set(input_schema: &JsonValue) -> BTreeSet<&str> {
    input_schema
        .get("required")
        .and_then(JsonValue::as_array)
        .map(|items| items.iter().filter_map(JsonValue::as_str).collect())
        .unwrap_or_default()
}

#[test]
fn constants_equal_schema_tools_exactly() {
    let schema = load_schema();
    let tools = schema
        .get("tools")
        .and_then(JsonValue::as_array)
        .expect("schema must declare a tools array");
    assert_eq!(tools.len(), 7, "schema must declare exactly 7 tools");

    let mut schema_names = Vec::with_capacity(7);
    for tool in tools {
        let name = tool
            .get("name")
            .and_then(JsonValue::as_str)
            .expect("tool name must be a string");
        assert!(!name.is_empty(), "tool name must be non-empty");
        let description = tool
            .get("description")
            .and_then(JsonValue::as_str)
            .expect("tool description must be a string");
        assert!(
            !description.is_empty(),
            "tool {name} description must be non-empty"
        );
        let input_schema = tool
            .get("input_schema")
            .expect("tool must declare input_schema");
        assert_eq!(
            input_schema.get("type").and_then(JsonValue::as_str),
            Some("object"),
            "tool {name} input_schema.type must be \"object\""
        );
        assert!(
            input_schema.get("properties").is_some(),
            "tool {name} input_schema must declare properties"
        );
        schema_names.push(name);
    }

    let constant_set: BTreeSet<&str> = ALL_TOOL_NAMES.iter().copied().collect();
    let schema_set: BTreeSet<&str> = schema_names.iter().copied().collect();
    assert_eq!(
        constant_set, schema_set,
        "tool-name constants must equal the schema's 7 tools exactly"
    );
}

#[test]
fn required_param_sets_are_pinned() {
    let schema = load_schema();
    let tools = schema.get("tools").and_then(JsonValue::as_array).unwrap();
    let expected: [(&str, &[&str]); 7] = [
        (TOOL_RUN_TESTS, &["command", "timeout_sec"]),
        (TOOL_COLLECT_EVIDENCE, &["run_id"]),
        (TOOL_LIST_FILES, &[]),
        (TOOL_READ_FILE, &["path"]),
        (TOOL_PREVIEW_DIFF, &["path", "new_content"]),
        (TOOL_APPLY_PATCH, &["path", "patch", "expected_sha256"]),
        (TOOL_SNAPSHOT, &["url"]),
    ];
    for (name, required) in expected {
        let tool = tools
            .iter()
            .find(|t| t.get("name").and_then(JsonValue::as_str) == Some(name))
            .unwrap_or_else(|| panic!("schema must declare tool {name}"));
        let input_schema = tool.get("input_schema").expect("input_schema present");
        let declared = required_set(input_schema);
        let wanted: BTreeSet<&str> = required.iter().copied().collect();
        assert_eq!(declared, wanted, "tool {name} required set is pinned");

        // Every required param must also be declared in properties.
        for param in required {
            assert!(
                input_schema
                    .get("properties")
                    .and_then(|p| p.get(param))
                    .is_some(),
                "tool {name} must declare property {param}"
            );
        }
    }
}
