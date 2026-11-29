//! Rust level 1 signature check on the cases of scripts/signature_diff.py: one case per line,
//! "<message hex> <signature hex> <public key hex>". Prints true or false per line.
use std::io::{self, BufRead, Write};
use uncode_level1::signature::ed25519_verify;

fn bytes(hex: &str) -> Vec<u8> {
    (0..hex.len()).step_by(2).map(|i| u8::from_str_radix(&hex[i..i + 2], 16).expect("hex")).collect()
}

fn main() {
    let out = io::stdout();
    let mut out = out.lock();
    for line in io::stdin().lock().lines() {
        let line = line.expect("a line");
        let parts: Vec<&str> = line.split_whitespace().collect();
        let (msg, sig, public) = (bytes(parts[0]), bytes(parts[1]), bytes(parts[2]));
        let ok = ed25519_verify(&public.try_into().expect("32 bytes"), &msg, &sig.try_into().expect("64 bytes"));
        writeln!(out, "{ok}").expect("write");
    }
}
