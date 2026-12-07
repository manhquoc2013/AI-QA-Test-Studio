//! AC-4 / AC-5 — pinned SHA-256 vectors for the hand-written FIPS 180-4 digest
//! (QA-owned acceptance cases, wave 2).

use qa_core_py::sha256::{sha256, sha256_hex};

const EMPTY: &str = "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855";
const ABC: &str = "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad";
const NIST_56B: &str = "248d6a61d20638b8e5c026930c3e6039a33ce45964ff2167f6ecedd419db06c1";

#[test]
fn sha256_empty_and_abc_pinned_vectors() {
    assert_eq!(sha256_hex(b""), EMPTY);
    assert_eq!(sha256_hex(b"abc"), ABC);
    assert_eq!(sha256(b"").len(), 32, "digest must be 32 bytes");
    assert_ne!(sha256(b""), sha256(b"abc"), "distinct inputs must differ");
}

#[test]
fn sha256_nist_two_block_vector() {
    // 56 bytes: crosses the single-block boundary, exercising padding (0x80 +
    // zero fill + 64-bit bit length) and block chaining (AC-5).
    let input = b"abcdbcdecdefdefgefghfghighijhijkijkljklmklmnlmnomnopnopq";
    assert_eq!(input.len(), 56);
    assert_eq!(sha256_hex(input), NIST_56B);
}
