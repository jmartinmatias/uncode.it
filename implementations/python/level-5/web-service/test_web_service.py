"""Tests for web-service -- Level 5 Organism."""

from __future__ import annotations

import importlib.util
import os
import sys

import pytest

# -- Load module under test --------------------------------------------------

def _load_module(name: str, path: str):
    if name in sys.modules:
        return sys.modules[name]
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod

_here = os.path.dirname(os.path.abspath(__file__))
_mod = _load_module('test_l5_ws', os.path.join(_here, '__init__.py'))

WebService = _mod.WebService
WebServiceConfig = _mod.WebServiceConfig
RouteConfig = _mod.RouteConfig
web_service = _mod.web_service
Response = _mod.Response

_gw_mod = _load_module('test_l5_ws_gw', os.path.join(
    _here, '..', '..', 'level-4', 'api-gateway', '__init__.py'))
Request = _gw_mod.Request

_auth_mod = _load_module('test_l5_ws_auth', os.path.join(
    _here, '..', '..', 'level-4', 'auth-system', '__init__.py'))
AuthConfig = _auth_mod.AuthConfig


# -- Helpers -----------------------------------------------------------------

def _ok(x):
    return type(x).__name__ == 'Ok'

def _err(x):
    return type(x).__name__ == 'Err'


# -- Tests -------------------------------------------------------------------

class TestWebServiceLifecycle:
    """Service start/stop lifecycle."""

    @pytest.mark.asyncio
    async def test_start_stop(self):
        svc = web_service(WebServiceConfig(name='test'))
        await svc.start()
        assert svc.status()['running'] is True
        await svc.stop()
        assert svc.status()['running'] is False

    @pytest.mark.asyncio
    async def test_async_context_manager(self):
        async with WebService(WebServiceConfig(name='ctx-test')) as svc:
            assert svc.status()['running'] is True
        assert svc.status()['running'] is False

    @pytest.mark.asyncio
    async def test_double_start_is_safe(self):
        async with WebService() as svc:
            await svc.start()  # should be idempotent
            assert svc.status()['running'] is True


class TestWebServiceRouting:
    """Route registration and request handling."""

    @pytest.mark.asyncio
    async def test_basic_route(self):
        config = WebServiceConfig(name='routing-test')
        async with WebService(config) as svc:
            svc.route('GET', '/hello', lambda req, params: Response(
                status=200, body={'message': 'hello'},
            ))
            resp = await svc.handle(Request(method='GET', path='/hello'))
            assert resp.status == 200
            assert resp.body == {'message': 'hello'}

    @pytest.mark.asyncio
    async def test_route_from_config(self):
        config = WebServiceConfig(
            name='cfg-route',
            routes=[RouteConfig(
                method='GET',
                path='/items',
                handler=lambda req, params: Response(
                    status=200, body={'items': []},
                ),
            )],
        )
        async with WebService(config) as svc:
            resp = await svc.handle(Request(method='GET', path='/items'))
            assert resp.status == 200
            assert resp.body == {'items': []}

    @pytest.mark.asyncio
    async def test_not_found(self):
        async with WebService() as svc:
            resp = await svc.handle(Request(method='GET', path='/nope'))
            assert resp.status == 404

    @pytest.mark.asyncio
    async def test_health_endpoint(self):
        async with WebService() as svc:
            resp = await svc.handle(Request(method='GET', path='/health'))
            assert resp.status == 200
            assert 'state' in resp.body


class TestWebServiceAuth:
    """Authentication and authorization through routes."""

    @pytest.mark.asyncio
    async def test_auth_required_rejects_without_token(self):
        config = WebServiceConfig(
            auth=AuthConfig(
                permissions={'admin': ['read', 'write']},
            ),
        )
        async with WebService(config) as svc:
            svc.route('GET', '/secret', lambda req, params: Response(
                status=200, body={'secret': 42},
            ), auth_required=True, auth_action='read')

            resp = await svc.handle(Request(method='GET', path='/secret'))
            assert resp.status == 401

    @pytest.mark.asyncio
    async def test_auth_required_accepts_valid_token(self):
        config = WebServiceConfig(
            auth=AuthConfig(
                permissions={'admin': ['read', 'write']},
            ),
        )
        async with WebService(config) as svc:
            # Register user and get token
            svc.auth.register_user('alice', 'pass123', ['admin'])
            result = await svc.auth.authenticate({
                'type': 'jwt',
                'username': 'alice',
                'password': 'pass123',
            })
            assert _ok(result)
            token = result.value.token

            svc.route('GET', '/secret', lambda req, params: Response(
                status=200, body={'secret': 42},
            ), auth_required=True, auth_action='read')

            resp = await svc.handle(Request(
                method='GET',
                path='/secret',
                headers={'Authorization': f'Bearer {token}'},
            ))
            assert resp.status == 200
            assert resp.body == {'secret': 42}

    @pytest.mark.asyncio
    async def test_auth_forbidden(self):
        config = WebServiceConfig(
            auth=AuthConfig(
                permissions={'viewer': ['read']},
            ),
        )
        async with WebService(config) as svc:
            svc.auth.register_user('bob', 'pass', ['viewer'])
            result = await svc.auth.authenticate({
                'type': 'jwt',
                'username': 'bob',
                'password': 'pass',
            })
            token = result.value.token

            svc.route('DELETE', '/items/:id', lambda req, params: Response(
                status=200, body={'deleted': True},
            ), auth_required=True, auth_action='delete')

            resp = await svc.handle(Request(
                method='DELETE',
                path='/items/1',
                headers={'Authorization': f'Bearer {token}'},
            ))
            assert resp.status == 403


class TestWebServiceHealth:
    """Health report aggregation."""

    @pytest.mark.asyncio
    async def test_health_report_healthy(self):
        async with WebService() as svc:
            report = svc.health()
            assert report.status == 'healthy'
            assert len(report.organs) >= 4
            assert all(o.healthy for o in report.organs)
            assert report.uptime >= 0

    @pytest.mark.asyncio
    async def test_health_report_organ_names(self):
        async with WebService() as svc:
            report = svc.health()
            names = {o.name for o in report.organs}
            assert 'api-gateway' in names
            assert 'auth-system' in names
            assert 'event-bus' in names


class TestWebServiceEventBus:
    """Internal event routing."""

    @pytest.mark.asyncio
    async def test_events_published_on_lifecycle(self):
        events = []
        svc = WebService()
        svc.on('service.started', lambda e: events.append(e.topic))
        svc.on('service.stopped', lambda e: events.append(e.topic))

        await svc.start()
        await svc.stop()

        assert 'service.started' in events
        assert 'service.stopped' in events

    @pytest.mark.asyncio
    async def test_events_on_request(self):
        events = []
        async with WebService() as svc:
            svc.on('request.received', lambda e: events.append('received'))
            svc.on('request.completed', lambda e: events.append('completed'))

            svc.route('GET', '/ping', lambda req, params: Response(
                status=200, body='pong',
            ))
            await svc.handle(Request(method='GET', path='/ping'))

        assert 'received' in events
        assert 'completed' in events


class TestWebServiceWorkflow:
    """Workflow orchestration through the service."""

    @pytest.mark.asyncio
    async def test_define_and_run_workflow(self):
        _te_mod_local = _load_module('test_l5_ws_te', os.path.join(
            _here, '..', '..', 'level-4', 'task-engine', '__init__.py'))
        Step = _te_mod_local.Step

        async with WebService() as svc:
            svc.define_workflow('double', [
                Step(name='compute', fn=lambda x: x * 2),
            ])
            result = await svc.run_workflow('double', 5)
            assert _ok(result)
            assert result.value == 10


class TestWebServiceOrganAccessors:
    """Direct access to composed organs."""

    @pytest.mark.asyncio
    async def test_organ_accessors(self):
        async with WebService() as svc:
            assert svc.gateway is not None
            assert svc.auth is not None
            assert svc.bus is not None
            assert svc.engine is not None
            assert svc.notifications is not None

    @pytest.mark.asyncio
    async def test_status_includes_name(self):
        async with WebService(WebServiceConfig(name='my-app')) as svc:
            s = svc.status()
            assert s['name'] == 'my-app'
            assert s['running'] is True


# ─── Found while writing the service's lifecycle rules (29 Nov 2026) ───

def _with_pipeline():
    return web_service(WebServiceConfig(pipeline=_mod.DataPipelineConfig()))


@pytest.mark.asyncio
async def test_a_failed_start_leaves_nothing_running():
    svc = _with_pipeline()

    async def boom():
        raise RuntimeError('no disk')
    svc._pipeline.start = boom
    with pytest.raises(Exception):
        await svc.start()
    assert svc.status()['running'] is False
    assert svc.gateway.status()['state'] != 'running'


@pytest.mark.asyncio
async def test_a_failed_stop_still_stops_the_rest():
    svc = _with_pipeline()
    await svc.start()

    async def boom():
        raise RuntimeError('stuck')
    svc._pipeline.stop = boom
    with pytest.raises(Exception):
        await svc.stop()
    assert svc.gateway.status()['state'] != 'running' and svc.status()['running'] is False


@pytest.mark.asyncio
async def test_a_stopped_service_says_stopped():
    svc = web_service(WebServiceConfig())
    assert svc.health().status == 'stopped'


class TestAccessIsCheckedOnEveryRequest:
    """25 Dec 2026: the check was made in the handler, which a cached answer does not reach."""

    @pytest.mark.asyncio
    async def test_a_revoked_session_gets_no_cached_page(self):
        svc = web_service(WebServiceConfig(auth=AuthConfig(permissions={'user': ['read']}, password_iterations=1)))
        svc.auth.register_user('alice', 'pw')
        calls = []
        svc.route('GET', '/me', lambda req, params: calls.append(1) or {'user': req.headers['x-user-id']},
                  auth_required=True, auth_action='read')
        async with svc:
            session = (await svc.auth.authenticate({'type': 'jwt', 'username': 'alice', 'password': 'pw'})).value

            async def ask():
                return await svc.handle(Request(method='GET', path='/me', headers={'Authorization': f'Bearer {session.token}'}))
            first, second = await ask(), await ask()
            assert (first.status, second.status, len(calls)) == (200, 200, 1) and second.headers['X-Cache'] == 'HIT'
            svc.auth.revoke(session.session_id)
            assert (await ask()).status == 401

    @pytest.mark.asyncio
    async def test_who_asks_is_never_taken_from_the_request(self):
        svc = web_service(WebServiceConfig())
        svc.route('GET', '/who', lambda req, params: {'user': req.headers.get('x-user-id')})
        async with svc:
            answer = await svc.handle(Request(method='GET', path='/who', headers={'x-user-id': 'admin'}))
            assert answer.body == {'user': None}


def test_a_setting_nothing_read_is_gone_and_no_other_takes_its_place():
    """25 Dec 2026. The settings that stood after `port` are given by name: by position each would
    have moved one place up, and `WebServiceConfig('app', 3000)` would have set the routes."""
    for call in (lambda: WebServiceConfig('app', 3000), lambda: WebServiceConfig(port=3000)):
        with pytest.raises(TypeError):
            call()
    assert WebServiceConfig('app').name == 'app'
