//! Hand-written JSON parser and serializer — std only (F-016-BR-2 / design DR-7).
//!
//! Implements the JSON value model (object / array / string / number / bool /
//! null) with `\"` `\\` `\n` `\t` and `\uXXXX` escapes per RFC 8259. Every
//! malformed input returns `Err(JsonError)`; nothing here panics on input.
//!
//! SIMPLIFICATION: numbers are `i64` when integral (falling back to `f64` on
//! overflow) and `f64` otherwise; RFC 8259 arbitrary-precision integers are not
//! modeled. Ceiling: integers beyond ±(2^63-1) lose precision on the `f64`
//! fallback. Upgrade path: a `Big` variant backed by a decimal representation.

use std::collections::HashMap;
use std::fmt;

/// Maximum object/array nesting depth accepted by [`parse`] (design: depth ≤ ~64).
pub const MAX_DEPTH: usize = 64;

/// A JSON value (RFC 8259). Object entries keep insertion order.
#[derive(Debug, Clone, PartialEq)]
pub enum JsonValue {
    Null,
    Bool(bool),
    Number(JsonNumber),
    String(String),
    Array(Vec<JsonValue>),
    Object(Vec<(String, JsonValue)>),
}

/// A JSON number: integral values stay exact in `i64`; non-integral use `f64`.
#[derive(Debug, Clone, Copy, PartialEq)]
pub enum JsonNumber {
    Int(i64),
    Float(f64),
}

/// Parse/serialize failure. The parser never panics on input; every failure
/// lands here as an `Err`.
#[derive(Debug, Clone, PartialEq)]
pub enum JsonError {
    /// Input ended before the value was complete.
    UnexpectedEof,
    /// A complete value was followed by non-whitespace input.
    TrailingData,
    /// A character appeared where it is not valid in JSON.
    UnexpectedChar { at: usize, ch: char },
    /// A string contained an unrecognized escape sequence.
    InvalidEscape { at: usize, ch: char },
    /// `\u` was not followed by four hex digits, or the codepoint is an
    /// unpaired surrogate.
    InvalidUnicodeEscape { at: usize },
    /// A control character appeared unescaped inside a string.
    ControlCharInString { at: usize },
    /// The number literal does not match the JSON number grammar.
    InvalidNumber { at: usize },
    /// Object/array nesting exceeded [`MAX_DEPTH`].
    DepthExceeded { at: usize },
    /// Serializing a non-finite float (JSON has no NaN/Infinity).
    NonFiniteNumber,
}

impl fmt::Display for JsonError {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            JsonError::UnexpectedEof => write!(f, "unexpected end of input"),
            JsonError::TrailingData => write!(f, "trailing data after JSON value"),
            JsonError::UnexpectedChar { at, ch } => {
                write!(f, "unexpected character {ch:?} at byte {at}")
            }
            JsonError::InvalidEscape { at, ch } => write!(f, "invalid escape \\{ch} at byte {at}"),
            JsonError::InvalidUnicodeEscape { at } => write!(f, "invalid \\u escape at byte {at}"),
            JsonError::ControlCharInString { at } => {
                write!(f, "unescaped control character at byte {at}")
            }
            JsonError::InvalidNumber { at } => write!(f, "invalid number at byte {at}"),
            JsonError::DepthExceeded { at } => {
                write!(f, "nesting depth limit exceeded at byte {at}")
            }
            JsonError::NonFiniteNumber => write!(f, "cannot serialize a non-finite number"),
        }
    }
}

impl std::error::Error for JsonError {}

/// Parse a complete JSON document. Whitespace before and after the value is
/// allowed; anything else after the value is [`JsonError::TrailingData`].
pub fn parse(input: &str) -> Result<JsonValue, JsonError> {
    let mut parser = Parser {
        bytes: input.as_bytes(),
        pos: 0,
    };
    parser.skip_ws();
    let value = parser.parse_value(0)?;
    parser.skip_ws();
    if parser.peek().is_some() {
        return Err(JsonError::TrailingData);
    }
    Ok(value)
}

/// Serialize a JSON value to text. Strings escape `"` `\\` `\n` `\t` and other
/// control characters; all other characters are emitted as raw UTF-8.
pub fn to_string(value: &JsonValue) -> Result<String, JsonError> {
    let mut out = String::new();
    write_value(value, &mut out)?;
    Ok(out)
}

impl JsonValue {
    /// Object field lookup (objects only).
    pub fn get(&self, key: &str) -> Option<&JsonValue> {
        match self {
            // Last occurrence wins, matching Python ``json.loads`` (D-10).
            JsonValue::Object(entries) => {
                entries.iter().rev().find(|(k, _)| k == key).map(|(_, v)| v)
            }
            _ => None,
        }
    }

    /// Borrow the inner string (strings only).
    pub fn as_str(&self) -> Option<&str> {
        match self {
            JsonValue::String(s) => Some(s),
            _ => None,
        }
    }

    /// Borrow the inner array (arrays only).
    pub fn as_array(&self) -> Option<&[JsonValue]> {
        match self {
            JsonValue::Array(items) => Some(items),
            _ => None,
        }
    }

    /// Borrow the inner object entries (objects only).
    pub fn as_object(&self) -> Option<&[(String, JsonValue)]> {
        match self {
            JsonValue::Object(entries) => Some(entries),
            _ => None,
        }
    }
}

impl From<&str> for JsonValue {
    fn from(s: &str) -> Self {
        JsonValue::String(s.to_owned())
    }
}

impl From<String> for JsonValue {
    fn from(s: String) -> Self {
        JsonValue::String(s)
    }
}

impl From<i64> for JsonValue {
    fn from(i: i64) -> Self {
        JsonValue::Number(JsonNumber::Int(i))
    }
}

impl From<bool> for JsonValue {
    fn from(b: bool) -> Self {
        JsonValue::Bool(b)
    }
}

struct Parser<'a> {
    bytes: &'a [u8],
    pos: usize,
}

impl<'a> Parser<'a> {
    fn peek(&self) -> Option<u8> {
        self.bytes.get(self.pos).copied()
    }

    fn bump(&mut self) -> Option<u8> {
        let b = self.peek()?;
        self.pos += 1;
        Some(b)
    }

    fn skip_ws(&mut self) {
        while matches!(self.peek(), Some(b' ' | b'\t' | b'\n' | b'\r')) {
            self.pos += 1;
        }
    }

    fn parse_value(&mut self, depth: usize) -> Result<JsonValue, JsonError> {
        self.skip_ws();
        let b = self.peek().ok_or(JsonError::UnexpectedEof)?;
        match b {
            b'{' => self.parse_object(depth),
            b'[' => self.parse_array(depth),
            b'"' => Ok(JsonValue::String(self.parse_string()?)),
            b't' => {
                self.expect_lit(b"true")?;
                Ok(JsonValue::Bool(true))
            }
            b'f' => {
                self.expect_lit(b"false")?;
                Ok(JsonValue::Bool(false))
            }
            b'n' => {
                self.expect_lit(b"null")?;
                Ok(JsonValue::Null)
            }
            b'-' | b'0'..=b'9' => self.parse_number(),
            _ => Err(JsonError::UnexpectedChar {
                at: self.pos,
                ch: b as char,
            }),
        }
    }

    fn expect_lit(&mut self, lit: &[u8]) -> Result<(), JsonError> {
        for &want in lit {
            match self.bump() {
                Some(got) if got == want => {}
                Some(got) => {
                    return Err(JsonError::UnexpectedChar {
                        at: self.pos - 1,
                        ch: got as char,
                    })
                }
                None => return Err(JsonError::UnexpectedEof),
            }
        }
        Ok(())
    }

    fn parse_object(&mut self, depth: usize) -> Result<JsonValue, JsonError> {
        if depth >= MAX_DEPTH {
            return Err(JsonError::DepthExceeded { at: self.pos });
        }
        self.bump(); // consume '{'
        let mut entries: Vec<(String, JsonValue)> = Vec::new();
        // Key -> index in `entries` for O(1) duplicate detection; scanning the
        // vector for each key made large objects O(n^2).
        let mut index: HashMap<String, usize> = HashMap::new();
        self.skip_ws();
        if self.peek() == Some(b'}') {
            self.bump();
            return Ok(JsonValue::Object(entries));
        }
        loop {
            self.skip_ws();
            if self.peek() != Some(b'"') {
                let ch = self.peek().map(|b| b as char).unwrap_or('\0');
                return Err(JsonError::UnexpectedChar { at: self.pos, ch });
            }
            let key = self.parse_string()?;
            self.skip_ws();
            match self.bump() {
                Some(b':') => {}
                Some(other) => {
                    return Err(JsonError::UnexpectedChar {
                        at: self.pos - 1,
                        ch: other as char,
                    })
                }
                None => return Err(JsonError::UnexpectedEof),
            }
            let value = self.parse_value(depth + 1)?;
            // Duplicate keys: last value wins and keeps the first insertion
            // position, the same order/value semantics as Python ``json.loads``
            // (D-10: JSON-RPC frames must not mean different things to the
            // Rust MCP servers and the Python orchestrator).
            if let Some(&position) = index.get(&key) {
                entries[position].1 = value;
            } else {
                index.insert(key.clone(), entries.len());
                entries.push((key, value));
            }
            self.skip_ws();
            match self.bump() {
                Some(b',') => continue,
                Some(b'}') => return Ok(JsonValue::Object(entries)),
                Some(other) => {
                    return Err(JsonError::UnexpectedChar {
                        at: self.pos - 1,
                        ch: other as char,
                    })
                }
                None => return Err(JsonError::UnexpectedEof),
            }
        }
    }

    fn parse_array(&mut self, depth: usize) -> Result<JsonValue, JsonError> {
        if depth >= MAX_DEPTH {
            return Err(JsonError::DepthExceeded { at: self.pos });
        }
        self.bump(); // consume '['
        let mut items = Vec::new();
        self.skip_ws();
        if self.peek() == Some(b']') {
            self.bump();
            return Ok(JsonValue::Array(items));
        }
        loop {
            let value = self.parse_value(depth + 1)?;
            items.push(value);
            self.skip_ws();
            match self.bump() {
                Some(b',') => continue,
                Some(b']') => return Ok(JsonValue::Array(items)),
                Some(other) => {
                    return Err(JsonError::UnexpectedChar {
                        at: self.pos - 1,
                        ch: other as char,
                    })
                }
                None => return Err(JsonError::UnexpectedEof),
            }
        }
    }

    fn parse_string(&mut self) -> Result<String, JsonError> {
        self.bump(); // opening '"' (caller guarantees it)
        let mut out = String::new();
        loop {
            let b = self.bump().ok_or(JsonError::UnexpectedEof)?;
            match b {
                b'"' => return Ok(out),
                b'\\' => {
                    let esc = self.bump().ok_or(JsonError::UnexpectedEof)?;
                    match esc {
                        b'"' => out.push('"'),
                        b'\\' => out.push('\\'),
                        b'/' => out.push('/'),
                        b'b' => out.push('\u{0008}'),
                        b'f' => out.push('\u{000C}'),
                        b'n' => out.push('\n'),
                        b'r' => out.push('\r'),
                        b't' => out.push('\t'),
                        b'u' => out.push(self.parse_unicode_escape()?),
                        other => {
                            return Err(JsonError::InvalidEscape {
                                at: self.pos - 1,
                                ch: other as char,
                            })
                        }
                    }
                }
                0x00..=0x1F => return Err(JsonError::ControlCharInString { at: self.pos - 1 }),
                _ => {
                    // Raw UTF-8 sequence; input is a valid &str, so decode by width.
                    let start = self.pos - 1;
                    let end = start + utf8_len(b);
                    let chunk = self.bytes.get(start..end).ok_or(JsonError::UnexpectedEof)?;
                    let ch = std::str::from_utf8(chunk)
                        .ok()
                        .and_then(|s| s.chars().next())
                        .ok_or(JsonError::UnexpectedChar {
                            at: start,
                            ch: '\u{FFFD}',
                        })?;
                    out.push(ch);
                    self.pos = end;
                }
            }
        }
    }

    fn parse_unicode_escape(&mut self) -> Result<char, JsonError> {
        let at = self.pos;
        let hi = self.parse_hex4()?;
        // Combine UTF-16 surrogate pairs (e.g. \uD83D\uDC4D → U+1F44D).
        if (0xD800..=0xDBFF).contains(&hi) {
            if self.bump() != Some(b'\\') || self.bump() != Some(b'u') {
                return Err(JsonError::InvalidUnicodeEscape { at });
            }
            let lo = self.parse_hex4()?;
            if !(0xDC00..=0xDFFF).contains(&lo) {
                return Err(JsonError::InvalidUnicodeEscape { at });
            }
            let code = 0x10000 + (((hi as u32) - 0xD800) << 10) + ((lo as u32) - 0xDC00);
            return char::from_u32(code).ok_or(JsonError::InvalidUnicodeEscape { at });
        }
        if (0xDC00..=0xDFFF).contains(&hi) {
            // Lone low surrogate.
            return Err(JsonError::InvalidUnicodeEscape { at });
        }
        char::from_u32(hi as u32).ok_or(JsonError::InvalidUnicodeEscape { at })
    }

    fn parse_hex4(&mut self) -> Result<u16, JsonError> {
        let mut value: u16 = 0;
        for _ in 0..4 {
            let b = self.bump().ok_or(JsonError::UnexpectedEof)?;
            let digit = match b {
                b'0'..=b'9' => (b - b'0') as u16,
                b'a'..=b'f' => (b - b'a' + 10) as u16,
                b'A'..=b'F' => (b - b'A' + 10) as u16,
                _ => {
                    return Err(JsonError::InvalidUnicodeEscape { at: self.pos - 1 });
                }
            };
            value = value * 16 + digit;
        }
        Ok(value)
    }

    fn parse_number(&mut self) -> Result<JsonValue, JsonError> {
        let start = self.pos;
        // Take the maximal span of number characters, then grammar-check it.
        while matches!(
            self.peek(),
            Some(b'0'..=b'9' | b'-' | b'+' | b'.' | b'e' | b'E')
        ) {
            self.pos += 1;
        }
        let end = self.pos;
        let text = std::str::from_utf8(&self.bytes[start..end])
            .map_err(|_| JsonError::InvalidNumber { at: start })?;
        if !valid_number_grammar(text) {
            return Err(JsonError::InvalidNumber { at: start });
        }
        if text.contains('.') || text.contains('e') || text.contains('E') {
            let f: f64 = text
                .parse()
                .map_err(|_| JsonError::InvalidNumber { at: start })?;
            // Reject overflow to ±inf so every parsed value stays serializable
            // (to_string refuses non-finite floats with NonFiniteNumber).
            if !f.is_finite() {
                return Err(JsonError::InvalidNumber { at: start });
            }
            Ok(JsonValue::Number(JsonNumber::Float(f)))
        } else if let Ok(i) = text.parse::<i64>() {
            Ok(JsonValue::Number(JsonNumber::Int(i)))
        } else {
            // SIMPLIFICATION: integer outside i64 falls back to f64 (module docs).
            let f: f64 = text
                .parse()
                .map_err(|_| JsonError::InvalidNumber { at: start })?;
            if f.is_finite() {
                Ok(JsonValue::Number(JsonNumber::Float(f)))
            } else {
                Err(JsonError::InvalidNumber { at: start })
            }
        }
    }
}

fn utf8_len(first: u8) -> usize {
    match first {
        0x00..=0x7F => 1,
        0xC0..=0xDF => 2,
        0xE0..=0xEF => 3,
        _ => 4,
    }
}

fn valid_number_grammar(s: &str) -> bool {
    let b = s.as_bytes();
    let mut i = 0;
    if i < b.len() && b[i] == b'-' {
        i += 1;
    }
    if i >= b.len() {
        return false;
    }
    match b[i] {
        b'0' => i += 1,
        b'1'..=b'9' => {
            while i < b.len() && b[i].is_ascii_digit() {
                i += 1;
            }
        }
        _ => return false,
    }
    if i < b.len() && b[i] == b'.' {
        i += 1;
        let start = i;
        while i < b.len() && b[i].is_ascii_digit() {
            i += 1;
        }
        if i == start {
            return false;
        }
    }
    if i < b.len() && (b[i] == b'e' || b[i] == b'E') {
        i += 1;
        if i < b.len() && (b[i] == b'+' || b[i] == b'-') {
            i += 1;
        }
        let start = i;
        while i < b.len() && b[i].is_ascii_digit() {
            i += 1;
        }
        if i == start {
            return false;
        }
    }
    i == b.len()
}

fn write_value(value: &JsonValue, out: &mut String) -> Result<(), JsonError> {
    match value {
        JsonValue::Null => out.push_str("null"),
        JsonValue::Bool(true) => out.push_str("true"),
        JsonValue::Bool(false) => out.push_str("false"),
        JsonValue::Number(JsonNumber::Int(i)) => out.push_str(&i.to_string()),
        JsonValue::Number(JsonNumber::Float(f)) => {
            if !f.is_finite() {
                return Err(JsonError::NonFiniteNumber);
            }
            out.push_str(&format_float(*f));
        }
        JsonValue::String(s) => write_string(s, out),
        JsonValue::Array(items) => {
            out.push('[');
            for (i, item) in items.iter().enumerate() {
                if i > 0 {
                    out.push(',');
                }
                write_value(item, out)?;
            }
            out.push(']');
        }
        JsonValue::Object(entries) => {
            out.push('{');
            for (i, (key, item)) in entries.iter().enumerate() {
                if i > 0 {
                    out.push(',');
                }
                write_string(key, out);
                out.push(':');
                write_value(item, out)?;
            }
            out.push('}');
        }
    }
    Ok(())
}

/// Rust's shortest round-trip float display is valid JSON, but an integral
/// float would print as "1" and re-parse as an Int; append ".0" so the number
/// kind survives the round-trip.
fn format_float(f: f64) -> String {
    let mut s = f.to_string();
    if f.fract() == 0.0 && !s.contains('.') && !s.contains('e') && !s.contains('E') {
        s.push_str(".0");
    }
    s
}

fn write_string(s: &str, out: &mut String) {
    out.push('"');
    for ch in s.chars() {
        match ch {
            '"' => out.push_str("\\\""),
            '\\' => out.push_str("\\\\"),
            '\n' => out.push_str("\\n"),
            '\t' => out.push_str("\\t"),
            '\r' => out.push_str("\\r"),
            '\u{0008}' => out.push_str("\\b"),
            '\u{000C}' => out.push_str("\\f"),
            c if (c as u32) < 0x20 => out.push_str(&format!("\\u{:04x}", c as u32)),
            c => out.push(c),
        }
    }
    out.push('"');
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn roundtrip_escapes_and_unicode() {
        let original =
            "{\"s\":\"quote\\\" back\\\\ nl\\n tab\\t unicode caf\u{00E9} \u{2713} \\u0041\",\"n\":[1,-2.5,true,false,null]}";
        let value = parse(original).expect("valid JSON parses");
        let text = to_string(&value).expect("serializes");
        assert!(text.contains("\\\""), "escaped quote must appear: {text}");
        assert!(
            text.contains("\\\\"),
            "escaped backslash must appear: {text}"
        );
        assert!(text.contains("\\n"), "escaped newline must appear: {text}");
        assert!(text.contains("\\t"), "escaped tab must appear: {text}");
        assert_eq!(parse(&text).unwrap(), value, "round-trip must be exact");
    }

    #[test]
    fn surrogate_pair_roundtrip() {
        let value = parse(r#""\uD83D\uDC4D""#).expect("surrogate pair parses");
        assert_eq!(value, JsonValue::String("\u{1F44D}".to_owned()));
        let text = to_string(&value).unwrap();
        assert_eq!(parse(&text).unwrap(), value);
    }

    #[test]
    fn malformed_inputs_are_errors() {
        for bad in [
            r#""unterminated"#,
            r#""bad \x escape""#,
            r#""bad \u12G4""#,
            r#"[1,2,]"#,
            r#"{"a":1,}"#,
            r#"{"a" 1}"#,
            r#"01"#,
            r#"1.2.3"#,
            r#"-"#,
            r#"{"a":1} trailing"#,
            r#""\uD800 lone high surrogate""#,
            r#""\uDC00 lone low surrogate""#,
        ] {
            assert!(parse(bad).is_err(), "must be malformed: {bad}");
        }
    }

    #[test]
    fn depth_cap_is_enforced() {
        let input = format!("{}{}", "[".repeat(MAX_DEPTH + 1), "]".repeat(MAX_DEPTH + 1));
        assert!(matches!(
            parse(&input),
            Err(JsonError::DepthExceeded { .. })
        ));
    }

    #[test]
    fn number_kinds_survive_roundtrip() {
        for input in ["42", "-7", "1.5", "2.0", "1e3", "1E+2"] {
            let value = parse(input).unwrap();
            let text = to_string(&value).unwrap();
            assert_eq!(parse(&text).unwrap(), value, "{input} round-trips");
        }
    }
}
