//! signature: sign a value with a secret key; anyone with the matching public key can check it,
//! and cannot forge it. Ed25519 (RFC 8032) over the level 0 hash of the value
//! (specs/level-1/signature/SPEC.md).
//!
//! Rust's standard library has no Ed25519 and this workspace takes no dependencies, so it is
//! written out here in the plainest way: 256-bit numbers as four words, multiplication by
//! doubling. It is slow and not constant time. That is fine for checking signatures, which uses
//! only public data; for signing with a key that matters, use a vetted crate.

use crate::sha512::sha512;
use std::cmp::Ordering;
use uncode_level0::hash::hash;
use uncode_level0::is_type::Value;

type U = [u64; 4];
type Point = (U, U, U, U); // extended coordinates X, Y, Z, T

const P: U = [0xffff_ffff_ffff_ffed, u64::MAX, u64::MAX, 0x7fff_ffff_ffff_ffff];
const L: U = [0x5812_631a_5cf5_d3ed, 0x14de_f9de_a2f7_9cd6, 0, 0x1000_0000_0000_0000];
const P_MINUS_2: U = [0xffff_ffff_ffff_ffeb, u64::MAX, u64::MAX, 0x7fff_ffff_ffff_ffff];
const P_PLUS_3_OVER_8: U = [0xffff_ffff_ffff_fffe, u64::MAX, u64::MAX, 0x0fff_ffff_ffff_ffff];
const P_MINUS_1_OVER_4: U = [0xffff_ffff_ffff_fffb, u64::MAX, u64::MAX, 0x1fff_ffff_ffff_ffff];
const ZERO: U = [0; 4];
const ONE: U = [1, 0, 0, 0];

fn small(x: u64) -> U {
    [x, 0, 0, 0]
}
fn cmp(a: &U, b: &U) -> Ordering {
    for i in (0..4).rev() {
        if a[i] != b[i] {
            return a[i].cmp(&b[i]);
        }
    }
    Ordering::Equal
}
fn add_raw(a: &U, b: &U) -> (U, bool) {
    let (mut out, mut carry) = ([0u64; 4], false);
    for i in 0..4 {
        let (s, c1) = a[i].overflowing_add(b[i]);
        let (s, c2) = s.overflowing_add(carry as u64);
        out[i] = s;
        carry = c1 || c2;
    }
    (out, carry)
}
fn sub_raw(a: &U, b: &U) -> U {
    let (mut out, mut borrow) = ([0u64; 4], false);
    for i in 0..4 {
        let (d, b1) = a[i].overflowing_sub(b[i]);
        let (d, b2) = d.overflowing_sub(borrow as u64);
        out[i] = d;
        borrow = b1 || b2;
    }
    out
}
/// a + b mod m, for a, b < m.
fn addm(a: &U, b: &U, m: &U) -> U {
    let (s, carry) = add_raw(a, b);
    if carry || cmp(&s, m) != Ordering::Less {
        sub_raw(&s, m)
    } else {
        s
    }
}
fn subm(a: &U, b: &U, m: &U) -> U {
    if cmp(a, b) != Ordering::Less {
        sub_raw(a, b)
    } else {
        sub_raw(m, &sub_raw(b, a))
    }
}
fn bit(a: &U, i: usize) -> bool {
    (a[i / 64] >> (i % 64)) & 1 == 1
}
/// a * b mod m, by doubling.
fn mulm(a: &U, b: &U, m: &U) -> U {
    let mut r = ZERO;
    for i in (0..256).rev() {
        r = addm(&r, &r, m);
        if bit(b, i) {
            r = addm(&r, a, m);
        }
    }
    r
}
fn powm(a: &U, e: &U, m: &U) -> U {
    let mut r = ONE;
    for i in (0..256).rev() {
        r = mulm(&r, &r, m);
        if bit(e, i) {
            r = mulm(&r, a, m);
        }
    }
    r
}
/// A little-endian number of any length, reduced mod m.
fn reduce(bytes: &[u8], m: &U) -> U {
    let mut r = ZERO;
    for &byte in bytes.iter().rev() {
        for _ in 0..8 {
            r = addm(&r, &r, m);
        }
        r = addm(&r, &reduce_small(byte as u64, m), m);
    }
    r
}
fn reduce_small(x: u64, _m: &U) -> U {
    small(x) // every modulus here is far above 255
}
fn from_le(bytes: &[u8]) -> U {
    let mut out = [0u64; 4];
    for i in 0..4 {
        out[i] = u64::from_le_bytes(bytes[i * 8..i * 8 + 8].try_into().unwrap());
    }
    out
}
fn to_le(a: &U) -> [u8; 32] {
    let mut out = [0u8; 32];
    for i in 0..4 {
        out[i * 8..i * 8 + 8].copy_from_slice(&a[i].to_le_bytes());
    }
    out
}

fn fmul(a: &U, b: &U) -> U {
    mulm(a, b, &P)
}
fn finv(a: &U) -> U {
    powm(a, &P_MINUS_2, &P)
}
fn d() -> U {
    // -121665 / 121666
    fmul(&subm(&ZERO, &small(121665), &P), &finv(&small(121666)))
}

fn recover_x(y: &U, sign: bool) -> Option<U> {
    if cmp(y, &P) != Ordering::Less {
        return None;
    }
    let yy = fmul(y, y);
    let x2 = fmul(&subm(&yy, &ONE, &P), &finv(&addm(&fmul(&d(), &yy), &ONE, &P)));
    if x2 == ZERO {
        return if sign { None } else { Some(ZERO) };
    }
    let mut x = powm(&x2, &P_PLUS_3_OVER_8, &P);
    if fmul(&x, &x) != x2 {
        x = fmul(&x, &powm(&small(2), &P_MINUS_1_OVER_4, &P));
    }
    if fmul(&x, &x) != x2 {
        return None;
    }
    if (x[0] & 1 == 1) != sign {
        x = subm(&ZERO, &x, &P);
    }
    Some(x)
}

fn base() -> Point {
    let y = fmul(&small(4), &finv(&small(5)));
    let x = recover_x(&y, false).expect("the base point exists");
    (x, y, ONE, fmul(&x, &y))
}

fn padd(a: &Point, b: &Point, d2: &U) -> Point {
    let aa = fmul(&subm(&a.1, &a.0, &P), &subm(&b.1, &b.0, &P));
    let bb = fmul(&addm(&a.1, &a.0, &P), &addm(&b.1, &b.0, &P));
    let cc = fmul(&fmul(&a.3, &b.3), d2);
    let zz = fmul(&a.2, &b.2);
    let dd = addm(&zz, &zz, &P);
    let (e, f, g, h) = (subm(&bb, &aa, &P), subm(&dd, &cc, &P), addm(&dd, &cc, &P), addm(&bb, &aa, &P));
    (fmul(&e, &f), fmul(&g, &h), fmul(&f, &g), fmul(&e, &h))
}

fn pmul(s: &U, p: &Point) -> Point {
    let dv = d();
    let d2 = addm(&dv, &dv, &P);
    let (mut q, mut p) = ((ZERO, ONE, ONE, ZERO), *p);
    for i in 0..256 {
        if bit(s, i) {
            q = padd(&q, &p, &d2);
        }
        p = padd(&p, &p, &d2);
    }
    q
}

fn same(a: &Point, b: &Point) -> bool {
    fmul(&a.0, &b.2) == fmul(&b.0, &a.2) && fmul(&a.1, &b.2) == fmul(&b.1, &a.2)
}

fn compress(p: &Point) -> [u8; 32] {
    let zinv = finv(&p.2);
    let (x, y) = (fmul(&p.0, &zinv), fmul(&p.1, &zinv));
    let mut out = to_le(&y);
    out[31] |= ((x[0] & 1) as u8) << 7;
    out
}

fn decompress(bytes: &[u8]) -> Option<Point> {
    let mut y = from_le(bytes);
    let sign = y[3] >> 63 == 1;
    y[3] &= 0x7fff_ffff_ffff_ffff;
    let x = recover_x(&y, sign)?;
    Some((x, y, ONE, fmul(&x, &y)))
}

/// The secret scalar (reduced mod L, which gives the same point) and the prefix.
fn expand(secret: &[u8; 32]) -> (U, [u8; 32]) {
    let h = sha512(secret);
    let mut a = [0u8; 32];
    a.copy_from_slice(&h[..32]);
    a[0] &= 248;
    a[31] &= 127;
    a[31] |= 64;
    let mut prefix = [0u8; 32];
    prefix.copy_from_slice(&h[32..]);
    (reduce(&a, &L), prefix)
}

fn h_mod_l(parts: &[&[u8]]) -> U {
    reduce(&sha512(&parts.concat()), &L)
}

pub fn ed25519_public(secret: &[u8; 32]) -> [u8; 32] {
    compress(&pmul(&expand(secret).0, &base()))
}

pub fn ed25519_sign(secret: &[u8; 32], msg: &[u8]) -> [u8; 64] {
    let (a, prefix) = expand(secret);
    let b = base();
    let public = compress(&pmul(&a, &b));
    let r = h_mod_l(&[&prefix, msg]);
    let rs = compress(&pmul(&r, &b));
    let s = addm(&r, &mulm(&h_mod_l(&[&rs, &public, msg]), &a, &L), &L);
    let mut out = [0u8; 64];
    out[..32].copy_from_slice(&rs);
    out[32..].copy_from_slice(&to_le(&s));
    out
}

pub fn ed25519_verify(public: &[u8; 32], msg: &[u8], sig: &[u8; 64]) -> bool {
    let (Some(a), Some(r)) = (decompress(public), decompress(&sig[..32])) else { return false };
    // A public key of small order is refused: with one, a fixed signature (R the neutral point,
    // S = 0) passes for many messages, so an approver listed with such a key (the all-zero key
    // included) could be impersonated. Added 29 Nov 2026, as in Python, TypeScript and Go.
    if same(&pmul(&small(8), &a), &(ZERO, ONE, ONE, ZERO)) {
        return false;
    }
    let s = from_le(&sig[32..]);
    if cmp(&s, &L) != Ordering::Less {
        return false;
    }
    let dv = d();
    let d2 = addm(&dv, &dv, &P);
    let k = h_mod_l(&[&sig[..32], public, msg]);
    same(&pmul(&s, &base()), &padd(&r, &pmul(&k, &a), &d2))
}

fn unhex<const N: usize>(text: &str) -> Option<[u8; N]> {
    let b = text.as_bytes();
    if b.len() != 2 * N || !b.iter().all(|c| c.is_ascii_digit() || (b'a'..=b'f').contains(c)) {
        return None;
    }
    let mut out = [0u8; N];
    for i in 0..N {
        out[i] = u8::from_str_radix(&text[2 * i..2 * i + 2], 16).ok()?;
    }
    Some(out)
}
fn hex(bytes: &[u8]) -> String {
    bytes.iter().map(|b| format!("{b:02x}")).collect()
}

const BAD_SECRET: &str = "signature: a secret key is 64 hex characters";

pub fn public_key(secret_hex: &str) -> Result<String, String> {
    Ok(hex(&ed25519_public(&unhex::<32>(secret_hex).ok_or(BAD_SECRET)?)))
}

/// Sign a value: Ed25519 over its level 0 hash, as 64 ASCII characters.
pub fn sign(value: &Value, secret_hex: &str) -> Result<String, String> {
    let secret = unhex::<32>(secret_hex).ok_or(BAD_SECRET)?;
    Ok(hex(&ed25519_sign(&secret, hash(value)?.as_bytes())))
}

/// True only when the signature was made over this value with the secret key of this public key.
/// Anything malformed is false, never an error.
pub fn verify(value: &Value, signature_hex: &str, public_hex: &str) -> bool {
    match (unhex::<64>(signature_hex), unhex::<32>(public_hex), hash(value)) {
        (Some(sig), Some(public), Ok(h)) => ed25519_verify(&public, h.as_bytes(), &sig),
        _ => false,
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::collections::BTreeMap;

    // RFC 8032, section 7.1, tests 1 and 2. These keys are public test keys, not secrets.
    const SK: &str = "9d61b19deffd5a60ba844af492ec2cc44449c5697b326919703bac031cae7f60";
    const PK: &str = "d75a980182b10ab7d54bfed3c964073a0ee172f3daa62325af021a68f707511a";
    const SK2: &str = "4ccd089b28ff96da9db6c346ec114e0f5b8a319f35aba624da8cf6ed4fb8a6fb";
    const PK2: &str = "3d4017c3e843895a92b70aa74d1b7ebc9c982ccf2ec4968cc0cd55f12af4660c";
    const SIG_A: &str = "65bbff138b20f7558b31dbc75d90ae68d51fb5f39bbd0d25724929ef509658b25ce917a76a9c5585efab0d193c2d1c9127eacd3af0c88d184a1fc2ec61e6a708";
    const SIG_OBJ: &str = "732355f894353da179584f13094ad323d063498542ee30ec6beda6b4982cb27c2c493d58eeb548cb221a7df23de0cf94fd07968aea6373d86c620362e6c76508";

    fn s(x: &str) -> Value {
        Value::Str(x.to_string())
    }
    fn who(x: &str) -> Value {
        Value::Object(BTreeMap::from([("who".to_string(), s(x))]))
    }
    fn flip(h: &str, i: usize) -> String {
        let c = if &h[i..i + 1] == "0" { "1" } else { "0" };
        format!("{}{}{}", &h[..i], c, &h[i + 1..])
    }

    #[test]
    fn rfc_8032_vectors() {
        assert_eq!(public_key(SK).unwrap(), PK);
        assert_eq!(hex(&ed25519_sign(&unhex(SK).unwrap(), b"")), "e5564300c360ac729086e2cc806e828a84877f1eb8e5d974d873e065224901555fb8821590a33bacc61e39701cf9b46bd25bf5f0595bbe24655141438e7a100b");
        assert_eq!(public_key(SK2).unwrap(), PK2);
        assert_eq!(hex(&ed25519_sign(&unhex(SK2).unwrap(), &[0x72])), "92a009a9f0d4cab8720e820b5f642540a2b27b5416503f8fb3762223ebdb69da085ac1e43e15996e458f3613d0f11d8c387b2eaeb4302aeeb00d291612bb0c00");
    }

    #[test]
    fn shared_vectors() {
        assert_eq!(sign(&s("a"), SK).unwrap(), SIG_A);
        assert_eq!(sign(&who("person:ana"), SK).unwrap(), SIG_OBJ);
    }

    #[test]
    fn a_good_signature_checks_out_and_nothing_else_does() {
        assert!(verify(&s("a"), SIG_A, PK) && verify(&who("person:ana"), SIG_OBJ, PK));
        assert!(!verify(&s("b"), SIG_A, PK) && !verify(&s("a"), SIG_A, PK2) && !verify(&who("person:eve"), SIG_OBJ, PK));
        for i in [0, 31, 63, 64, 100, 127] {
            assert!(!verify(&s("a"), &flip(SIG_A, i), PK), "a signature changed at {i} was accepted");
        }
    }

    #[test]
    fn malformed_input_is_false_and_a_bad_secret_is_an_error() {
        let upper = SIG_A.to_uppercase();
        let ff = "ff".repeat(32);
        assert!(!verify(&s("a"), "", PK) && !verify(&s("a"), SIG_A, "") && !verify(&s("a"), &upper, PK));
        assert!(!verify(&s("a"), SIG_A, &ff) && !verify(&Value::Function, SIG_A, PK));
        assert!(sign(&s("a"), "abc").is_err() && sign(&Value::Function, SK).is_err());
    }
}

#[cfg(test)]
mod small_order_tests {
    use super::*;

    // The shared list: specs/level-1/signature/small-order-keys.json (added 29 Nov 2026).
    const SHARED: &str = include_str!("../../../../specs/level-1/signature/small-order-keys.json");

    fn hex32(h: &str) -> [u8; 32] {
        let mut out = [0u8; 32];
        for i in 0..32 {
            out[i] = u8::from_str_radix(&h[2 * i..2 * i + 2], 16).unwrap();
        }
        out
    }

    #[test]
    fn every_small_order_key_is_refused() {
        let keys: Vec<&str> = SHARED.split('"').filter(|t| t.len() == 64 && t.bytes().all(|c| c.is_ascii_hexdigit())).collect();
        assert_eq!(keys.len(), 14);
        let mut forged = [0u8; 64];
        forged[0] = 1;
        for key in keys {
            let pk = hex32(key);
            for i in 0..40u8 {
                assert!(!ed25519_verify(&pk, &[b'm', i], &forged), "forged accepted for {key}");
            }
        }
    }

    // Edge cases, the same verdict in every language (specs/level-1/signature/edge-signatures.json).
    const EDGE: &str = include_str!("../../../../specs/level-1/signature/edge-signatures.json");

    #[test]
    fn edge_signatures_get_the_shared_verdict() {
        let mut seen = 0;
        for block in EDGE.split("\"name\"").skip(1) {
            let field = |k: &str| block.split(&format!("\"{k}\": \"")).nth(1).and_then(|r| r.split('"').next()).unwrap_or("");
            let valid = block.contains("\"valid\": true");
            let (public, sig) = (field("public"), field("signature"));
            assert_eq!(verify(&Value::Str("approve wire 9000".into()), sig, public), valid, "{}", block.split('"').nth(1).unwrap_or(""));
            seen += 1;
        }
        assert_eq!(seen, 5);
    }
}
