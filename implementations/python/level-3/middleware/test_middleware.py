"""
Test suite for middleware primitive — Level 3 Python
Onion-pattern composable request/response interceptors.
"""

import pytest
import sys
import os

# Add level-3/middleware to path so we can import it
sys.path.insert(0, os.path.dirname(__file__))

from middleware import middleware, compose_middleware, Middleware, Ok, Err, ok, err


class TestBasicPassThrough:
    """Test basic middleware pass-through behaviour."""

    @pytest.mark.asyncio
    async def test_single_middleware_pass_through(self):
        """Single middleware calling next() returns input as output."""
        async def passthrough(input_val, next_fn):
            return await next_fn()

        m = middleware(passthrough)
        result = await m.run('hello')
        assert isinstance(result, Ok)
        assert result.value == 'hello'

    @pytest.mark.asyncio
    async def test_modify_input_before_next(self):
        """Middleware can transform input before passing to next."""
        async def upper(input_val, next_fn):
            return await next_fn(input_val.upper())

        m = middleware(upper)
        result = await m.run('hello')
        assert isinstance(result, Ok)
        assert result.value == 'HELLO'

    @pytest.mark.asyncio
    async def test_modify_output_after_next(self):
        """Middleware can transform the output of next()."""
        async def doubler(input_val, next_fn):
            out = await next_fn()
            return out * 2

        m = middleware(doubler)
        result = await m.run(5)
        assert isinstance(result, Ok)
        assert result.value == 10


class TestShortCircuit:
    """Test short-circuit behaviour when next() is not called."""

    @pytest.mark.asyncio
    async def test_short_circuit_without_calling_next(self):
        """Not calling next() stops the chain early."""
        log = []

        async def short_circuit(input_val, next_fn):
            log.append('short')
            return 'short-circuited'

        async def should_not_run(input_val, next_fn):
            log.append('second')
            return await next_fn()

        chain = compose_middleware(middleware(short_circuit), middleware(should_not_run))
        result = await chain.run('input')

        assert isinstance(result, Ok)
        assert result.value == 'short-circuited'
        assert log == ['short']


class TestComposeOrder:
    """Test that composition order is correct (m1 outermost)."""

    @pytest.mark.asyncio
    async def test_compose_order_m1_outermost(self):
        """m1 wraps m2: m1 before runs first, m1 after runs last."""
        order = []

        async def m1(input_val, next_fn):
            order.append(1)
            out = await next_fn()
            order.append(4)
            return out

        async def m2(input_val, next_fn):
            order.append(2)
            out = await next_fn()
            order.append(3)
            return out

        chain = compose_middleware(middleware(m1), middleware(m2))
        result = await chain.run('test')

        assert isinstance(result, Ok)
        assert order == [1, 2, 3, 4]

    @pytest.mark.asyncio
    async def test_compose_instance_method(self):
        """Middleware.compose() produces same ordering as compose_middleware()."""
        order = []

        async def m1(input_val, next_fn):
            order.append('m1-before')
            out = await next_fn()
            order.append('m1-after')
            return out

        async def m2(input_val, next_fn):
            order.append('m2-before')
            out = await next_fn()
            order.append('m2-after')
            return out

        chain = middleware(m1).compose(middleware(m2))
        await chain.run('test')

        assert order[0] == 'm1-before'
        assert order[1] == 'm2-before'
        assert order[2] == 'm2-after'
        assert order[3] == 'm1-after'


class TestUseImmutability:
    """Test that .use() is immutable."""

    @pytest.mark.asyncio
    async def test_use_appends_handler_returns_new_chain(self):
        """use() returns new chain with handler appended."""
        log = []

        async def first(input_val, next_fn):
            log.append('first')
            return await next_fn()

        async def second(input_val, next_fn):
            log.append('second')
            return await next_fn()

        m1 = middleware(first)
        m2 = m1.use(second)

        # Run m1 first — only 'first' should be logged
        await m1.run('test')
        assert log == ['first']

        # Run m2 — both 'first' and 'second' should be logged
        await m2.run('test')
        assert log == ['first', 'first', 'second']

    @pytest.mark.asyncio
    async def test_use_does_not_mutate_original(self):
        """Adding a handler via .use() must not modify the original chain."""
        log = []

        async def original_fn(input_val, next_fn):
            log.append('original')
            return await next_fn()

        original = middleware(original_fn)

        # Add a handler (result discarded)
        _ = original.use(lambda i, n: n())

        # Run original — only 'original' should appear
        await original.run('test')
        assert log == ['original']


class TestErrorPropagation:
    """Test error handling and propagation."""

    @pytest.mark.asyncio
    async def test_error_in_handler_captured_as_err(self):
        """Thrown exceptions are wrapped in Err."""
        async def boom(input_val, next_fn):
            raise ValueError('boom')

        m = middleware(boom)
        result = await m.run('test')
        assert isinstance(result, Err)
        assert isinstance(result.error, ValueError)
        assert str(result.error) == 'boom'

    @pytest.mark.asyncio
    async def test_error_from_inner_handler_propagates(self):
        """Errors from inner middleware propagate through the chain."""
        async def outer(input_val, next_fn):
            return await next_fn()

        async def inner(input_val, next_fn):
            raise RuntimeError('inner-boom')

        chain = compose_middleware(middleware(outer), middleware(inner))
        result = await chain.run('test')

        assert isinstance(result, Err)
        assert isinstance(result.error, RuntimeError)
        assert str(result.error) == 'inner-boom'

    @pytest.mark.asyncio
    async def test_error_can_be_caught_and_recovered(self):
        """Outer middleware can catch errors from inner middleware."""
        async def catcher(input_val, next_fn):
            try:
                return await next_fn()
            except Exception as e:
                return f'caught: {e}'

        async def throws(input_val, next_fn):
            raise ValueError('oops')

        chain = compose_middleware(middleware(catcher), middleware(throws))
        result = await chain.run('test')

        assert isinstance(result, Ok)
        assert result.value == 'caught: oops'


class TestEndToEnd:
    """End-to-end transformation scenarios."""

    @pytest.mark.asyncio
    async def test_three_middleware_transformation(self):
        """Three middlewares applied sequentially transform the value."""
        async def add1(input_val, next_fn):
            return await next_fn(input_val + 1)

        async def mul2(input_val, next_fn):
            return await next_fn(input_val * 2)

        async def sub3(input_val, next_fn):
            return await next_fn(input_val - 3)

        chain = compose_middleware(
            middleware(add1),
            middleware(mul2),
            middleware(sub3),
        )
        # (5 + 1) * 2 - 3 = 9
        result = await chain.run(5)
        assert isinstance(result, Ok)
        assert result.value == 9

    @pytest.mark.asyncio
    async def test_middleware_can_log_and_pass_through(self):
        """Middleware logging pattern works without disrupting flow."""
        log = []

        async def logger(input_val, next_fn):
            log.append(f'req: {input_val}')
            out = await next_fn()
            log.append(f'res: {out}')
            return out

        async def handler(input_val, next_fn):
            return f'handled: {input_val}'

        chain = compose_middleware(middleware(logger), middleware(handler))
        result = await chain.run('ping')

        assert isinstance(result, Ok)
        assert result.value == 'handled: ping'
        assert log[0] == 'req: ping'
        assert log[1] == 'res: handled: ping'

    @pytest.mark.asyncio
    async def test_async_probe_works_in_middleware(self):
        """Middleware can perform async operations."""
        import asyncio

        async def async_transform(input_val, next_fn):
            await asyncio.sleep(0)  # simulate async work
            return await next_fn(input_val + '-async')

        m = middleware(async_transform)
        result = await m.run('data')
        assert isinstance(result, Ok)
        assert result.value == 'data-async'
