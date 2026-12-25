"""
auth-system — Level 4 Primitive

Complete authentication and authorization system with JWT/API-key auth,
sessions, permissions, and token lifecycle.

Composes from L3: store, middleware, cache
Composes from L2: result, circuit-breaker, emitter
"""

from __future__ import annotations

import asyncio
import hashlib
import hmac
import importlib.util
import json
import os
import secrets
import sys
import time
from base64 import urlsafe_b64decode, urlsafe_b64encode
from dataclasses import dataclass, field
from typing import (
    Any, Callable, Dict, List, Optional, Union,
)

# ─── Module loader ────────────────────────────────────────────────────────────

def _load_module(name: str, path: str):
    if name in sys.modules:
        return sys.modules[name]
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod

_here = os.path.dirname(os.path.abspath(__file__))
_l3 = os.path.normpath(os.path.join(_here, '..', '..', 'level-3'))
_l2 = os.path.normpath(os.path.join(_here, '..', '..', 'level-2'))

# ─── L3 imports ───────────────────────────────────────────────────────────────

_store_mod = _load_module('l4_auth_store', os.path.join(_l3, 'store', '__init__.py'))
Store = _store_mod.Store

_middleware_mod = _load_module('l4_auth_middleware', os.path.join(_l3, 'middleware', '__init__.py'))
Middleware = _middleware_mod.Middleware

_cache_mod = _load_module('l4_auth_cache', os.path.join(_l3, 'cache', '__init__.py'))
Cache = _cache_mod.Cache

# ─── L2 imports ───────────────────────────────────────────────────────────────

_result_mod = _load_module('l4_auth_result', os.path.join(_l2, 'result', '__init__.py'))
Ok = _result_mod.Ok
Err = _result_mod.Err
ok = _result_mod.ok
err = _result_mod.err

_emitter_mod = _load_module('l4_auth_emitter', os.path.join(_l2, 'emitter', '__init__.py'))
Emitter = _emitter_mod.Emitter

_cb_mod = _load_module('l4_auth_cb', os.path.join(_l2, 'circuit-breaker', '__init__.py'))
CircuitBreaker = _cb_mod.CircuitBreaker

# ─── Data types ───────────────────────────────────────────────────────────────

@dataclass
class Session:
    session_id: str
    user_id: str
    token: str
    roles: List[str]
    created_at: float
    expires_at: float
    metadata: Dict[str, Any] = field(default_factory=dict)

    @property
    def is_expired(self) -> bool:
        return time.time() > self.expires_at


@dataclass
class AuthConfig:
    session_ttl_s: float = 3600.0
    # None: a random secret made when the system starts, so tokens are good only for this process.
    # Until 29 Nov 2026 the default was the fixed text 'default-secret-change-me', the same for
    # everyone who forgot to set one.
    secret: Optional[str] = None
    permissions: Dict[str, List[str]] = field(default_factory=dict)
    api_keys: Dict[str, Dict[str, Any]] = field(default_factory=dict)
    max_failed_attempts: int = 5
    lockout_duration_s: float = 300.0
    # The clock, in seconds (added 29 Nov 2026, as Go has one), and the work per password hash.
    now: Optional[Callable[[], float]] = None
    password_iterations: int = 100_000


class AuthError(Exception):
    def __init__(self, message: str, code: str = 'AUTH_ERROR'):
        super().__init__(message)
        self.code = code


class ForbiddenError(AuthError):
    def __init__(self, message: str = 'Forbidden'):
        super().__init__(message, code='FORBIDDEN')


# ─── Simple JWT-like token ───────────────────────────────────────────────────

def _make_token(payload: Dict[str, Any], secret: str) -> str:
    header = urlsafe_b64encode(json.dumps({'alg': 'HS256', 'typ': 'JWT'}).encode()).decode().rstrip('=')
    body = urlsafe_b64encode(json.dumps(payload).encode()).decode().rstrip('=')
    sig = hmac.new(secret.encode(), f'{header}.{body}'.encode(), hashlib.sha256).hexdigest()
    return f'{header}.{body}.{sig}'


def _verify_token(token: str, secret: str) -> Optional[Dict[str, Any]]:
    try:
        parts = token.split('.')
        if len(parts) != 3:
            return None
        header, body, sig = parts
        expected_sig = hmac.new(secret.encode(), f'{header}.{body}'.encode(), hashlib.sha256).hexdigest()
        if not hmac.compare_digest(sig, expected_sig):
            return None
        # Pad base64
        padded = body + '=' * (4 - len(body) % 4)
        payload = json.loads(urlsafe_b64decode(padded))
        return payload
    except Exception:
        return None


# ─── Auth System ──────────────────────────────────────────────────────────────

class AuthSystem:
    """
    Complete auth system composing store (sessions), middleware (interceptor),
    cache (token caching), and circuit-breaker (failed attempt protection).

    Usage:
        auth = auth_system(AuthConfig(
            permissions={'admin': ['read', 'write', 'delete'], 'user': ['read']},
            api_keys={'key-123': {'user_id': 'bot', 'roles': ['user']}}
        ))
        result = await auth.authenticate({'type': 'jwt', 'username': 'alice', 'password': 'pass'})
        if isinstance(result, Ok):
            session = result.value
    """

    def __init__(self, config: AuthConfig):
        self._config = config
        if config.secret is None:
            config.secret = secrets.token_urlsafe(32)
        self._emitter = Emitter()

        # Session store
        self._sessions: Dict[str, Session] = {}
        self._cache = Cache(max_size=1000, ttl_ms=config.session_ttl_s * 1000)

        # User credentials store (for JWT provider)
        self._users: Dict[str, Dict[str, Any]] = {}

        # Failed attempt tracking
        self._failed_attempts: Dict[str, int] = {}
        self._in_flight: Dict[str, int] = {}  # passwords being checked right now, per user
        self._lockout_until: Dict[str, float] = {}
        self._last_failure: Dict[str, float] = {}  # when each name last gave a wrong password
        self._failures_seen = 0
        self._sessions_opened = 0
        self._now: Callable[[], float] = config.now or time.time
        # Hashed for a user that does not exist, so a wrong name takes as long as a wrong password.
        self._dummy_salt = secrets.token_bytes(16)

    def register_user(self, user_id: str, password: str, roles: Optional[List[str]] = None) -> None:
        """Register a user for JWT authentication."""
        salt = secrets.token_bytes(16)
        pw_hash = hashlib.pbkdf2_hmac('sha256', password.encode(), salt, self._config.password_iterations)
        self._users[user_id] = {
            'password_hash': pw_hash,
            'salt': salt,
            'roles': roles or ['user'],
        }

    async def authenticate(self, credentials: Dict[str, Any]) -> Union[Ok, Err]:
        """
        Authenticate with credentials.
        Returns Ok(Session) or Err(AuthError).
        """
        cred_type = credentials.get('type', 'jwt')

        try:
            if cred_type == 'api-key':
                return await self._auth_api_key(credentials)
            elif cred_type == 'jwt':
                return await self._auth_jwt(credentials)
            elif cred_type == 'token':
                return await self._auth_token(credentials)
            else:
                return err(AuthError(f'Unknown auth type: {cred_type}', 'UNKNOWN_TYPE'))
        except Exception as e:
            return err(AuthError(str(e)))

    async def _auth_jwt(self, credentials: Dict[str, Any]) -> Union[Ok, Err]:
        user_id = credentials.get('username', '')

        # Check lockout. Tries under way count with the failures already seen, as in Go and TypeScript,
        # so guesses sent at once are not all tried.
        now = self._now()
        count = self._failed_attempts.get(user_id, 0)
        if now - self._last_failure.get(user_id, now) >= self._config.lockout_duration_s:
            count = 0
        if (now < self._lockout_until.get(user_id, 0)
                or count + self._in_flight.get(user_id, 0) >= max(1, self._config.max_failed_attempts)):
            return err(AuthError('Account locked', 'LOCKED'))

        user = self._users.get(user_id)
        password = credentials.get('password', '').encode()
        # In a thread: until 25 Dec 2026 the hash (tens of milliseconds) ran on the event loop, so
        # while anyone logged in, or guessed, every other request of the program waited.
        self._in_flight[user_id] = self._in_flight.get(user_id, 0) + 1
        try:
            pw_hash = await asyncio.to_thread(
                hashlib.pbkdf2_hmac, 'sha256', password, user['salt'] if user else self._dummy_salt,
                self._config.password_iterations)
        finally:
            self._in_flight[user_id] -= 1
            if self._in_flight[user_id] == 0:
                del self._in_flight[user_id]
        if user is None or not hmac.compare_digest(pw_hash, user['password_hash']):
            self._track_failure(user_id)
            return err(AuthError('Invalid credentials', 'INVALID_CREDENTIALS'))

        # Reset failures on success
        self._failed_attempts.pop(user_id, None)
        self._last_failure.pop(user_id, None)
        session = self._create_session(user_id, user['roles'])
        self._emitter.emit('authenticate', {'user_id': user_id, 'session_id': session.session_id})
        return ok(session)

    async def _auth_api_key(self, credentials: Dict[str, Any]) -> Union[Ok, Err]:
        key = credentials.get('key', '')
        key_config = self._config.api_keys.get(key)
        if key_config is None:
            return err(AuthError('Invalid API key', 'INVALID_KEY'))

        session = self._create_session(
            key_config['user_id'],
            key_config.get('roles', ['user']),
        )
        self._emitter.emit('authenticate', {'user_id': key_config['user_id'], 'type': 'api-key'})
        return ok(session)

    async def _auth_token(self, credentials: Dict[str, Any]) -> Union[Ok, Err]:
        token = credentials.get('token', '')
        payload = _verify_token(token, self._config.secret)
        if payload is None:
            return err(AuthError('Invalid token', 'INVALID_TOKEN'))

        session_id = payload.get('session_id', '')
        session = self._sessions.get(session_id)
        if session is None:
            return err(AuthError('Session not found', 'SESSION_NOT_FOUND'))
        if self._expired(session):
            self._sessions.pop(session_id, None)
            return err(AuthError('Session expired', 'EXPIRED'))

        return ok(session)

    async def authorize(self, session: Session, action: str) -> Union[Ok, Err]:
        """Check if the session's roles permit the requested action. The session is looked up by
        its id, so a revoked or refreshed one is refused and the roles are the ones the system
        gave it. Until 29 Nov 2026 the object passed in was trusted: a revoked session could still
        act, and so could one built by hand with any roles."""
        stored = self._sessions.get(session.session_id)
        if stored is None:
            return err(AuthError('Session not found or revoked', 'SESSION_NOT_FOUND'))
        if self._expired(stored):
            return err(AuthError('Session expired', 'EXPIRED'))

        for role in stored.roles:
            allowed = self._config.permissions.get(role, [])
            if action in allowed or '*' in allowed:
                return ok(None)

        return err(ForbiddenError(f'No permission for action: {action}'))

    async def refresh(self, session: Session) -> Union[Ok, Err]:
        """Extend a session without re-authentication."""
        # The session is the one the system stored under this id, never the object handed in: until
        # 6 Dec 2026 the caller's user, roles and expiry were believed, so a holder of any open
        # session could refresh into one with any roles, or refresh an expired one.
        stored = self._sessions.get(getattr(session, 'session_id', None))
        if stored is None:
            return err(AuthError('Session not found', 'SESSION_NOT_FOUND'))

        if self._expired(stored):
            self._sessions.pop(stored.session_id, None)
            self._cache.delete(stored.session_id)
            return err(AuthError('Session expired', 'EXPIRED'))

        new_session = self._create_session(stored.user_id, stored.roles)
        # Remove old session
        self._sessions.pop(stored.session_id, None)
        self._cache.delete(stored.session_id)

        self._emitter.emit('refresh', {'old_id': session.session_id, 'new_id': new_session.session_id})
        return ok(new_session)

    def revoke(self, session_id: str) -> None:
        """Invalidate a session immediately."""
        self._sessions.pop(session_id, None)
        self._cache.delete(session_id)
        self._emitter.emit('revoke', {'session_id': session_id})

    def session(self, token: str) -> Optional[Session]:
        """Look up a session by token."""
        payload = _verify_token(token, self._config.secret)
        if payload is None:
            return None
        session_id = payload.get('session_id', '')

        # Check cache first
        cached = self._cache.get(session_id, None)
        if cached is not None:
            if not self._expired(cached):
                return cached
            self._cache.delete(session_id)
            self._sessions.pop(session_id, None)
            return None

        s = self._sessions.get(session_id)
        if s and not self._expired(s):
            self._cache.set(session_id, s)
            return s

        if s and self._expired(s):
            self._sessions.pop(session_id, None)

        return None

    def get_middleware(self, required: bool = True) -> Callable:
        """Return a middleware that reads the `Authorization: Bearer` token and attaches the session.

        The request is a dict or any object with `headers`, such as the api-gateway's Request; the
        session is put on it as `session`. A token that is not good is refused with a 401, and so
        is a request with no token, unless `required=False`: then it goes on with no session.

        Until 25 Dec 2026 only a dict was looked at. The gateway hands over its Request object, so
        plugged into the gateway, as the spec says, this let every request through: no token, a
        nonsense one, a revoked one. A request with no token was let through in both.
        """
        auth_self = self

        async def auth_middleware(input_val: Any, next_fn: Callable) -> Any:
            is_dict = isinstance(input_val, dict)
            headers = input_val.get('headers') if is_dict else getattr(input_val, 'headers', None)
            given = next((v for k, v in (headers or {}).items() if str(k).lower() == 'authorization'), None)
            session = None
            if given is not None or required:
                scheme, _, token = str(given or '').partition(' ')
                session = auth_self.session(token.strip()) if scheme.lower() == 'bearer' else None
                if session is None:
                    message = 'No authentication token provided' if given is None else 'Invalid or expired token'
                    return {'status': 401, 'headers': {}, 'body': {'error': message}}
            if is_dict:
                input_val.pop('session', None)  # never one the request brought itself
                if session is not None:
                    input_val['session'] = session
            else:
                input_val.session = session
            return await next_fn(input_val)

        return auth_middleware

    def _expired(self, s: Session) -> bool:
        return self._now() > s.expires_at

    def on(self, event: str, fn: Callable) -> Callable:
        return self._emitter.on(event, fn)

    # ── Internal ──────────────────────────────────────────────────────────────

    def _create_session(self, user_id: str, roles: List[str]) -> Session:
        # 128 bits from the secure source: a session id is all that stands between a stranger and a
        # session. Until 7 Dec 2026 it was uuid4, which is random in CPython today but is not
        # promised to come from the secure source, and holds 122 bits.
        session_id = secrets.token_hex(16)
        now = self._now()
        token_payload = {
            'session_id': session_id,
            'user_id': user_id,
            'roles': roles,
            'iat': now,
            'exp': now + self._config.session_ttl_s,
        }
        token = _make_token(token_payload, self._config.secret)
        session = Session(
            session_id=session_id,
            user_id=user_id,
            token=token,
            roles=roles,
            created_at=now,
            expires_at=now + self._config.session_ttl_s,
        )
        self._sessions[session_id] = session
        self._cache.set(session_id, session)
        # Every 256 sessions opened, the expired ones are dropped: until 6 Dec 2026 a session went
        # only when that same session was asked for again, so the table grew with every login.
        self._sessions_opened += 1
        if self._sessions_opened % 256 == 0:
            for sid in [k for k, v in self._sessions.items() if self._expired(v)]:
                self._sessions.pop(sid, None)
                self._cache.delete(sid)
        return session

    def _track_failure(self, user_id: str) -> None:
        now = self._now()
        # A quiet period as long as the lockout forgets a name's earlier wrong passwords (decided
        # 30 Nov 2026, Lean: auth_quiet_period_forgets). Until then a count was kept for ever for
        # every name ever tried, so the table grew without end and could be made to.
        self._failures_seen += 1
        if self._failures_seen % 1024 == 0:
            self._forget_quiet_names(now)
        count = self._failed_attempts.get(user_id, 0)
        if now - self._last_failure.get(user_id, now) >= self._config.lockout_duration_s:
            count = 0
        count += 1
        self._last_failure[user_id] = now
        if count >= self._config.max_failed_attempts:
            # The count starts again after a lockout (until 29 Nov 2026 it stayed, so one wrong
            # password after the lock ended locked the user out again at once).
            self._failed_attempts[user_id] = 0
            self._lockout_until[user_id] = now + self._config.lockout_duration_s
            self._emitter.emit('lockout', {'user_id': user_id})
        else:
            self._failed_attempts[user_id] = count

    def _forget_quiet_names(self, now: float) -> None:
        """Drop what no longer counts: names quiet for as long as the lockout, and lockouts that ended.
        Names still being tried keep their counts."""
        quiet = self._config.lockout_duration_s
        for uid in [u for u, at in self._last_failure.items() if now - at >= quiet]:
            self._last_failure.pop(uid, None)
            self._failed_attempts.pop(uid, None)
        for uid in [u for u, until in self._lockout_until.items() if now >= until]:
            self._lockout_until.pop(uid, None)


# ─── Factory ──────────────────────────────────────────────────────────────────

def auth_system(config: Optional[AuthConfig] = None) -> AuthSystem:
    """Create an authentication system."""
    return AuthSystem(config or AuthConfig())


__all__ = [
    'auth_system',
    'AuthSystem',
    'AuthConfig',
    'Session',
    'AuthError',
    'ForbiddenError',
]
