"""Tests for the `signature` Level-1 primitive."""

import importlib.util
import os

import pytest

_spec = importlib.util.spec_from_file_location("signature_module", os.path.join(os.path.dirname(__file__), "__init__.py"))
s = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(s)

# RFC 8032, section 7.1, tests 1 to 3. These keys are public test keys, not secrets.
RFC = [
    ("9d61b19deffd5a60ba844af492ec2cc44449c5697b326919703bac031cae7f60", "d75a980182b10ab7d54bfed3c964073a0ee172f3daa62325af021a68f707511a", "",
     "e5564300c360ac729086e2cc806e828a84877f1eb8e5d974d873e065224901555fb8821590a33bacc61e39701cf9b46bd25bf5f0595bbe24655141438e7a100b"),
    ("4ccd089b28ff96da9db6c346ec114e0f5b8a319f35aba624da8cf6ed4fb8a6fb", "3d4017c3e843895a92b70aa74d1b7ebc9c982ccf2ec4968cc0cd55f12af4660c", "72",
     "92a009a9f0d4cab8720e820b5f642540a2b27b5416503f8fb3762223ebdb69da085ac1e43e15996e458f3613d0f11d8c387b2eaeb4302aeeb00d291612bb0c00"),
    ("c5aa8df43f9f837bedb7442f31dcb7b166d38535076f094b85ce3a2e0b4458f7", "fc51cd8e6218a1a38da47ed00230f0580816ed13ba3303ac5deb911548908025", "af82",
     "6291d657deec24024827e69c3abe01a30ce548a284743a445e3680d7db5ac3ac18ff9b538d16f290ae67f760984dc6594a7c15e9716ed28dc027beceea1ec40a"),
]
SK, PK = RFC[0][0], RFC[0][1]
SK2, PK2 = RFC[1][0], RFC[1][1]
SIG_A = "65bbff138b20f7558b31dbc75d90ae68d51fb5f39bbd0d25724929ef509658b25ce917a76a9c5585efab0d193c2d1c9127eacd3af0c88d184a1fc2ec61e6a708"
SIG_OBJ = "732355f894353da179584f13094ad323d063498542ee30ec6beda6b4982cb27c2c493d58eeb548cb221a7df23de0cf94fd07968aea6373d86c620362e6c76508"


def flip(h, i):
    return h[:i] + ("1" if h[i] == "0" else "0") + h[i + 1:]


@pytest.mark.parametrize("secret,public,msg,sig", RFC)
def test_rfc_8032_vectors(secret, public, msg, sig):
    assert s.public_key(secret) == public
    assert s.ed25519_sign(bytes.fromhex(secret), bytes.fromhex(msg)).hex() == sig
    assert s.ed25519_verify(bytes.fromhex(public), bytes.fromhex(msg), bytes.fromhex(sig))
    assert not s.ed25519_verify(bytes.fromhex(public), bytes.fromhex(msg) + b"x", bytes.fromhex(sig))


def test_shared_vectors():
    assert s.sign("a", SK) == SIG_A and s.sign({"who": "person:ana"}, SK) == SIG_OBJ


def test_a_signature_checks_out_with_its_public_key():
    assert s.verify("a", SIG_A, PK) and s.verify({"who": "person:ana"}, SIG_OBJ, PK)
    assert s.verify({"b": 2, "a": 1.0}, s.sign({"a": 1, "b": 2}, SK), PK)


def test_another_value_key_or_signature_fails():
    assert not s.verify("b", SIG_A, PK) and not s.verify("a", SIG_A, PK2)
    assert not s.verify({"who": "person:eve"}, SIG_OBJ, PK)
    assert not any(s.verify("a", flip(SIG_A, i), PK) for i in (0, 31, 63, 64, 100, 127))


@pytest.mark.parametrize("sig,pub", [("", PK), (SIG_A, ""), (SIG_A.upper(), PK), ("zz" + SIG_A[2:], PK), (None, PK), (SIG_A, 7),
                                     (SIG_A, "ff" * 32), (SIG_A[:64] + "ff" * 32, PK)])
def test_malformed_input_is_false_not_an_error(sig, pub):
    assert s.verify("a", sig, pub) is False


def test_a_function_has_no_signature():
    assert s.verify(lambda: 1, SIG_A, PK) is False
    with pytest.raises(Exception):
        s.sign(lambda: 1, SK)


def test_signing_is_deterministic_and_depends_on_the_key():
    assert s.sign([1, 2], SK2) == s.sign([1, 2], SK2) != s.sign([1, 2], SK)


def test_a_bad_secret_key_is_an_error():
    for bad in ("abc", SK.upper(), 7, SK + "00"):
        with pytest.raises(ValueError):
            s.sign("a", bad)
