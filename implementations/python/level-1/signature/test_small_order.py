"""Added 29 Nov 2026: with a public key of small order, a fixed signature (R the neutral point,
S = 0) passed for many messages, so an approver listed with such a key (the all-zero key included)
could be impersonated. The shared list is in specs/level-1/signature/small-order-keys.json."""

import importlib.util
import json
import os
import sys

_here = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location('test_small_order_signature', os.path.join(_here, '__init__.py'))
_mod = importlib.util.module_from_spec(_spec)
sys.modules[_spec.name] = _mod
_spec.loader.exec_module(_mod)
with open(os.path.join(_here, '..', '..', '..', '..', 'specs', 'level-1', 'signature', 'small-order-keys.json')) as fh:
    _SHARED = json.load(fh)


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
