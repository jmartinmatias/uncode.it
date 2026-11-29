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


# Edge cases, the same verdict in every language (specs/level-1/signature/edge-signatures.json,
# written out here for the published package). Added 29 Nov 2026.
_EDGE_VALUE = "approve wire 9000"
_EDGE = [
    {
        "name": "valid signature",
        "public": "d75a980182b10ab7d54bfed3c964073a0ee172f3daa62325af021a68f707511a",
        "signature": "3b36dba60aafffce9ecb4b4326a48bd1eafe74a5f5c760c6b9b072f293550e04dc12602a416f738cc5fc3c0a20110f16b72320f77bcb467d8fe847083eca5b04",
        "valid": True
    },
    {
        "name": "S + L",
        "public": "d75a980182b10ab7d54bfed3c964073a0ee172f3daa62325af021a68f707511a",
        "signature": "3b36dba60aafffce9ecb4b4326a48bd1eafe74a5f5c760c6b9b072f293550e04c9e655875bd285e49b9934adfe0aee2ab72320f77bcb467d8fe847083eca5b14",
        "valid": False
    },
    {
        "name": "R neutral, canonical",
        "public": "d75a980182b10ab7d54bfed3c964073a0ee172f3daa62325af021a68f707511a",
        "signature": "0100000000000000000000000000000000000000000000000000000000000000f277ee04ab5d39db2ac2d65ff907eb60b1adfc75d692fe72930f0d361209820d",
        "valid": True
    },
    {
        "name": "R neutral, sign bit set",
        "public": "d75a980182b10ab7d54bfed3c964073a0ee172f3daa62325af021a68f707511a",
        "signature": "01000000000000000000000000000000000000000000000000000000000000806ed16856cad97f929473d5ecf1e171fa6a1577b7efbceb6f5d1f5cfef13b7c00",
        "valid": False
    },
    {
        "name": "R neutral, y + p",
        "public": "d75a980182b10ab7d54bfed3c964073a0ee172f3daa62325af021a68f707511a",
        "signature": "eeffffffffffffffffffffffffffffffffffffffffffffffffffffffffffff7fc53ebff02626330c05d72823c0964e5f9af35ed69c2f900cdee8b0e77d77ea0d",
        "valid": False
    }
]


def test_edge_signatures_get_the_shared_verdict():
    for c in _EDGE:
        assert _mod.verify(_EDGE_VALUE, c['signature'], c['public']) is c['valid'], c['name']
