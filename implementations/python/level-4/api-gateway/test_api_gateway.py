"""Tests for api-gateway — Level 4"""

import importlib.util
import os
import sys

import pytest

# ─── Load module via importlib ────────────────────────────────────────────────

_here = os.path.dirname(os.path.abspath(__file__))

def _load_module(name, path):
    if name in sys.modules:
        return sys.modules[name]
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod

_mod = _load_module('test_l4_api_gateway', os.path.join(_here, '__init__.py'))
api_gateway = _mod.api_gateway
Gateway = _mod.Gateway
GatewayConfig = _mod.GatewayConfig
Request = _mod.Request
Response = _mod.Response


# ─── Tests ────────────────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_gateway_lifecycle():
    """Gateway can start and stop."""
    gw = api_gateway()
    async with gw:
        status = gw.status()
        assert status['state'] == 'running'
        assert status['requests'] == 0
    assert gw.status()['state'] == 'stopped'


@pytest.mark.asyncio
async def test_route_and_handle():
    """Routes match and handlers return responses."""
    gw = api_gateway()
    gw.route('GET', '/users', lambda req, params: {'users': []})

    async with gw:
        resp = await gw.handle(Request(method='GET', path='/users'))
        assert resp.status == 200
        assert resp.body == {'users': []}


@pytest.mark.asyncio
async def test_route_with_params():
    """Path parameters are extracted and passed to handler."""
    gw = api_gateway()
    gw.route('GET', '/users/:id', lambda req, params: {'id': params['id']})

    async with gw:
        resp = await gw.handle(Request(method='GET', path='/users/42'))
        assert resp.status == 200
        assert resp.body == {'id': '42'}


@pytest.mark.asyncio
async def test_404_no_route():
    """Returns 404 when no route matches."""
    gw = api_gateway()
    async with gw:
        resp = await gw.handle(Request(method='GET', path='/nonexistent'))
        assert resp.status == 404


@pytest.mark.asyncio
async def test_health_endpoint():
    """Built-in /health endpoint returns status."""
    gw = api_gateway()
    async with gw:
        resp = await gw.handle(Request(method='GET', path='/health'))
        assert resp.status == 200
        assert 'state' in resp.body
        assert resp.body['state'] == 'running'


@pytest.mark.asyncio
async def test_rate_limiting():
    """Returns 429 when rate limit is exceeded."""
    config = GatewayConfig(rate_limit_max=3, rate_limit_window_ms=60000)
    gw = api_gateway(config)
    gw.route('GET', '/test', lambda req, params: 'ok')

    async with gw:
        for _ in range(3):
            resp = await gw.handle(Request(method='GET', path='/test', headers={'x-client-id': 'c1'}))
            assert resp.status == 200

        resp = await gw.handle(Request(method='GET', path='/test', headers={'x-client-id': 'c1'}))
        assert resp.status == 429


@pytest.mark.asyncio
async def test_response_caching():
    """GET responses are cached."""
    call_count = 0

    def handler(req, params):
        nonlocal call_count
        call_count += 1
        return {'count': call_count}

    gw = api_gateway()
    gw.route('GET', '/cached', handler)

    async with gw:
        r1 = await gw.handle(Request(method='GET', path='/cached'))
        assert r1.status == 200
        assert r1.headers.get('X-Cache') == 'MISS'

        r2 = await gw.handle(Request(method='GET', path='/cached'))
        assert r2.status == 200
        assert r2.headers.get('X-Cache') == 'HIT'
        # Handler should only be called once
        assert call_count == 1


@pytest.mark.asyncio
async def test_middleware_chain():
    """Middleware functions are called in order."""
    call_order = []

    async def mw1(input_val, next_fn):
        call_order.append('mw1:before')
        result = await next_fn(input_val)
        call_order.append('mw1:after')
        return result

    async def mw2(input_val, next_fn):
        call_order.append('mw2:before')
        result = await next_fn(input_val)
        call_order.append('mw2:after')
        return result

    gw = api_gateway()
    gw.use(mw1)
    gw.use(mw2)
    gw.route('GET', '/mw-test', lambda req, params: 'ok')

    async with gw:
        resp = await gw.handle(Request(method='GET', path='/mw-test'))
        assert resp.status == 200
        assert call_order == ['mw1:before', 'mw2:before', 'mw2:after', 'mw1:after']


@pytest.mark.asyncio
async def test_cors_preflight():
    """OPTIONS request returns CORS headers."""
    config = GatewayConfig(cors_origins=['https://example.com'])
    gw = api_gateway(config)

    async with gw:
        # Changed 29 Nov 2026: a preflight carries the Origin it asks for, and the answer names that
        # one origin (it used to join every allowed origin into one header).
        resp = await gw.handle(Request(method='OPTIONS', path='/any', headers={'Origin': 'https://example.com'}))
        assert resp.status == 204
        assert resp.headers['Access-Control-Allow-Origin'] == 'https://example.com'


@pytest.mark.asyncio
async def test_error_handling():
    """Handler exceptions return 500."""
    def bad_handler(req, params):
        raise ValueError('oops')

    gw = api_gateway()
    gw.route('GET', '/fail', bad_handler)

    async with gw:
        resp = await gw.handle(Request(method='GET', path='/fail'))
        assert resp.status == 500
        assert gw.status()['errors'] >= 1


@pytest.mark.asyncio
async def test_event_emission():
    """Gateway emits request/response events."""
    events = []
    gw = api_gateway()
    gw.route('GET', '/events', lambda req, params: 'ok')
    gw.on('request', lambda e: events.append('request'))
    gw.on('response', lambda e: events.append('response'))

    async with gw:
        await gw.handle(Request(method='GET', path='/events'))

    assert 'request' in events
    assert 'response' in events


@pytest.mark.asyncio
async def test_response_time_header():
    """Responses include X-Response-Time header."""
    gw = api_gateway()
    gw.route('GET', '/timed', lambda req, params: 'ok')

    async with gw:
        resp = await gw.handle(Request(method='GET', path='/timed'))
        assert 'X-Response-Time' in resp.headers


@pytest.mark.asyncio
async def test_request_counting():
    """Gateway tracks request count."""
    gw = api_gateway()
    gw.route('GET', '/count', lambda req, params: 'ok')

    async with gw:
        for _ in range(5):
            await gw.handle(Request(method='GET', path='/count'))
        assert gw.status()['requests'] == 5


# ─── Found while writing the gateway's rules (29 Nov 2026, BUGS rows 276-283) ───

async def _two_users():
    gw = api_gateway(GatewayConfig(cache_ttl_ms=60_000))
    async def auth(req, nxt):
        if not req.headers.get('Authorization'):
            return Response(status=401, body='no')
        return await nxt(req)
    gw.use(auth)
    gw.route('GET', '/me', lambda req, p: req.headers['Authorization'])
    await gw.start()
    return gw


@pytest.mark.asyncio
async def test_a_cached_page_goes_only_to_the_same_user():
    gw = await _two_users()
    a = await gw.handle(Request(method='GET', path='/me', headers={'Authorization': 'Bearer alice'}))
    b = await gw.handle(Request(method='GET', path='/me', headers={'Authorization': 'Bearer bob'}))
    assert a.body == 'Bearer alice' and b.body == 'Bearer bob'


@pytest.mark.asyncio
async def test_no_credentials_never_reach_the_cache():
    gw = await _two_users()
    await gw.handle(Request(method='GET', path='/me', headers={'Authorization': 'Bearer alice'}))
    n = await gw.handle(Request(method='GET', path='/me'))
    assert n.status == 401


@pytest.mark.asyncio
async def test_a_stopped_gateway_answers_503():
    gw = api_gateway()
    gw.route('GET', '/x', lambda req, p: 'x')
    assert (await gw.handle(Request(method='GET', path='/x'))).status == 503


@pytest.mark.asyncio
async def test_cors_names_one_origin():
    gw = api_gateway(GatewayConfig(cors_origins=['https://a.example', 'https://b.example']))
    gw.route('GET', '/x', lambda req, p: 'x')
    await gw.start()
    r = await gw.handle(Request(method='GET', path='/x', headers={'Origin': 'https://b.example'}))
    assert r.headers['Access-Control-Allow-Origin'] == 'https://b.example'


def test_rate_limiter_drops_clients_with_nothing_left_in_the_window():
    # Added 29 Nov 2026: a client was kept for ever once seen, so a stream of new clients grew the
    # rate limiter without end.
    rl = _mod._RateLimiter(1000, 5)
    for i in range(5000):
        rl.allow(f"client-{i}", 0)
    for _ in range(1100):
        rl.allow("steady", 5000)
    assert len(rl._clients) <= 2


@pytest.mark.asyncio
async def test_a_request_cannot_choose_its_own_rate_limit_bucket():
    """Decision 7, 30 Nov 2026: who is asking is what the host says, not what the request says."""
    gw = api_gateway(GatewayConfig(rate_limit_max=2, rate_limit_window_ms=60000))
    gw.route('GET', '/t', lambda req, params: 'ok')
    async with gw:
        codes = [(await gw.handle(Request(method='GET', path='/t', headers={'x-client-id': 'made-up-%d' % i}))).status for i in range(4)]
        assert codes == [200, 200, 429, 429]   # a new header each time is still one caller
        named = (await gw.handle(Request(method='GET', path='/t', client_id='10.0.0.7'))).status
        assert named == 200                    # a caller the host names has its own bucket


@pytest.mark.asyncio
async def test_the_cache_never_gives_one_callers_answer_to_another():
    """6 Dec 2026: only the Authorization and Cookie headers told callers apart, so a caller named by
    an X-API-Key header (or by AUTHORIZATION) was served the first caller's answer and its cookie."""
    gw = api_gateway(GatewayConfig(cache_ttl_ms=60_000))
    gw.route('GET', '/me', lambda req, params: {'who': req.headers.get('X-API-Key') or req.headers.get('AUTHORIZATION')})
    gw.route('GET', '/login', lambda req, params: Response(status=200, body='in', headers={'Set-Cookie': 'sid=' + req.headers['X-API-Key']}))
    gw.route('GET', '/q', lambda req, params: dict(req.query))
    async with gw:
        async def get(path, headers=None, query=None):
            return await gw.handle(Request(method='GET', path=path, headers=headers or {}, query=query or {}))
        assert (await get('/me', {'X-API-Key': 'alice'})).body == {'who': 'alice'}
        assert (await get('/me', {'X-API-Key': 'bob'})).body == {'who': 'bob'}
        assert (await get('/me', {'AUTHORIZATION': 'carol'})).body == {'who': 'carol'}
        assert (await get('/me', {'AUTHORIZATION': 'dave'})).body == {'who': 'dave'}
        assert (await get('/me', {'x-api-key': 'alice'})).headers.get('X-Cache') == 'HIT'   # the same caller, any spelling
        await get('/login', {'X-API-Key': 'alice'})
        again = await get('/login', {'X-API-Key': 'alice'})
        assert again.headers.get('X-Cache') != 'HIT'              # an answer that sets a cookie is not stored
        assert (await get('/q', query={'a': '1&b=2'})).body == {'a': '1&b=2'}
        assert (await get('/q', query={'a': '1', 'b': '2'})).body == {'a': '1', 'b': '2'}


@pytest.mark.asyncio
async def test_cache_vary_headers_narrows_what_tells_callers_apart():
    gw = api_gateway(GatewayConfig(cache_ttl_ms=60_000, cache_vary_headers=['X-API-Key']))
    gw.route('GET', '/me', lambda req, params: req.headers.get('X-API-Key'))
    async with gw:
        a = await gw.handle(Request(method='GET', path='/me', headers={'X-API-Key': 'alice', 'User-Agent': 'one'}))
        b = await gw.handle(Request(method='GET', path='/me', headers={'X-API-Key': 'alice', 'User-Agent': 'two'}))
        c = await gw.handle(Request(method='GET', path='/me', headers={'X-API-Key': 'bob', 'User-Agent': 'one'}))
        assert a.body == 'alice' and b.headers.get('X-Cache') == 'HIT' and c.body == 'bob'


@pytest.mark.asyncio
async def test_a_routes_check_is_asked_before_the_cache_and_a_new_route_is_seen():
    """`before` (25 Dec 2026): a check in the handler is not made for an answer from the cache."""
    gw, calls, may = api_gateway(), [], {'enter': True}

    async def before(req, params):
        return None if may['enter'] else Response(status=401, body=params)
    gw.route('GET', '/page/:id', lambda req, params: calls.append(1) or {'page': params['id']}, before=before)
    ask = lambda path: gw.handle(Request(method='GET', path=path))
    async with gw:
        first, second = await ask('/page/7'), await ask('/page/7')
        assert (first.status, second.status, second.headers['X-Cache'], len(calls)) == (200, 200, 'HIT', 1)
        may['enter'] = False
        refused = await ask('/page/7')
        assert (refused.status, refused.body, len(calls)) == (401, {'id': '7'}, 1)
        assert (await ask('/new')).status == 404
        gw.route('GET', '/new', lambda req, params: 'here')
        assert (await ask('/new')).body == 'here'


@pytest.mark.asyncio
async def test_refused_credentials_are_rate_limited():
    """6 Dec 2026 (Lean: gateway_refused_logins_are_limited): the rate limit came after the middleware
    that checks credentials, so a client could try credentials at any rate."""
    tried = []

    async def auth(req, next_fn):
        tried.append(req.headers.get('Authorization'))
        return Response(status=401, body='no')
    gw = api_gateway(GatewayConfig(rate_limit_max=3, rate_limit_window_ms=60000))
    gw.use(auth)
    gw.route('GET', '/t', lambda req, params: 'ok')
    async with gw:
        codes = [(await gw.handle(Request(method='GET', path='/t', headers={'Authorization': 'guess-%d' % i}, client_id='c1'))).status for i in range(8)]
    assert codes == [401, 401, 401, 429, 429, 429, 429, 429] and len(tried) == 3


@pytest.mark.asyncio
async def test_the_auth_systems_middleware_guards_the_gateway():
    """25 Dec 2026 (S5): plugged in as the spec says, it let every request through, whatever its token."""
    auth_mod = _load_module('test_gw_auth', os.path.join(_here, '..', 'auth-system', '__init__.py'))
    auth = auth_mod.auth_system(auth_mod.AuthConfig(password_iterations=1))
    auth.register_user('alice', 'pw')
    session = (await auth.authenticate({'type': 'jwt', 'username': 'alice', 'password': 'pw'})).value
    gw = api_gateway(GatewayConfig(rate_limit_max=1000))
    gw.use(auth.get_middleware())
    gw.route('GET', '/protected', lambda req, params: {'user': req.session.user_id})

    async def ask(headers):
        return await gw.handle(Request(method='GET', path='/protected', headers=headers))
    async with gw:
        for headers in ({}, {'Authorization': ''}, {'Authorization': 'Bearer nonsense'}, {'Authorization': 'Basic x'}):
            refused = await ask(headers)
            assert refused.status == 401 and set(refused.body) == {'error'}, headers
        for name in ('Authorization', 'authorization'):
            answer = await ask({name: f'Bearer {session.token}'})
            assert (answer.status, answer.body) == (200, {'user': 'alice'})
        auth.revoke(session.session_id)
        assert (await ask({'Authorization': f'Bearer {session.token}'})).status == 401


@pytest.mark.asyncio
async def test_a_handlers_own_dict_is_a_body_and_not_an_answer():
    """Only a middleware's dict is read as an answer; a handler may have a field named status."""
    gw = api_gateway()
    gw.route('GET', '/order', lambda req, params: {'status': 404, 'body': 'of the parcel'})
    async with gw:
        answer = await gw.handle(Request(method='GET', path='/order'))
        assert answer.status == 200 and answer.body == {'status': 404, 'body': 'of the parcel'}


def test_a_setting_nothing_read_is_gone_and_no_other_takes_its_place():
    """25 Dec 2026. The settings that stood after `port` are given by name: by position each would
    have moved one place up, and `GatewayConfig(3000)` would have set the window of the rate limit to 3 seconds."""
    for call in (lambda: GatewayConfig(3000), lambda: GatewayConfig(port=3000)):
        with pytest.raises(TypeError):
            call()
    assert GatewayConfig(rate_limit_max=5).rate_limit_max == 5
