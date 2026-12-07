//! hash: a fingerprint of a value, 64 hex characters, the same for equal values and the same in
//! every language. SHA-256 over a canonical encoding (specs/level-0/hash/SPEC.md).
//!
//! Rust's standard library has no SHA-256, and this crate has no dependencies, so the function is
//! written out here and checked against the published "abc" vector.

use crate::is_type::Value;
use crate::valid_text::MAX_DEPTH;

const K: [u32; 64] = [
    0x428a2f98, 0x71374491, 0xb5c0fbcf, 0xe9b5dba5, 0x3956c25b, 0x59f111f1, 0x923f82a4, 0xab1c5ed5,
    0xd807aa98, 0x12835b01, 0x243185be, 0x550c7dc3, 0x72be5d74, 0x80deb1fe, 0x9bdc06a7, 0xc19bf174,
    0xe49b69c1, 0xefbe4786, 0x0fc19dc6, 0x240ca1cc, 0x2de92c6f, 0x4a7484aa, 0x5cb0a9dc, 0x76f988da,
    0x983e5152, 0xa831c66d, 0xb00327c8, 0xbf597fc7, 0xc6e00bf3, 0xd5a79147, 0x06ca6351, 0x14292967,
    0x27b70a85, 0x2e1b2138, 0x4d2c6dfc, 0x53380d13, 0x650a7354, 0x766a0abb, 0x81c2c92e, 0x92722c85,
    0xa2bfe8a1, 0xa81a664b, 0xc24b8b70, 0xc76c51a3, 0xd192e819, 0xd6990624, 0xf40e3585, 0x106aa070,
    0x19a4c116, 0x1e376c08, 0x2748774c, 0x34b0bcb5, 0x391c0cb3, 0x4ed8aa4a, 0x5b9cca4f, 0x682e6ff3,
    0x748f82ee, 0x78a5636f, 0x84c87814, 0x8cc70208, 0x90befffa, 0xa4506ceb, 0xbef9a3f7, 0xc67178f2,
];

/// SHA-256 of a byte string (FIPS 180-4).
pub fn sha256(data: &[u8]) -> [u8; 32] {
    let mut h: [u32; 8] = [
        0x6a09e667, 0xbb67ae85, 0x3c6ef372, 0xa54ff53a, 0x510e527f, 0x9b05688c, 0x1f83d9ab,
        0x5be0cd19,
    ];
    let mut msg = data.to_vec();
    msg.push(0x80);
    while msg.len() % 64 != 56 {
        msg.push(0);
    }
    msg.extend_from_slice(&((data.len() as u64) * 8).to_be_bytes());
    for block in msg.chunks(64) {
        let mut w = [0u32; 64];
        for (i, word) in block.chunks(4).enumerate() {
            w[i] = u32::from_be_bytes([word[0], word[1], word[2], word[3]]);
        }
        for i in 16..64 {
            let s0 = w[i - 15].rotate_right(7) ^ w[i - 15].rotate_right(18) ^ (w[i - 15] >> 3);
            let s1 = w[i - 2].rotate_right(17) ^ w[i - 2].rotate_right(19) ^ (w[i - 2] >> 10);
            w[i] = w[i - 16]
                .wrapping_add(s0)
                .wrapping_add(w[i - 7])
                .wrapping_add(s1);
        }
        let mut v = h;
        for i in 0..64 {
            let s1 = v[4].rotate_right(6) ^ v[4].rotate_right(11) ^ v[4].rotate_right(25);
            let ch = (v[4] & v[5]) ^ (!v[4] & v[6]);
            let t1 = v[7]
                .wrapping_add(s1)
                .wrapping_add(ch)
                .wrapping_add(K[i])
                .wrapping_add(w[i]);
            let s0 = v[0].rotate_right(2) ^ v[0].rotate_right(13) ^ v[0].rotate_right(22);
            let maj = (v[0] & v[1]) ^ (v[0] & v[2]) ^ (v[1] & v[2]);
            let t2 = s0.wrapping_add(maj);
            v = [
                t1.wrapping_add(t2),
                v[0],
                v[1],
                v[2],
                v[3].wrapping_add(t1),
                v[4],
                v[5],
                v[6],
            ];
        }
        for i in 0..8 {
            h[i] = h[i].wrapping_add(v[i]);
        }
    }
    let mut out = [0u8; 32];
    for (i, word) in h.iter().enumerate() {
        out[i * 4..i * 4 + 4].copy_from_slice(&word.to_be_bytes());
    }
    out
}

fn hex(bytes: &[u8]) -> String {
    bytes.iter().map(|b| format!("{b:02x}")).collect()
}

/// The exact decimal digits of a float that has no fractional part, at any size.
fn whole_digits(x: f64) -> String {
    let bits = x.to_bits();
    let exponent = ((bits >> 52) & 0x7ff) as i64;
    let fraction = bits & ((1u64 << 52) - 1);
    let (mantissa, power) = if exponent == 0 {
        (fraction, -1074)
    } else {
        (fraction | (1u64 << 52), exponent - 1075)
    };
    if mantissa == 0 {
        return "0".to_string();
    }
    let sign = if x < 0.0 { "-" } else { "" };
    if power <= 0 {
        let shifted = if -power >= 64 {
            0
        } else {
            mantissa >> (-power)
        };
        return format!("{sign}{shifted}");
    }
    // mantissa * 2^power, kept as decimal digits, least significant first
    let mut digits: Vec<u8> = mantissa
        .to_string()
        .bytes()
        .rev()
        .map(|d| d - b'0')
        .collect();
    for _ in 0..power {
        let mut carry = 0;
        for d in digits.iter_mut() {
            let doubled = *d * 2 + carry;
            *d = doubled % 10;
            carry = doubled / 10;
        }
        if carry > 0 {
            digits.push(carry);
        }
    }
    let text: String = digits.iter().rev().map(|d| (d + b'0') as char).collect();
    format!("{sign}{text}")
}

/// What `canonical` answers for a value nested deeper than `valid_text::MAX_DEPTH`.
pub const TOO_DEEP: &str = "hash: a value nested deeper than 200 lists and objects has no canonical encoding";

/// The canonical encoding of a value: equal values give equal bytes. A function has none, and
/// neither has a value nested deeper than `valid_text::MAX_DEPTH` lists, pairs and objects.
pub fn canonical(v: &Value) -> Result<Vec<u8>, String> {
    encoded(v, MAX_DEPTH)
}

/// `room`: how many more lists, pairs and objects may lie inside one another from here down.
/// (7 Dec 2026: there was no count, as in the other languages; a value nested deep enough ended
/// the process with a stack overflow.)
fn encoded(v: &Value, room: usize) -> Result<Vec<u8>, String> {
    if room == 0 && matches!(v, Value::List(_) | Value::Pair(..) | Value::Object(_)) {
        return Err(TOO_DEEP.to_string());
    }
    Ok(match v {
        Value::Nothing => b"n".to_vec(),
        Value::Bool(b) => {
            if *b {
                b"t".to_vec()
            } else {
                b"f".to_vec()
            }
        }
        Value::Number(x) => {
            if x.is_nan() {
                b"dnan".to_vec()
            } else if x.is_infinite() {
                if *x > 0.0 {
                    b"dinf".to_vec()
                } else {
                    b"d-inf".to_vec()
                }
            } else if *x == x.floor() {
                format!("di{}", whole_digits(*x)).into_bytes()
            } else {
                format!("dx{:016x}", x.to_bits()).into_bytes()
            }
        }
        Value::Str(s) => {
            let mut out = format!("s{}:", s.len()).into_bytes();
            out.extend_from_slice(s.as_bytes());
            out
        }
        Value::List(items) => {
            let mut out = format!("l{}:", items.len()).into_bytes();
            for item in items {
                out.extend(encoded(item, room - 1)?);
            }
            out
        }
        Value::Pair(a, b) => {
            let mut out = b"p".to_vec();
            out.extend(encoded(a, room - 1)?);
            out.extend(encoded(b, room - 1)?);
            out
        }
        Value::Object(map) => {
            let mut out = format!("o{}:", map.len()).into_bytes();
            for (key, value) in map {
                out.extend(encoded(&Value::Str(key.clone()), room)?);
                out.extend(encoded(value, room - 1)?);
            }
            out
        }
        Value::Function => return Err("hash: a function has no canonical encoding".to_string()),
    })
}

/// The SHA-256 fingerprint of a value: 64 lowercase hex characters.
pub fn hash(v: &Value) -> Result<String, String> {
    Ok(hex(&sha256(&canonical(v)?)))
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::collections::BTreeMap;

    fn n(x: f64) -> Value {
        Value::Number(x)
    }
    fn s(x: &str) -> Value {
        Value::Str(x.to_string())
    }
    fn l(items: Vec<Value>) -> Value {
        Value::List(items)
    }
    fn o(fields: Vec<(&str, Value)>) -> Value {
        Value::Object(
            fields
                .into_iter()
                .map(|(k, v)| (k.to_string(), v))
                .collect::<BTreeMap<_, _>>(),
        )
    }

    #[test]
    fn s5_sha256_of_abc_and_of_nothing() {
        assert_eq!(
            hex(&sha256(b"abc")),
            "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"
        );
        assert_eq!(
            hex(&sha256(b"")),
            "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"
        );
        assert_eq!(hex(&sha256(&[b'a'; 1000])).len(), 64);
    }

    #[test]
    fn s6_shared_vectors() {
        let vectors: Vec<(&str, Value, &str)> = vec![
            (
                "nothing",
                Value::Nothing,
                "1b16b1df538ba12dc3f97edbb85caa7050d46c148134290feba80f8236c83db9",
            ),
            (
                "true",
                Value::Bool(true),
                "e3b98a4da31a127d4bde6e43033f66ba274cab0eb7eb1c70ec41402bf6273dd8",
            ),
            (
                "false",
                Value::Bool(false),
                "252f10c83610ebca1a059c0bae8255eba2f95be4d1d7bcfa89d7248a82d9f111",
            ),
            (
                "0",
                n(0.0),
                "594cdd4d44336a3b3af1162fc497a9212f155694ba57f07e9ea518277c54e6c9",
            ),
            (
                "1",
                n(1.0),
                "612223e1497fdc9a85bfb92bfc9fb26c02cd58c3598d956d207386ea77ca1027",
            ),
            (
                "-1",
                n(-1.0),
                "7eadebe40c38c0aa8e4932b8a83b2dbcc47dfc30ec4e8a3e50e5eeed4e149921",
            ),
            (
                "1.0",
                n(1.0),
                "612223e1497fdc9a85bfb92bfc9fb26c02cd58c3598d956d207386ea77ca1027",
            ),
            (
                "-0.0",
                n(-0.0),
                "594cdd4d44336a3b3af1162fc497a9212f155694ba57f07e9ea518277c54e6c9",
            ),
            (
                "0.5",
                n(0.5),
                "41c49501208f08286c5ccc26f6446c38ac83002cf6e984dfb13d97008ba9761f",
            ),
            (
                "-2.5",
                n(-2.5),
                "9b8d474243120232ea589f07c8a547e81c843a3d46ff30c404511c1d9e126119",
            ),
            (
                "nan",
                n(f64::NAN),
                "bbec6ee580df2035986c9efb13e0bb1cd3dd46781ba11dd2f86af29abf88ec38",
            ),
            (
                "inf",
                n(f64::INFINITY),
                "c5b0c71bd7997d9698ae1436cba567e54c7fd1a2be449fed468c7c83576589a8",
            ),
            (
                "-inf",
                n(f64::NEG_INFINITY),
                "3a6f3154f0c7261706bf44ea4b21886822961425cdbb23e1f601492cc34f3be6",
            ),
            (
                "2^53",
                n(9007199254740992.0),
                "9178a7eb4d6185b311ac02e50d0f5c9bb0df22a319cede0a7223b1496b0a9a82",
            ),
            (
                "1e300",
                n(1e300),
                "d893d209719d8cb003b8c679220b12d30f000b9844ec3087d4e819a949684031",
            ),
            (
                "empty text",
                s(""),
                "fb912574cecad54c6a0bc75b46172350b6374929d602d5fbcb4ca0ec831fd532",
            ),
            (
                "a",
                s("a"),
                "e34d1fb77f49bbb61fc021a215de81cfc20d1bc08b902d51638e62ddd44e50eb",
            ),
            (
                "e acute",
                s("\u{e9}"),
                "0566c2f70ee0c7b722fdbd0dae5e0e79e0e84ab169d7956b688da7823e471650",
            ),
            (
                "emoji",
                s("\u{1F600}"),
                "81509bcc027debace3d85bf16263e065852bf1b58825c19c0a06e04a88d63a24",
            ),
            (
                "empty list",
                l(vec![]),
                "0db2e8105005bd716261bab87ab0dafb638c42e4ff9c41bec5c39a735053dfc8",
            ),
            (
                "mixed list",
                l(vec![n(1.0), s("a"), Value::Nothing]),
                "1f5592de1caf1a767db39d3cd59ac007c377f86abd5671fc62aed1485a870e41",
            ),
            (
                "empty object",
                o(vec![]),
                "6ca6486412ffd97e14bd93d83faa44cc5b39ddf8a945875c3dc9192193db2bad",
            ),
            (
                "object",
                o(vec![("b", n(1.0)), ("a", l(vec![Value::Bool(true)]))]),
                "b723bf4f504f78728c9554c8de65acfd4a207e1245f04cde0f5ae5efa11dfec2",
            ),
            (
                "nested",
                o(vec![
                    ("k", l(vec![o(vec![("x", n(0.5))]), l(vec![])])),
                    ("\u{1F600}", s("\u{FF61}")),
                ]),
                "ae58d9582bfd88f9e0ebe68460b55a9db4a4511a39534f25986e6b627dae4d66",
            ),
        ];
        for (name, value, want) in vectors {
            let got = hash(&value).unwrap();
            assert_eq!(got, want, "vector {name}");
            assert_eq!(got, hash(&value).unwrap(), "deterministic {name}");
            assert!(
                got.len() == 64
                    && got
                        .chars()
                        .all(|c| c.is_ascii_hexdigit() && !c.is_ascii_uppercase())
            );
        }
    }

    #[test]
    fn s2_respects_equals() {
        assert_eq!(hash(&n(0.0)).unwrap(), hash(&n(-0.0)).unwrap());
        assert_eq!(hash(&n(f64::NAN)).unwrap(), hash(&n(f64::NAN)).unwrap());
        assert_eq!(
            hash(&o(vec![("a", n(1.0)), ("b", n(2.0))])).unwrap(),
            hash(&o(vec![("b", n(2.0)), ("a", n(1.0))])).unwrap()
        );
    }

    #[test]
    fn whole_floats_keep_every_digit() {
        assert_eq!(whole_digits(1152921504606846976.0), "1152921504606846976");
        assert_eq!(whole_digits(-3.0), "-3");
        assert_eq!(whole_digits(-0.0), "0");
    }

    #[test]
    fn different_values_differ_and_a_function_has_no_hash() {
        assert_ne!(hash(&Value::Bool(true)).unwrap(), hash(&n(1.0)).unwrap());
        assert_ne!(hash(&s("1")).unwrap(), hash(&n(1.0)).unwrap());
        assert_ne!(hash(&l(vec![])).unwrap(), hash(&o(vec![])).unwrap());
        assert_ne!(
            hash(&l(vec![s("ab")])).unwrap(),
            hash(&l(vec![s("a"), s("b")])).unwrap()
        );
        assert!(hash(&Value::Function).is_err());
    }

    fn nested(depth: usize, leaf: Value, objects: bool) -> Value {
        (0..depth).fold(leaf, |v, _| if objects { Value::Object([("k".to_string(), v)].into()) } else { Value::List(vec![v]) })
    }

    #[test]
    fn a_value_nested_up_to_the_limit_has_a_hash() {
        // 7 Dec 2026; shared vectors: the same in Python, TypeScript and Go
        let a = || Value::Str("a".into());
        assert_eq!(hash(&nested(200, a(), false)).unwrap(), "b2ed7a62a3d47f48570ff6dc5c5d731f1f9dbd31aa0956ba53b8da680e167e1b");
        assert_eq!(hash(&nested(200, a(), true)).unwrap(), "ee41e890d3f3595955b6183ae04b06d5c96dfb43a0174de07b6d7e3c086da22d");
        assert_eq!(hash(&nested(199, Value::List(vec![]), false)).unwrap(), "691dcd5da5ba0394ba9cd31027d61e7d1d78ff280457c6b10a87b1233ceae73e");
    }

    #[test]
    fn a_value_nested_deeper_than_the_limit_is_refused() {
        // (a Rust value frees itself level by level, so the test stays at 1001 levels)
        for depth in [201, 202, 480, 600, 1001] {
            for v in [nested(depth, Value::Str("a".into()), false), nested(depth, Value::Nothing, true), nested(depth - 1, Value::List(vec![]), false)] {
                assert_eq!(hash(&v), Err(TOO_DEEP.to_string()));
            }
        }
        let pairs = (0..201).fold(Value::Nothing, |v, _| Value::Pair(Box::new(Value::Nothing), Box::new(v)));
        assert_eq!(hash(&pairs), Err(TOO_DEEP.to_string()));
        assert!(TOO_DEEP.contains(&crate::valid_text::MAX_DEPTH.to_string()));
    }
}
