"""Compare level 1 signature verify in Python, lunna, TypeScript, Go and Rust on crafted Ed25519 cases.

Besides good signatures and random damage, the cases are the ones known to split Ed25519
implementations: S not reduced below L, R written in a non-canonical way (y + p, or x = 0 with
the sign bit set), R the neutral point, R or the public key with a small-order part added (which a
check that multiplies by 8 accepts and one that does not refuses). Every language must give the
same answer; the reference is the plain RFC 8032 check with canonical encodings required.

    python3 scripts/signature_diff.py [cases] [seed]        node, go and cargo when present
"""
import importlib.util
import json
import os
import random
import shutil
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


SIG = load("signature_sd", os.path.join(ROOT, "implementations", "python", "level-1", "signature", "__init__.py"))
P, L = SIG._P, SIG._L
# A point of order 8 (y from the small-order list, x recovered). An R of large order cannot be
# written a second way (only y below 19 has a second encoding, y + p), so the non-canonical R cases
# use the neutral point: y = p + 1, and x = 0 with the sign bit set.
T8 = None
for y in SIG._SMALL_ORDER_Y:
    x = SIG._recover_x(y, 0)
    if x is not None and y not in (0, 1, P - 1):
        T8 = (x, y, 1, x * y % P)
        break
IDENTITY = (0, 1, 1, 0)


def enc(point):
    return SIG._compress(point)


def k_of(r_enc, pub, msg):
    return SIG._h(r_enc, pub, msg) % L


def case(rng, n):
    secret = rng.getrandbits(256).to_bytes(32, "big")
    a, prefix = SIG._expand(secret)
    A = SIG._mul(a, SIG._B)
    pub = enc(A)
    value = rng.choice(["approve wire 7", {"amount": 80, "to": "c-220"}, ["a", 1], "x" * rng.randint(0, 40)])
    msg = SIG.message_of(value)
    r = rng.randrange(1, L)
    kind = rng.choice(["good", "good", "flip", "s_plus_l", "r_identity", "r_identity_noncanon",
                       "r_negzero", "r_mixed", "a_mixed", "a_mixed", "s_big", "malformed"])
    if kind == "malformed":
        good = SIG.ed25519_sign(secret, msg).hex()
        how = rng.choice(["upper", "nonhex", "newline", "short", "pub_upper", "space"])
        sig_hex, pub_hex = good, pub.hex()
        if how == "upper":
            sig_hex = good.upper()
        elif how == "nonhex":
            i = rng.randrange(128)
            sig_hex = good[:i] + rng.choice("gzG ,x") + good[i + 1:]
        elif how == "newline":
            sig_hex = good[:-1] + "\n"
        elif how == "short":
            sig_hex = good[:-2]
        elif how == "pub_upper":
            pub_hex = pub_hex.upper()
        else:
            pub_hex = " " + pub_hex[1:]
        return {"kind": kind, "value": value, "sig": sig_hex, "pub": pub_hex}
    if kind in ("good", "flip", "s_plus_l", "s_big"):
        sig = SIG.ed25519_sign(secret, msg)
        if kind == "flip":
            i = rng.randrange(64)
            sig = sig[:i] + bytes([sig[i] ^ (1 << rng.randrange(8))]) + sig[i + 1:]
        elif kind == "s_plus_l":
            s = int.from_bytes(sig[32:], "little") + L
            sig = sig[:32] + s.to_bytes(32, "little")
        elif kind == "s_big":
            sig = sig[:32] + (int.from_bytes(sig[32:], "little") + L * rng.randint(2, 15)).to_bytes(32, "little")
    elif kind.startswith("r_identity") or kind == "r_negzero":
        r_enc = {"r_identity": (1).to_bytes(32, "little"), "r_identity_noncanon": (P + 1).to_bytes(32, "little"),
                 "r_negzero": ((1 << 255) | 1).to_bytes(32, "little")}[kind]
        s = k_of(r_enc, pub, msg) * a % L  # [S]B = 0 + [k]A
        sig = r_enc + s.to_bytes(32, "little")
    elif kind == "r_mixed":
        R = SIG._add(SIG._mul(r, SIG._B), T8)
        r_enc = enc(R)
        sig = r_enc + ((r + k_of(r_enc, pub, msg) * a) % L).to_bytes(32, "little")
    else:  # a_mixed: the public key with an order-8 part; one message in eight passes a check without the 8
        A2 = SIG._add(A, T8)
        pub = enc(A2)
        R = SIG._mul(r, SIG._B)
        r_enc = enc(R)
        sig = r_enc + ((r + k_of(r_enc, pub, msg) * a) % L).to_bytes(32, "little")
    return {"kind": kind, "value": value, "sig": sig.hex(), "pub": pub.hex()}


def run_other(cmd, cwd, cases):
    p = subprocess.run(cmd, cwd=cwd, input=json.dumps(cases), capture_output=True, text=True, timeout=1800)
    if p.returncode != 0:
        sys.exit("%s failed:\n%s" % (" ".join(cmd), (p.stdout + p.stderr)[-2000:]))
    return json.loads(p.stdout)


def run_rust(cases):
    rust = os.path.join(ROOT, "implementations", "rust")
    build = subprocess.run(["cargo", "build", "-q", "--example", "signature_diff", "-p", "uncode-level1"], cwd=rust,
                           capture_output=True, text=True, timeout=1800)
    if build.returncode != 0:
        sys.exit("the Rust driver did not build:\n" + build.stderr[-2000:])
    # Rust gets the message (the 64 hash characters), not the value: hashing is compared in hash_diff.py
    # Rust reads hex itself only through verify, which takes a value; the driver gets bytes, so a
    # malformed case is answered by Rust's own hex check here
    def rust_hex(text, size):
        ok = len(text) == 2 * size and all(ch in "0123456789abcdef" for ch in text)
        return text if ok else None
    lines, skip = [], []
    for i, c in enumerate(cases):
        sig, pub = rust_hex(c["sig"], 64), rust_hex(c["pub"], 32)
        if sig is None or pub is None:
            skip.append(i)
            sig, pub = "00" * 64, "00" * 32
        lines.append("%s %s %s\n" % (SIG.message_of(c["value"]).hex(), sig, pub))
    lines = "".join(lines)
    p = subprocess.run([os.path.join(rust, "target", "debug", "examples", "signature_diff")], input=lines,
                       capture_output=True, text=True, timeout=1800)
    if p.returncode != 0:
        sys.exit("the Rust driver failed:\n" + p.stderr[-2000:])
    got = [w == "true" for w in p.stdout.split()]
    for i in skip:
        got[i] = False
    return got


def main():
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 600
    rng = random.Random(int(sys.argv[2]) if len(sys.argv) > 2 else 20261129)
    cases = [case(rng, i) for i in range(n)]
    lunna = load("lunna_sd", os.path.join(ROOT, "implementations", "lunna", "lunna.py"))

    def to_lunna(v):
        return tuple(to_lunna(x) for x in v) if isinstance(v, list) else {k: to_lunna(x) for k, x in v.items()} if isinstance(v, dict) else v
    langs = {"python": [SIG.verify(c["value"], c["sig"], c["pub"]) for c in cases],
             "lunna": [lunna.b_verify_signature(to_lunna(c["value"]), c["sig"], c["pub"]) for c in cases]}
    if shutil.which("node"):
        langs["typescript"] = run_other(["npx", "tsx", os.path.join(ROOT, "scripts", "signature_diff_ts.ts")], ROOT, cases)
    if shutil.which("go"):
        langs["go"] = run_other(["go", "run", "."], os.path.join(ROOT, "scripts", "signature_diff_go"), cases)
    if shutil.which("cargo"):
        langs["rust"] = run_rust(cases)
    names = list(langs)
    kinds = sorted({c["kind"] for c in cases})
    bad = 0
    for k in kinds:
        idx = [i for i, c in enumerate(cases) if c["kind"] == k]
        split = [i for i in idx if len({langs[l][i] for l in names}) > 1]
        bad += len(split)
        acc = {l: sum(langs[l][i] for i in idx) for l in names}
        print("%-20s %4d cases, %4d split; accepted: %s" % (k, len(idx), len(split), ", ".join("%s %d" % (l, acc[l]) for l in names)))
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
