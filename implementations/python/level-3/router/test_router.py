"""
Test suite for router primitive — Level 3
"""

import re
import sys
import os
import pytest

sys.path.insert(0, os.path.dirname(__file__))
from __init__ import router, NoMatch, Err  # type: ignore

# ─── Helpers ──────────────────────────────────────────────────────────────────

def is_ok(result) -> bool:
    from __init__ import Ok  # type: ignore
    return isinstance(result, Ok)


def is_err(result) -> bool:
    from __init__ import Err  # type: ignore
    return isinstance(result, Err)


# ─── Exact string match ────────────────────────────────────────────────────────

class TestExactStringMatch:
    def test_exact_match_routes_to_handler(self):
        r = (router()
             .route('/users', lambda inp, p: 'users list')
             .build())
        result = r.handle('/users')
        assert is_ok(result)
        assert result.value == 'users list'

    def test_no_match_returns_err(self):
        r = (router()
             .route('/users', lambda inp, p: 'users')
             .build())
        result = r.handle('/unknown')
        assert is_err(result)

    def test_multiple_exact_routes(self):
        r = (router()
             .route('/home', lambda inp, p: 'home')
             .route('/about', lambda inp, p: 'about')
             .build())
        assert r.handle('/home').value == 'home'
        assert r.handle('/about').value == 'about'


# ─── Path params ──────────────────────────────────────────────────────────────

class TestPathParams:
    def test_single_param_extracted(self):
        r = (router()
             .route('/users/:id', lambda inp, p: f"user-{p['id']}")
             .build())
        result = r.handle('/users/42')
        assert is_ok(result)
        assert result.value == 'user-42'

    def test_multiple_params_extracted(self):
        r = (router()
             .route('/users/:userId/posts/:postId',
                    lambda inp, p: f"user={p['userId']},post={p['postId']}")
             .build())
        result = r.handle('/users/99/posts/7')
        assert is_ok(result)
        assert result.value == 'user=99,post=7'

    def test_path_param_no_match_on_different_structure(self):
        r = (router()
             .route('/users/:id', lambda inp, p: 'matched')
             .build())
        result = r.handle('/users/42/extra')
        assert is_err(result)

    def test_handler_receives_params(self):
        received_params = {}

        def handler(inp, params):
            received_params.update(params)
            return 'ok'

        r = router().route('/items/:id', handler).build()
        r.handle('/items/abc')
        assert received_params == {'id': 'abc'}


# ─── match() method ───────────────────────────────────────────────────────────

class TestMatchMethod:
    def test_match_returns_ok_with_handler_and_params(self):
        r = (router()
             .route('/items/:id', lambda inp, p: p['id'])
             .build())
        m = r.match('/items/xyz')
        assert is_ok(m)
        assert callable(m.value['handler'])
        assert m.value['params'] == {'id': 'xyz'}

    def test_match_returns_err_with_no_match_reason(self):
        r = router().route('/users', lambda inp, p: 'users').build()
        m = r.match('/nope')
        assert is_err(m)
        assert isinstance(m.error, NoMatch)
        assert m.error.reason == 'NO_MATCH'


# ─── Regex match ──────────────────────────────────────────────────────────────

class TestRegexMatch:
    def test_regex_pattern_match(self):
        r = (router()
             .route(re.compile(r'^/api/v\d+/'), lambda inp, p: 'api versioned')
             .build())
        result = r.handle('/api/v2/users')
        assert is_ok(result)
        assert result.value == 'api versioned'

    def test_regex_no_match(self):
        r = (router()
             .route(re.compile(r'^/api/'), lambda inp, p: 'api')
             .build())
        result = r.handle('/other/path')
        assert is_err(result)

    def test_regex_capture_groups_exposed(self):
        r = (router()
             .route(re.compile(r'^/items/(\w+)$'),
                    lambda inp, p: f"item={p['_0']}")
             .build())
        result = r.handle('/items/foo')
        assert is_ok(result)
        assert result.value == 'item=foo'


# ─── Predicate match ──────────────────────────────────────────────────────────

class TestPredicateMatch:
    def test_predicate_function_match(self):
        r = (router()
             .route(lambda n: isinstance(n, int) and n > 100, lambda inp, p: 'big number')
             .route(lambda n: isinstance(n, int) and n > 0, lambda inp, p: 'small positive')
             .build())
        assert r.handle(200).value == 'big number'
        assert r.handle(5).value == 'small positive'

    def test_predicate_no_match(self):
        r = (router()
             .route(lambda x: x == 'exact', lambda inp, p: 'matched')
             .build())
        result = r.handle('other')
        assert is_err(result)

    def test_predicate_exception_treated_as_no_match(self):
        def bad_pred(x):
            raise RuntimeError('oops')

        r = router().route(bad_pred, lambda inp, p: 'matched').build()
        result = r.handle('anything')
        assert is_err(result)


# ─── Fallback ─────────────────────────────────────────────────────────────────

class TestFallback:
    def test_fallback_called_when_no_route_matches(self):
        r = (router()
             .route('/known', lambda inp, p: 'known')
             .fallback(lambda inp, p: 'fallback response')
             .build())
        result = r.handle('/unknown')
        assert is_ok(result)
        assert result.value == 'fallback response'

    def test_no_fallback_no_match_returns_err(self):
        r = router().route('/a', lambda inp, p: 'a').build()
        result = r.handle('/z')
        assert is_err(result)
        assert isinstance(result.error, Exception)


# ─── First route wins ─────────────────────────────────────────────────────────

class TestFirstRouteWins:
    def test_first_matching_route_wins(self):
        r = (router()
             .route('/path', lambda inp, p: 'first')
             .route('/path', lambda inp, p: 'second')
             .build())
        result = r.handle('/path')
        assert is_ok(result)
        assert result.value == 'first'


# ─── Immutability ─────────────────────────────────────────────────────────────

class TestImmutability:
    def test_route_addition_returns_new_builder(self):
        base = router().route('/a', lambda inp, p: 'a')
        extended = base.route('/b', lambda inp, p: 'b')

        r1 = base.build()
        r2 = extended.build()

        assert is_err(r1.handle('/b'))  # base doesn't have /b
        assert is_ok(r2.handle('/b'))   # extended does

    def test_fallback_addition_is_immutable(self):
        base = router().route('/a', lambda inp, p: 'a')
        with_fallback = base.fallback(lambda inp, p: 'fallback')

        r1 = base.build()
        r2 = with_fallback.build()

        assert is_err(r1.handle('/z'))
        assert r2.handle('/z').value == 'fallback'


# ─── Handler error propagation ────────────────────────────────────────────────

class TestHandlerErrors:
    def test_handler_exception_captured_as_err(self):
        def boom(inp, params):
            raise ValueError('handler exploded')

        r = router().route('/boom', boom).build()
        result = r.handle('/boom')
        assert is_err(result)
        assert 'handler exploded' in str(result.error)


# ─── Async handler ────────────────────────────────────────────────────────────

class TestAsyncHandler:
    @pytest.mark.asyncio
    async def test_async_handler_via_handle_async(self):
        import asyncio

        async def async_handler(inp, params):
            await asyncio.sleep(0)
            return 'async result'

        r = router().route('/async', async_handler).build()
        result = await r.handle_async('/async')
        assert is_ok(result)
        assert result.value == 'async result'


class TestFixed29Nov2026:
    """Found while writing the router's rules (BUGS rows 219-226)."""

    def test_a_named_regex_group_is_given_once(self):
        import re
        r = router().route(re.compile(r'^/u/(?P<id>\d+)/(\w+)$'), lambda i, p: p).build()
        assert r.handle('/u/7/x').value == {'id': '7', '_1': 'x'}

    def test_a_parameter_check_that_fails_passes_to_the_next_route(self):
        r = (router()
             .route('/users/:id', lambda i, p: 'by id ' + p['id'], params={'id': str.isdigit})
             .route('/users/:name', lambda i, p: 'by name ' + p['name'])
             .build())
        assert r.handle('/users/42').value == 'by id 42'
        assert r.handle('/users/me').value == 'by name me'

    def test_a_mounted_router_gets_the_rest_of_the_path(self):
        api = router().route('/', lambda i, p: 'api root').route('/users/:id', lambda i, p: 'user ' + p['id'])
        r = router().mount('/api', api).route('/apix', lambda i, p: 'apix').build()
        assert r.handle('/api/users/3').value == 'user 3'
        assert r.handle('/api').value == 'api root'
        assert r.handle('/apix').value == 'apix'
        assert isinstance(r.handle('/api/nothing'), Err)

    def test_a_mounted_fallback_keeps_its_prefix(self):
        api = router().fallback(lambda i, p: 'api 404')
        r = router().mount('/api', api).route('/api/late', lambda i, p: 'late').build()
        assert r.handle('/api/late').value == 'api 404'
