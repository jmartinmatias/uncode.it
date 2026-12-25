"""Tests for auth-system — Level 4"""

import asyncio
import hashlib
import importlib.util
import os
import sys
import threading

import pytest

# ─── Load module ──────────────────────────────────────────────────────────────

_here = os.path.dirname(os.path.abspath(__file__))

def _load_module(name, path):
    if name in sys.modules:
        return sys.modules[name]
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod

_mod = _load_module('test_l4_auth_system', os.path.join(_here, '__init__.py'))
auth_system = _mod.auth_system
AuthSystem = _mod.AuthSystem
AuthConfig = _mod.AuthConfig
Session = _mod.Session
AuthError = _mod.AuthError
ForbiddenError = _mod.ForbiddenError


def is_ok(x):
    return type(x).__name__ == 'Ok'

def is_err(x):
    return type(x).__name__ == 'Err'


# ─── Tests ────────────────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_jwt_authenticate_success():
    """Valid credentials return Ok(Session)."""
    auth = auth_system(AuthConfig(
        permissions={'user': ['read']},
    ))
    auth.register_user('alice', 'password123', roles=['user'])

    result = await auth.authenticate({'type': 'jwt', 'username': 'alice', 'password': 'password123'})
    assert is_ok(result)
    session = result.value
    assert isinstance(session, Session)
    assert session.user_id == 'alice'
    assert 'user' in session.roles
    assert session.token


@pytest.mark.asyncio
async def test_jwt_authenticate_wrong_password():
    """Wrong password returns Err."""
    auth = auth_system()
    auth.register_user('bob', 'secret')

    result = await auth.authenticate({'type': 'jwt', 'username': 'bob', 'password': 'wrong'})
    assert is_err(result)


@pytest.mark.asyncio
async def test_jwt_authenticate_unknown_user():
    """Unknown user returns Err."""
    auth = auth_system()
    result = await auth.authenticate({'type': 'jwt', 'username': 'nobody', 'password': 'x'})
    assert is_err(result)


@pytest.mark.asyncio
async def test_api_key_auth():
    """API key authentication works."""
    auth = auth_system(AuthConfig(
        api_keys={'key-abc': {'user_id': 'bot', 'roles': ['user']}},
    ))

    result = await auth.authenticate({'type': 'api-key', 'key': 'key-abc'})
    assert is_ok(result)
    assert result.value.user_id == 'bot'


@pytest.mark.asyncio
async def test_api_key_invalid():
    """Invalid API key returns Err."""
    auth = auth_system()
    result = await auth.authenticate({'type': 'api-key', 'key': 'invalid'})
    assert is_err(result)


@pytest.mark.asyncio
async def test_authorize_permitted():
    """Authorization passes for permitted actions."""
    auth = auth_system(AuthConfig(
        permissions={'admin': ['read', 'write', 'delete'], 'user': ['read']},
    ))
    auth.register_user('alice', 'pass', roles=['admin'])

    login = await auth.authenticate({'type': 'jwt', 'username': 'alice', 'password': 'pass'})
    session = login.value

    result = await auth.authorize(session, 'write')
    assert is_ok(result)


@pytest.mark.asyncio
async def test_authorize_forbidden():
    """Authorization fails for unpermitted actions."""
    auth = auth_system(AuthConfig(
        permissions={'user': ['read']},
    ))
    auth.register_user('bob', 'pass', roles=['user'])

    login = await auth.authenticate({'type': 'jwt', 'username': 'bob', 'password': 'pass'})
    session = login.value

    result = await auth.authorize(session, 'delete')
    assert is_err(result)


@pytest.mark.asyncio
async def test_session_lookup_by_token():
    """Can look up a session by its token."""
    auth = auth_system()
    auth.register_user('charlie', 'pass')

    login = await auth.authenticate({'type': 'jwt', 'username': 'charlie', 'password': 'pass'})
    session = login.value

    found = auth.session(session.token)
    assert found is not None
    assert found.session_id == session.session_id


@pytest.mark.asyncio
async def test_session_revoke():
    """Revoked sessions are no longer valid."""
    auth = auth_system()
    auth.register_user('dave', 'pass')

    login = await auth.authenticate({'type': 'jwt', 'username': 'dave', 'password': 'pass'})
    session = login.value

    auth.revoke(session.session_id)
    found = auth.session(session.token)
    assert found is None


@pytest.mark.asyncio
async def test_session_refresh():
    """Refreshing a session returns a new session."""
    auth = auth_system()
    auth.register_user('eve', 'pass')

    login = await auth.authenticate({'type': 'jwt', 'username': 'eve', 'password': 'pass'})
    old_session = login.value

    result = await auth.refresh(old_session)
    assert is_ok(result)
    new_session = result.value
    assert new_session.session_id != old_session.session_id
    assert new_session.user_id == old_session.user_id


@pytest.mark.asyncio
async def test_expired_session():
    """Expired sessions are rejected."""
    auth = auth_system(AuthConfig(session_ttl_s=0.01))
    auth.register_user('frank', 'pass')

    login = await auth.authenticate({'type': 'jwt', 'username': 'frank', 'password': 'pass'})
    session = login.value

    # Wait for expiry
    await asyncio.sleep(0.02)

    assert session.is_expired
    result = await auth.authorize(session, 'read')
    assert is_err(result)


@pytest.mark.asyncio
async def test_lockout_after_failed_attempts():
    """Account is locked after too many failed attempts."""
    auth = auth_system(AuthConfig(max_failed_attempts=3, lockout_duration_s=1.0))
    auth.register_user('gina', 'pass')

    for _ in range(3):
        await auth.authenticate({'type': 'jwt', 'username': 'gina', 'password': 'wrong'})

    # Should be locked
    result = await auth.authenticate({'type': 'jwt', 'username': 'gina', 'password': 'pass'})
    assert is_err(result)
    assert 'locked' in str(result.error).lower() or 'LOCKED' in str(result.error)


@pytest.mark.asyncio
async def test_middleware():
    """Auth middleware extracts and validates tokens."""
    auth = auth_system()
    auth.register_user('handler', 'pass')

    login = await auth.authenticate({'type': 'jwt', 'username': 'handler', 'password': 'pass'})
    session = login.value

    mw_fn = auth.get_middleware()

    async def next_fn(input_val):
        return input_val

    result = await mw_fn(
        {'headers': {'Authorization': f'Bearer {session.token}'}},
        next_fn,
    )
    assert 'session' in result
    assert result['session'].user_id == 'handler'


@pytest.mark.asyncio
async def test_middleware_no_token():
    """With required=False a request with no auth header passes through, with no session.

    Changed 25 Dec 2026: it passed through by default, where TypeScript answers 401."""
    auth = auth_system()
    mw_fn = auth.get_middleware(required=False)

    async def next_fn(input_val):
        return input_val

    result = await mw_fn({'headers': {}, 'session': 'one the caller made up'}, next_fn)
    assert 'session' not in result
    refused = await auth.get_middleware()({'headers': {}}, next_fn)
    assert refused['status'] == 401


@pytest.mark.asyncio
async def test_event_emission():
    """Auth system emits events."""
    events = []
    auth = auth_system()
    auth.register_user('eve', 'pass')
    auth.on('authenticate', lambda e: events.append('auth'))

    await auth.authenticate({'type': 'jwt', 'username': 'eve', 'password': 'pass'})
    assert 'auth' in events


@pytest.mark.asyncio
async def test_multiple_roles():
    """Users can have multiple roles."""
    auth = auth_system(AuthConfig(
        permissions={'admin': ['manage'], 'user': ['read']},
    ))
    auth.register_user('multi', 'pass', roles=['admin', 'user'])

    login = await auth.authenticate({'type': 'jwt', 'username': 'multi', 'password': 'pass'})
    session = login.value

    assert is_ok(await auth.authorize(session, 'manage'))
    assert is_ok(await auth.authorize(session, 'read'))
    assert is_err(await auth.authorize(session, 'delete'))


# ─── Found while writing the auth system's rules (29 Nov 2026, BUGS rows 265-272) ───

def _fast(**kw):
    return auth_system(AuthConfig(password_iterations=1, permissions={'admin': ['*'], 'user': ['read']}, **kw))


@pytest.mark.asyncio
async def test_a_revoked_session_cannot_act():
    a = _fast()
    a.register_user('alice', 'pw', ['user'])
    s = (await a.authenticate({'type': 'jwt', 'username': 'alice', 'password': 'pw'})).value
    a.revoke(s.session_id)
    assert not is_ok(await a.authorize(s, 'read'))


@pytest.mark.asyncio
async def test_roles_written_on_the_session_object_are_not_believed():
    a = _fast()
    a.register_user('alice', 'pw', ['user'])
    s = (await a.authenticate({'type': 'jwt', 'username': 'alice', 'password': 'pw'})).value
    forged = Session(session_id=s.session_id, user_id='alice', token=s.token, roles=['admin'],
                     created_at=s.created_at, expires_at=s.expires_at)
    assert not is_ok(await a.authorize(forged, 'delete'))


@pytest.mark.asyncio
async def test_the_count_starts_again_after_a_lockout():
    clock = [0.0]
    a = _fast(max_failed_attempts=2, lockout_duration_s=10, now=lambda: clock[0])
    a.register_user('alice', 'pw', ['user'])
    bad = {'type': 'jwt', 'username': 'alice', 'password': 'no'}
    await a.authenticate(bad)
    await a.authenticate(bad)                      # locked until 10
    clock[0] = 11
    await a.authenticate(bad)                      # one wrong password after the lock: not locked again
    r = await a.authenticate({'type': 'jwt', 'username': 'alice', 'password': 'pw'})
    assert is_ok(r)


@pytest.mark.asyncio
async def test_without_a_secret_one_systems_token_is_no_good_to_another():
    a = auth_system(AuthConfig(password_iterations=1))
    b = auth_system(AuthConfig(password_iterations=1))
    a.register_user('alice', 'pw', ['user'])
    s = (await a.authenticate({'type': 'jwt', 'username': 'alice', 'password': 'pw'})).value
    assert a._config.secret != 'default-secret-change-me'
    assert b.session(s.token) is None


@pytest.mark.asyncio
async def test_names_quiet_for_the_lockout_are_forgotten():
    """Decision 15, 30 Nov 2026: a count is not kept for ever for every name ever tried."""
    clock = [0.0]
    auth = auth_system(AuthConfig(max_failed_attempts=3, lockout_duration_s=60, now=lambda: clock[0], password_iterations=1))
    auth.register_user('ana', 'right')
    for i in range(3000):                                   # 3000 made-up names, one wrong password each
        await auth.authenticate({'type': 'jwt', 'username': 'ghost-%d' % i, 'password': 'x'})
    assert len(auth._failed_attempts) >= 2000
    for _ in range(2):                                      # ana is still being tried: both are counted
        await auth.authenticate({'type': 'jwt', 'username': 'ana', 'password': 'wrong'})
    clock[0] = 61.0                                         # a quiet minute for everyone
    for i in range(1024):
        await auth.authenticate({'type': 'jwt', 'username': 'late-%d' % i, 'password': 'x'})
    assert len(auth._failed_attempts) <= 1024               # the 3000 quiet names are gone
    r = await auth.authenticate({'type': 'jwt', 'username': 'ana', 'password': 'wrong'})
    assert r.error.code == 'INVALID_CREDENTIALS'            # the first of a new count, not the third
    assert is_ok(await auth.authenticate({'type': 'jwt', 'username': 'ana', 'password': 'right'}))


@pytest.mark.asyncio
async def test_refresh_uses_the_stored_session_not_the_one_handed_in():
    """6 Dec 2026: refresh believed the roles, user and expiry on the caller's session object, so a
    holder of any open session got one with any roles, and an expired one could be refreshed."""
    import copy
    clock = [1000.0]
    auth = auth_system(AuthConfig(permissions={'admin': ['delete'], 'user': ['read']}, now=lambda: clock[0],
                                  password_iterations=1, session_ttl_s=100))
    auth.register_user('mallory', 'pw', ['user'])
    s1 = (await auth.authenticate({'type': 'jwt', 'username': 'mallory', 'password': 'pw'})).value
    forged = copy.copy(s1)
    forged.roles, forged.user_id = ['admin'], 'root'
    s2 = (await auth.refresh(forged)).value
    assert (s2.user_id, s2.roles) == ('mallory', ['user'])
    assert not is_ok(await auth.authorize(s2, 'delete'))
    clock[0] += 500                                   # s2 has expired
    late = copy.copy(s2)
    late.expires_at = clock[0] + 1000                 # the caller says it has not
    assert not is_ok(await auth.refresh(late))


@pytest.mark.asyncio
async def test_expired_sessions_are_dropped():
    """6 Dec 2026: a session went only when that same session was asked for again."""
    clock = [0.0]
    auth = auth_system(AuthConfig(now=lambda: clock[0], password_iterations=1, session_ttl_s=10,
                                  api_keys={'k': {'user_id': 'bot', 'roles': ['user']}}))
    for _ in range(600):
        await auth.authenticate({'type': 'api-key', 'key': 'k'})
    clock[0] = 100.0
    for _ in range(300):
        await auth.authenticate({'type': 'api-key', 'key': 'k'})
    assert len(auth._sessions) <= 300 + 256


@pytest.mark.asyncio
async def test_a_session_id_is_128_bits_from_the_secure_source_and_never_twice(monkeypatch):
    """7 Dec 2026: the id was uuid4 (122 random bits, and not promised to come from the secure source)."""
    import secrets as _secrets
    asked = []
    real = _secrets.token_hex
    monkeypatch.setattr(_secrets, 'token_hex', lambda n=None: (asked.append(n), real(n))[1])
    auth = auth_system(AuthConfig(password_iterations=1, api_keys={'k': {'user_id': 'bot', 'roles': ['user']}}))
    ids = [(await auth.authenticate({'type': 'api-key', 'key': 'k'})).value.session_id for _ in range(2000)]
    assert len(set(ids)) == 2000
    assert all(len(bytes.fromhex(i)) == 16 for i in ids)
    assert asked.count(16) >= 2000          # each id was asked of the secure source


@pytest.mark.asyncio
async def test_a_login_does_not_hold_up_other_tasks(monkeypatch):
    """25 Dec 2026: the password was hashed on the event loop, so every other request waited for it."""
    a, others_ran, real = _fast(), threading.Event(), hashlib.pbkdf2_hmac
    a.register_user('alice', 'pw')

    def slow(*args):
        assert others_ran.wait(2), 'nothing else ran while a password was hashed'
        return real(*args)
    monkeypatch.setattr(hashlib, 'pbkdf2_hmac', slow)
    login = asyncio.create_task(a.authenticate({'type': 'jwt', 'username': 'alice', 'password': 'pw'}))
    await asyncio.sleep(0.01)
    others_ran.set()
    assert is_ok(await login)


@pytest.mark.asyncio
async def test_guesses_sent_at_once_are_not_all_tried(monkeypatch):
    a, tried, real = _fast(max_failed_attempts=3), [], hashlib.pbkdf2_hmac
    a.register_user('alice', 'pw')
    a.register_user('bob', 'pw')
    monkeypatch.setattr(hashlib, 'pbkdf2_hmac', lambda *args: tried.append(1) or real(*args))
    answers = await asyncio.gather(*(a.authenticate({'type': 'jwt', 'username': 'alice', 'password': f'guess-{i}'}) for i in range(50)))
    assert len(tried) == 3 and [r.error.code for r in answers].count('LOCKED') == 47
    assert a._in_flight == {}
    assert is_err(await a.authenticate({'type': 'jwt', 'username': 'alice', 'password': 'pw'}))
    assert is_ok(await a.authenticate({'type': 'jwt', 'username': 'bob', 'password': 'pw'}))
