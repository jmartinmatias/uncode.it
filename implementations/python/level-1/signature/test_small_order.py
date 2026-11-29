"""Added 29 Nov 2026: with a public key of small order, a fixed signature (R the neutral point,
S = 0) passed for many messages, so an approver listed with such a key (the all-zero key included)
could be impersonated. The shared list is in specs/level-1/signature/small-order-keys.json."""

import importlib.util
import os
import sys

_here = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location('test_small_order_signature', os.path.join(_here, '__init__.py'))
_mod = importlib.util.module_from_spec(_spec)
sys.modules[_spec.name] = _mod
_spec.loader.exec_module(_mod)
# The list of specs/level-1/signature/small-order-keys.json, written out here: the published package
# runs this test without the specs folder.
_SHARED = {
    "keys": [
        "0000000000000000000000000000000000000000000000000000000000000000",
        "0000000000000000000000000000000000000000000000000000000000000080",
        "edffffffffffffffffffffffffffffffffffffffffffffffffffffffffffff7f",
        "edffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffff",
        "0100000000000000000000000000000000000000000000000000000000000000",
        "0100000000000000000000000000000000000000000000000000000000000080",
        "eeffffffffffffffffffffffffffffffffffffffffffffffffffffffffffff7f",
        "eeffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffff",
        "ecffffffffffffffffffffffffffffffffffffffffffffffffffffffffffff7f",
        "ecffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffff",
        "26e8958fc2b227b045c3f489f2ef98f0d5dfac05d3c63339b13802886d53fc05",
        "26e8958fc2b227b045c3f489f2ef98f0d5dfac05d3c63339b13802886d53fc85",
        "c7176a703d4dd84fba3c0b760d10670f2a2053fa2c39ccc64ec7fd7792ac037a",
        "c7176a703d4dd84fba3c0b760d10670f2a2053fa2c39ccc64ec7fd7792ac03fa"
    ],
    "forged": "01000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000"
}


def test_every_small_order_key_is_refused():
    for key in _SHARED['keys']:
        assert _mod.small_order(bytes.fromhex(key)), key
        for i in range(40):
            assert not _mod.verify(f'approve wire {i}', _SHARED['forged'], key), key


def test_an_ordinary_key_still_verifies():
    secret = '9d61b19deffd5a60ba844af492ec2cc44449c5697b326919703bac031cae7f60'  # RFC 8032 test key 1
    pub = _mod.public_key(secret)
    assert not _mod.small_order(bytes.fromhex(pub))
    assert _mod.verify('hello', _mod.sign('hello', secret), pub)
