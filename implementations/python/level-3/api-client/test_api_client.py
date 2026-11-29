"""
Tests for api-client — Level 3 Python primitive.

Uses pytest-asyncio and unittest.mock to avoid real network calls.
"""

from __future__ import annotations

import asyncio
import base64
import json
import sys
import os
from typing import Any, Dict, Optional
from unittest.mock import patch

import pytest

import importlib.util as _importlib_util

# Load this module's __init__.py by file path to avoid naming conflicts when tests run together
_HERE = os.path.dirname(os.path.abspath(__file__))
_INIT_PATH = os.path.join(_HERE, '__init__.py')
_SPEC = _importlib_util.spec_from_file_location('api_client_l3', _INIT_PATH)
_api_client_mod = _importlib_util.module_from_spec(_SPEC)
sys.modules['api_client_l3'] = _api_client_mod
_SPEC.loader.exec_module(_api_client_mod)

create_api_client = _api_client_mod.create_api_client
ApiClient = _api_client_mod.ApiClient
ApiClientOptions = _api_client_mod.ApiClientOptions
ApiError = _api_client_mod.ApiError
BearerAuth = _api_client_mod.BearerAuth
BasicAuth = _api_client_mod.BasicAuth
ApiKeyAuth = _api_client_mod.ApiKeyAuth
Middleware = _api_client_mod.Middleware
RequestContext = _api_client_mod.RequestContext
ResponseContext = _api_client_mod.ResponseContext
CircuitBreakerConfig = _api_client_mod.CircuitBreakerConfig
Ok = _api_client_mod.Ok
Err = _api_client_mod.Err
ok = _api_client_mod.ok
err = _api_client_mod.err
_HttpStatusError = _api_client_mod._HttpStatusError
_NetworkError = _api_client_mod._NetworkError
_TimeoutError = _api_client_mod._TimeoutError


class patch_sync_http:
    """Context manager that directly replaces _sync_http in the api_client module."""
    def __init__(self, mock_fn):
        self._mock_fn = mock_fn
        self._original = None

    def __enter__(self):
        self._original = _api_client_mod._sync_http
        _api_client_mod._sync_http = self._mock_fn
        # Also update the global in the ApiClient class's method globals
        import gc
        for ref in gc.get_referrers(_api_client_mod.__dict__):
            pass  # ensure dict is live
        return self

    def __exit__(self, *args):
        _api_client_mod._sync_http = self._original


# ─── Helper mock constructors ────────────────────────────────────────────────

def make_ok_http(status: int = 200, body: Any = None, headers: Optional[Dict] = None):
    """Return a _sync_http mock that returns (status, headers, body)."""
    resp_headers = headers or {'Content-Type': 'application/json'}
    def _mock(url, method, req_headers, req_body, timeout):
        return status, resp_headers, body
    return _mock


def make_err_http(status: int, body: Any = None, reason: str = 'Error'):
    """Return a _sync_http mock that raises _HttpStatusError."""
    def _mock(url, method, req_headers, req_body, timeout):
        raise _HttpStatusError(status, body, reason)
    return _mock


def make_network_err_http(msg: str = 'connection refused'):
    def _mock(url, method, req_headers, req_body, timeout):
        raise _NetworkError(msg)
    return _mock


def make_sequential_http(*specs):
    """Cycle through (ok|err, ...) specs. Each spec is a callable or tuple."""
    call_count = [0]
    def _mock(url, method, req_headers, req_body, timeout):
        idx = min(call_count[0], len(specs) - 1)
        call_count[0] += 1
        spec = specs[idx]
        if callable(spec):
            return spec(url, method, req_headers, req_body, timeout)
        status, body = spec
        if 400 <= status < 600:
            raise _HttpStatusError(status, body, f'HTTP {status}')
        return status, {'Content-Type': 'application/json'}, body
    return _mock


# ─── Tests ────────────────────────────────────────────────────────────────────

class TestBasicRequests:
    @pytest.mark.asyncio
    async def test_get_returns_ok_with_parsed_body(self):
        data = {'id': 1, 'name': 'Alice'}
        client = create_api_client(max_attempts=1)
        with patch_sync_http(make_ok_http(200, data)):
            result = await client.get('/users/1')
        assert isinstance(result, Ok)
        assert result.value == data

    @pytest.mark.asyncio
    async def test_post_sends_body_returns_ok(self):
        captured = {}
        def _mock(url, method, headers, body, timeout):
            captured['method'] = method
            captured['body'] = body
            return 201, {'Content-Type': 'application/json'}, {'created': True}
        client = create_api_client(max_attempts=1)
        with patch_sync_http(_mock):
            result = await client.post('/users', {'name': 'Bob'})
        assert isinstance(result, Ok)
        assert captured['method'] == 'POST'
        assert captured['body'] == {'name': 'Bob'}
        assert result.value == {'created': True}

    @pytest.mark.asyncio
    async def test_put_sends_put_method(self):
        captured = {}
        def _mock(url, method, headers, body, timeout):
            captured['method'] = method
            return 200, {'Content-Type': 'application/json'}, {'updated': True}
        client = create_api_client(max_attempts=1)
        with patch_sync_http(_mock):
            result = await client.put('/items/1', {'x': 1})
        assert captured['method'] == 'PUT'
        assert isinstance(result, Ok)

    @pytest.mark.asyncio
    async def test_delete_sends_delete_method(self):
        captured = {}
        def _mock(url, method, headers, body, timeout):
            captured['method'] = method
            return 204, {'Content-Type': 'application/json'}, None
        client = create_api_client(max_attempts=1)
        with patch_sync_http(_mock):
            result = await client.delete('/items/1')
        assert captured['method'] == 'DELETE'
        assert isinstance(result, Ok)


class TestAuth:
    @pytest.mark.asyncio
    async def test_bearer_auth_adds_authorization_header(self):
        captured = {}
        def _mock(url, method, headers, body, timeout):
            captured['headers'] = headers
            return 200, {'Content-Type': 'application/json'}, {}
        client = create_api_client(auth=BearerAuth(token='my-token'), max_attempts=1)
        with patch_sync_http(_mock):
            await client.get('/me')
        assert captured['headers'].get('Authorization') == 'Bearer my-token'

    @pytest.mark.asyncio
    async def test_basic_auth_adds_base64_authorization_header(self):
        captured = {}
        def _mock(url, method, headers, body, timeout):
            captured['headers'] = headers
            return 200, {'Content-Type': 'application/json'}, {}
        client = create_api_client(auth=BasicAuth(username='user', password='pass'), max_attempts=1)
        with patch_sync_http(_mock):
            await client.get('/me')
        expected = 'Basic ' + base64.b64encode(b'user:pass').decode()
        assert captured['headers'].get('Authorization') == expected

    @pytest.mark.asyncio
    async def test_api_key_auth_adds_custom_header(self):
        captured = {}
        def _mock(url, method, headers, body, timeout):
            captured['headers'] = headers
            return 200, {'Content-Type': 'application/json'}, {}
        client = create_api_client(
            auth=ApiKeyAuth(header='X-Api-Key', key='secret'),
            max_attempts=1,
        )
        with patch_sync_http(_mock):
            await client.get('/data')
        assert captured['headers'].get('X-Api-Key') == 'secret'


class TestUrlBuilding:
    @pytest.mark.asyncio
    async def test_base_url_and_path_joined(self):
        captured = {}
        def _mock(url, method, headers, body, timeout):
            captured['url'] = url
            return 200, {'Content-Type': 'application/json'}, {}
        client = create_api_client(base_url='https://api.example.com/v1/', max_attempts=1)
        with patch_sync_http(_mock):
            await client.get('/users')
        assert captured['url'] == 'https://api.example.com/v1/users'

    @pytest.mark.asyncio
    async def test_query_params_encoded_in_url(self):
        captured = {}
        def _mock(url, method, headers, body, timeout):
            captured['url'] = url
            return 200, {'Content-Type': 'application/json'}, {}
        client = create_api_client(max_attempts=1)
        with patch_sync_http(_mock):
            await client.get('/search', params={'q': 'hello world', 'page': 2})
        assert 'q=hello+world' in captured['url'] or 'q=hello%20world' in captured['url']
        assert 'page=2' in captured['url']


class TestErrorHandling:
    @pytest.mark.asyncio
    async def test_4xx_returns_err_no_retry(self):
        call_count = [0]
        def _mock(url, method, headers, body, timeout):
            call_count[0] += 1
            raise _HttpStatusError(404, {'message': 'not found'}, 'Not Found')
        client = create_api_client(max_attempts=3, delay_ms=0)
        with patch_sync_http(_mock):
            result = await client.get('/missing')
        assert isinstance(result, Err)
        assert result.error.status == 404
        assert result.error.code == 'HTTP_ERROR'
        assert call_count[0] == 1  # no retry on 4xx

    @pytest.mark.asyncio
    async def test_5xx_triggers_retries(self):
        call_count = [0]
        def _mock(url, method, headers, body, timeout):
            call_count[0] += 1
            if call_count[0] < 3:
                raise _HttpStatusError(500, {}, 'Internal Server Error')
            return 200, {'Content-Type': 'application/json'}, {'data': 'ok'}
        client = create_api_client(max_attempts=3, delay_ms=0)
        with patch_sync_http(_mock):
            result = await client.get('/flaky')
        assert isinstance(result, Ok)
        assert call_count[0] == 3

    @pytest.mark.asyncio
    async def test_network_error_returns_err(self):
        client = create_api_client(max_attempts=1)
        with patch_sync_http(make_network_err_http('connection refused')):
            result = await client.get('/api')
        assert isinstance(result, Err)
        assert result.error.code == 'NETWORK_ERROR'


class TestCircuitBreaker:
    @pytest.mark.asyncio
    async def test_circuit_opens_after_failures(self):
        call_count = [0]
        def _mock(url, method, headers, body, timeout):
            call_count[0] += 1
            raise _HttpStatusError(500, {}, 'Server Error')
        client = create_api_client(
            max_attempts=1,
            delay_ms=0,
            circuit_breaker=CircuitBreakerConfig(failure_threshold=2, reset_time_ms=60_000),
        )
        with patch_sync_http(_mock):
            await client.get('/a')
            await client.get('/b')
            result = await client.get('/c')
        assert isinstance(result, Err)
        assert result.error.code == 'CIRCUIT_OPEN'
        assert call_count[0] == 2  # third call blocked by circuit breaker


class TestCloneAndUse:
    @pytest.mark.asyncio
    async def test_clone_inherits_base_url_and_auth(self):
        captured = {}
        def _mock(url, method, headers, body, timeout):
            captured['url'] = url
            captured['headers'] = headers
            return 200, {'Content-Type': 'application/json'}, {}
        parent = create_api_client(
            base_url='https://api.example.com',
            auth=BearerAuth(token='tok'),
            max_attempts=1,
        )
        child = parent.clone(headers={'X-Tenant': 'acme'})
        with patch_sync_http(_mock):
            await child.get('/resource')
        assert captured['url'] == 'https://api.example.com/resource'
        assert captured['headers'].get('Authorization') == 'Bearer tok'
        assert captured['headers'].get('X-Tenant') == 'acme'

    @pytest.mark.asyncio
    async def test_use_adds_request_middleware(self):
        captured = {}
        def _mock(url, method, headers, body, timeout):
            captured['headers'] = headers
            return 200, {'Content-Type': 'application/json'}, {}
        client = create_api_client(max_attempts=1)
        def add_header(ctx: RequestContext) -> RequestContext:
            ctx.headers['X-Request-Id'] = 'req-123'
            return ctx
        client_with_mw = client.use(Middleware(request=add_header))
        with patch_sync_http(_mock):
            await client_with_mw.get('/data')
        assert captured['headers'].get('X-Request-Id') == 'req-123'

    @pytest.mark.asyncio
    async def test_use_adds_response_middleware(self):
        log = []
        def _mock(url, method, headers, body, timeout):
            return 200, {'Content-Type': 'application/json'}, {'x': 1}
        def log_status(ctx: ResponseContext) -> ResponseContext:
            log.append(ctx.status)
            return ctx
        client = create_api_client(max_attempts=1)
        client_with_mw = client.use(Middleware(response=log_status))
        with patch_sync_http(_mock):
            await client_with_mw.get('/x')
        assert log == [200]

    @pytest.mark.asyncio
    async def test_use_returns_new_client_original_unchanged(self):
        log = []
        def _mock(url, method, headers, body, timeout):
            return 200, {'Content-Type': 'application/json'}, {}
        def track(ctx: RequestContext) -> RequestContext:
            log.append('mw')
            return ctx
        base = create_api_client(max_attempts=1)
        with_mw = base.use(Middleware(request=track))
        with patch_sync_http(_mock):
            await base.get('/x')    # should NOT trigger middleware
            await with_mw.get('/x') # SHOULD trigger middleware
        assert log == ['mw']


def _serving(answers):
    """A transport that answers from a list: 'o' 200, 'c' 404, 's' 503, 'n' network, 't' timeout."""
    tries = []

    def transport(url, method, headers, body, timeout_s):
        tries.append(url)
        a = answers.pop(0) if answers else 'o'
        if a == 'n':
            raise ConnectionError('refused')
        if a == 't':
            raise TimeoutError()
        return {'o': 200, 'c': 404, 's': 503}[a], {}, {'v': 1}
    return transport, tries


class TestFixed29Nov2026:
    """Found while writing the api-client's rules (BUGS rows 236-243)."""

    @pytest.mark.asyncio
    async def test_the_breaker_is_asked_before_every_try(self):
        transport, tries = _serving(list('sss'))
        c = create_api_client(base_url='http://svc', max_attempts=3, delay_ms=0, transport=transport,
                              circuit_breaker=CircuitBreakerConfig(failure_threshold=2, reset_time_ms=10 ** 9))
        r = await c.get('/x')
        assert isinstance(r, Err) and r.error.code == 'CIRCUIT_OPEN' and len(tries) == 2

    @pytest.mark.asyncio
    async def test_a_client_error_sets_the_breaker_count_back(self):
        transport, tries = _serving(list('scs'))
        c = create_api_client(base_url='http://svc', max_attempts=1, delay_ms=0, transport=transport,
                              circuit_breaker=CircuitBreakerConfig(failure_threshold=2, reset_time_ms=10 ** 9))
        codes = []
        for _ in range(4):
            r = await c.get('/x')
            codes.append('ok' if isinstance(r, Ok) else r.error.code)
        assert codes == ['HTTP_ERROR', 'HTTP_ERROR', 'HTTP_ERROR', 'ok']

    @pytest.mark.asyncio
    async def test_timeouts_are_tried_again(self):
        transport, tries = _serving(list('tto'))
        r = await create_api_client(base_url='http://svc', max_attempts=3, delay_ms=0, transport=transport).get('/x')
        assert isinstance(r, Ok) and len(tries) == 3

    @pytest.mark.asyncio
    async def test_error_answers_go_through_the_response_middleware(self):
        transport, _ = _serving(list('c'))
        seen = []
        mw = Middleware(response=lambda ctx: (seen.append(ctx.status), ctx)[1])
        await create_api_client(base_url='http://svc', max_attempts=1, transport=transport).use(mw).get('/x')
        assert seen == [404]

    def test_query_and_join_as_in_typescript_and_go(self):
        build = _api_client_mod._build_url
        join = _api_client_mod._join_url
        assert build('http://svc', {'q': "a b!'()*", 'f': True}) == 'http://svc?q=a%20b%21%27%28%29%2A&f=true'
        assert join('http://svc//', '') == 'http://svc/' and join('http://svc/', '//x') == 'http://svc/x'

    @pytest.mark.asyncio
    async def test_a_slow_request_does_not_hold_up_other_tasks(self):
        import time as _time
        def slow(*a):
            _time.sleep(0.2)
            return 200, {}, {}
        ticks = [0]
        at_end = [0]
        async def ticker():
            for _ in range(30):
                ticks[0] += 1
                await asyncio.sleep(0.01)
        async def call():
            with patch.object(_api_client_mod, '_sync_http', slow):
                await create_api_client(base_url='http://svc', max_attempts=1).get('/x')
            at_end[0] = ticks[0]
        await asyncio.gather(call(), ticker())
        assert at_end[0] > 5
