"""Tests for agent -- Level 5 Organism."""

from __future__ import annotations

import asyncio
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
_mod = _load_module('test_l5_agent', os.path.join(_here, '__init__.py'))

Agent = _mod.Agent
AgentConfig = _mod.AgentConfig
PlannerConfig = _mod.PlannerConfig
MemoryConfig = _mod.MemoryConfig
SafetyConfig = _mod.SafetyConfig
SimpleTool = _mod.SimpleTool
PlanStep = _mod.PlanStep
MemorySnapshot = _mod.MemorySnapshot
agent_factory = _mod.agent


# -- Helpers -----------------------------------------------------------------

def _ok(x):
    return type(x).__name__ == 'Ok'

def _err(x):
    return type(x).__name__ == 'Err'


def _make_tool(name, fn=None, cost=0.0):
    return SimpleTool(name=name, description=f'Tool: {name}',
                      _fn=fn or (lambda x: x), cost=cost)


# -- Tests -------------------------------------------------------------------

class TestAgentBasic:
    """Basic agent creation and status."""

    def test_factory(self):
        ag = agent_factory(AgentConfig(name='test'))
        assert ag.status().state == 'idle'

    def test_status(self):
        ag = Agent(AgentConfig(name='my-agent'))
        s = ag.status()
        assert s.state == 'idle'
        assert s.current_task is None
        assert s.total_cost == 0.0

    def test_stop(self):
        ag = Agent()
        ag.stop()
        assert ag.status().state == 'stopped'

    @pytest.mark.asyncio
    async def test_run_after_stop_raises(self):
        ag = Agent()
        ag.stop()
        with pytest.raises(RuntimeError):
            await ag.run('do something')


class TestAgentToolExecution:
    """Tool registration and execution."""

    @pytest.mark.asyncio
    async def test_single_tool(self):
        ag = Agent(AgentConfig(
            tools=[_make_tool('upper', fn=lambda x: x.upper())],
        ))
        result = await ag.run('hello')
        assert _ok(result)
        assert result.value == 'HELLO'

    @pytest.mark.asyncio
    async def test_multiple_tools_sequential(self):
        ag = Agent(AgentConfig(
            tools=[
                _make_tool('double', fn=lambda x: x * 2),
                _make_tool('exclaim', fn=lambda x: f'{x}!'),
            ],
        ))
        result = await ag.run('hi')
        assert _ok(result)
        # Sequential: 'hi' -> 'hihi' -> 'hihi!'
        assert result.value == 'hihi!'

    @pytest.mark.asyncio
    async def test_async_tool(self):
        async def async_fn(x):
            await asyncio.sleep(0)
            return x + ' processed'

        ag = Agent(AgentConfig(
            tools=[_make_tool('async', fn=async_fn)],
        ))
        result = await ag.run('data')
        assert _ok(result)
        assert result.value == 'data processed'

    @pytest.mark.asyncio
    async def test_no_tools_returns_ok_none(self):
        ag = Agent(AgentConfig(tools=[]))
        result = await ag.run('nothing to do')
        assert _ok(result)
        assert result.value is None

    def test_register_tool_at_runtime(self):
        ag = Agent()
        ag.register_tool(_make_tool('added'))
        assert 'added' in ag.available_tools()

    def test_available_tools(self):
        ag = Agent(AgentConfig(
            tools=[_make_tool('a'), _make_tool('b')],
        ))
        assert set(ag.available_tools()) == {'a', 'b'}


class TestAgentPlanning:
    """Custom planner support."""

    @pytest.mark.asyncio
    async def test_custom_planner(self):
        def my_planner(task):
            return [
                PlanStep(name='step1', tool='reverse', input_data=task),
            ]

        ag = Agent(AgentConfig(
            tools=[_make_tool('reverse', fn=lambda x: x[::-1])],
            planner=PlannerConfig(planner_fn=my_planner),
        ))
        result = await ag.run('abc')
        assert _ok(result)
        assert result.value == 'cba'

    @pytest.mark.asyncio
    async def test_async_planner(self):
        async def my_planner(task):
            await asyncio.sleep(0)
            return [PlanStep(name='s1', tool='echo', input_data=task)]

        ag = Agent(AgentConfig(
            tools=[_make_tool('echo')],
            planner=PlannerConfig(planner_fn=my_planner),
        ))
        result = await ag.run('test')
        assert _ok(result)
        assert result.value == 'test'


class TestAgentMemory:
    """Memory persistence and recall."""

    def test_remember_and_recall(self):
        ag = Agent()
        ag.remember('fact1', 'the sky is blue')
        assert ag.recall('fact1') == 'the sky is blue'

    def test_recall_missing(self):
        ag = Agent()
        assert ag.recall('nope') is None

    def test_forget(self):
        ag = Agent()
        ag.remember('temp', 42)
        ag.forget('temp')
        assert ag.recall('temp') is None

    def test_memory_snapshot(self):
        ag = Agent()
        ag.remember('a', 1)
        ag.remember('b', 2)
        snap = ag.memory()
        assert isinstance(snap, MemorySnapshot)
        assert snap.size == 2

    def test_memory_eviction(self):
        ag = Agent(AgentConfig(
            memory=MemoryConfig(max_entries=3),
        ))
        for i in range(5):
            ag.remember(f'k{i}', i)
        assert ag.memory().size == 3
        # Oldest entries should be evicted
        assert ag.recall('k0') is None
        assert ag.recall('k1') is None
        assert ag.recall('k4') == 4

    @pytest.mark.asyncio
    async def test_task_results_stored_in_memory(self):
        ag = Agent(AgentConfig(
            tools=[_make_tool('id')],
        ))
        await ag.run('test-task')
        snap = ag.memory()
        assert snap.size > 0


class TestAgentSafety:
    """Safety guardrails."""

    @pytest.mark.asyncio
    async def test_tool_allowlist(self):
        ag = Agent(AgentConfig(
            tools=[
                _make_tool('safe'),
                _make_tool('dangerous'),
            ],
            safety=SafetyConfig(tool_allowlist={'safe'}),
        ))
        result = await ag.run('go')
        assert _ok(result)
        # Only 'safe' tool should have been used
        assert ag.status().steps_completed == 1

    @pytest.mark.asyncio
    async def test_tool_denylist(self):
        ag = Agent(AgentConfig(
            tools=[
                _make_tool('ok'),
                _make_tool('blocked'),
            ],
            safety=SafetyConfig(tool_denylist={'blocked'}),
        ))
        result = await ag.run('go')
        assert _ok(result)
        assert ag.status().steps_completed == 1

    @pytest.mark.asyncio
    async def test_max_steps_limit(self):
        tools = [_make_tool(f't{i}') for i in range(10)]
        ag = Agent(AgentConfig(
            tools=tools,
            safety=SafetyConfig(max_steps=3),
        ))
        await ag.run('go')
        assert ag.status().steps_completed <= 3

    @pytest.mark.asyncio
    async def test_cost_tracking(self):
        ag = Agent(AgentConfig(
            tools=[_make_tool('costly', cost=5.0)],
        ))
        await ag.run('go')
        s = ag.status()
        assert s.total_cost == 5.0

    @pytest.mark.asyncio
    async def test_cost_limit(self):
        tools = [_make_tool(f't{i}', cost=10.0) for i in range(5)]
        ag = Agent(AgentConfig(
            tools=tools,
            safety=SafetyConfig(max_cost=25.0),
        ))
        await ag.run('go')
        # Planner limits steps based on cost budget
        assert ag.status().total_cost <= 25.0

    @pytest.mark.asyncio
    async def test_output_validation(self):
        ag = Agent(AgentConfig(
            tools=[_make_tool('bad', fn=lambda x: -1)],
            safety=SafetyConfig(validate_output=lambda o: o > 0),
        ))
        result = await ag.run('go')
        assert _err(result)

    @pytest.mark.asyncio
    async def test_retry_on_failure(self):
        call_count = 0

        def flaky(x):
            nonlocal call_count
            call_count += 1
            if call_count < 3:
                raise ValueError('not yet')
            return 'success'

        ag = Agent(AgentConfig(
            tools=[_make_tool('flaky', fn=flaky)],
            safety=SafetyConfig(max_retries=3),
        ))
        result = await ag.run('retry-test')
        assert _ok(result)
        assert result.value == 'success'


class TestAgentEvents:
    """Event emission during execution."""

    @pytest.mark.asyncio
    async def test_plan_event(self):
        events = []
        ag = Agent(AgentConfig(
            tools=[_make_tool('t')],
        ))
        ag.on('plan', lambda e: events.append('plan'))
        await ag.run('go')
        assert 'plan' in events

    @pytest.mark.asyncio
    async def test_tool_call_events(self):
        events = []
        ag = Agent(AgentConfig(
            tools=[_make_tool('t')],
        ))
        ag.on('tool:call', lambda e: events.append('call'))
        ag.on('tool:result', lambda e: events.append('result'))
        await ag.run('go')
        assert 'call' in events
        assert 'result' in events

    @pytest.mark.asyncio
    async def test_complete_event(self):
        events = []
        ag = Agent(AgentConfig(
            tools=[_make_tool('t')],
        ))
        ag.on('complete', lambda e: events.append('done'))
        await ag.run('go')
        assert 'done' in events

    @pytest.mark.asyncio
    async def test_think_event(self):
        events = []
        ag = Agent(AgentConfig(
            tools=[_make_tool('t')],
        ))
        ag.on('think', lambda e: events.append(e.payload))
        await ag.run('go')
        assert len(events) > 0
        assert 'tool' in events[0]


class TestAgentProtocol:
    """Tool Protocol compliance."""

    def test_simple_tool_is_tool(self):
        t = SimpleTool(name='test', description='A test tool', _fn=lambda x: x)
        assert isinstance(t, _mod.Tool)

    @pytest.mark.asyncio
    async def test_protocol_tool(self):
        """A class implementing the Tool protocol works."""
        class MyTool:
            @property
            def name(self) -> str:
                return 'custom'

            @property
            def description(self) -> str:
                return 'Custom tool'

            async def execute(self, input_data):
                return input_data.upper()

        ag = Agent(AgentConfig(tools=[MyTool()]))
        result = await ag.run('hello')
        assert _ok(result)
        assert result.value == 'HELLO'


class TestAgentComposability:
    """Agent-as-tool composition."""

    @pytest.mark.asyncio
    async def test_agent_as_tool(self):
        """An agent can wrap another agent as a tool."""
        inner = Agent(AgentConfig(
            name='inner',
            tools=[_make_tool('shout', fn=lambda x: x.upper())],
        ))

        class AgentTool:
            @property
            def name(self):
                return 'inner-agent'

            @property
            def description(self):
                return 'Delegates to inner agent'

            async def execute(self, input_data):
                result = await inner.run(input_data)
                if _ok(result):
                    return result.value
                raise Exception(str(result.error))

        outer = Agent(AgentConfig(
            name='outer',
            tools=[AgentTool()],
        ))
        result = await outer.run('hello')
        assert _ok(result)
        assert result.value == 'HELLO'


# ─── Found while writing the agent's guardrails as rules (29 Nov 2026) ───

def _planned(tools, steps, **safety):
    plan = [PlanStep(name='s%d' % k, tool=t, input_data='x', depends_on=['s%d' % (k - 1)] if k else [])
            for k, t in enumerate(steps)]
    return agent_factory(AgentConfig(name='a', tools=tools, planner=PlannerConfig(planner_fn=lambda task: plan),
                                     safety=SafetyConfig(**safety)))


@pytest.mark.asyncio
async def test_a_planned_tool_off_the_allowlist_never_runs():
    ran = []
    tools = [SimpleTool(name='ok', _fn=lambda x: x), SimpleTool(name='rm', _fn=lambda x: ran.append(x))]
    a = _planned(tools, ['ok', 'rm'], tool_allowlist={'ok'})
    r = await a.run('t')
    assert type(r).__name__ == 'Err' and ran == []


@pytest.mark.asyncio
async def test_the_cost_limit_holds_while_the_plan_runs():
    calls = []
    tools = [SimpleTool(name='paid', _fn=lambda x: calls.append(x), cost=4)]
    a = _planned(tools, ['paid', 'paid', 'paid'], max_cost=10)
    await a.run('t')
    assert len(calls) == 2 and a.status().total_cost == 8


@pytest.mark.asyncio
async def test_the_limits_are_per_run():
    calls = []
    tools = [SimpleTool(name='one', _fn=lambda x: calls.append(1) or x), SimpleTool(name='two', _fn=lambda x: calls.append(2) or x)]
    a = agent_factory(AgentConfig(name='a', tools=tools, safety=SafetyConfig(max_steps=2)))
    await a.run('t')
    await a.run('t')
    assert calls == [1, 2, 1, 2]


# ─── 6 Dec 2026 ───

@pytest.mark.asyncio
async def test_a_failing_tool_is_called_once_unless_retries_are_asked_for():
    # the default was 3 tries more in Python, 1 in TypeScript, 0 in Go, and every try is billed:
    # one failing tool was called, and paid for, 4 times
    assert SafetyConfig().max_retries == 0
    calls = []

    def bad(x):
        calls.append(x)
        raise RuntimeError('fail')
    a = agent_factory(AgentConfig(name='a', tools=[SimpleTool(name='bad', _fn=bad, cost=2)]))
    r = await a.run('t')
    assert _err(r) and len(calls) == 1 and a.status().total_cost == 2
    calls.clear()
    b = agent_factory(AgentConfig(name='b', tools=[SimpleTool(name='bad', _fn=bad, cost=2)], safety=SafetyConfig(max_retries=2)))
    await b.run('t')
    assert len(calls) == 3 and b.status().total_cost == 6


@pytest.mark.asyncio
async def test_a_refused_call_is_returned_as_an_err_not_raised():
    # the notes said run raises SafetyError; it returns Err holding one, and this keeps it so
    a = _planned([SimpleTool(name='paid', _fn=lambda x: x, cost=4)], ['paid'], max_cost=3)
    r = await a.run('t')
    assert _err(r) and isinstance(r.error, _mod.SafetyError) and r.error.reason == 'cost' and r.error.tool == 'paid'
    d = agent_factory(AgentConfig(name='d', tools=[SimpleTool(name='no', _fn=lambda x: x)],
                                  planner=PlannerConfig(planner_fn=lambda task: [PlanStep(name='s', tool='no', input_data='x')]),
                                  safety=SafetyConfig(tool_denylist={'no'})))
    r = await d.run('t')
    assert _err(r) and isinstance(r.error, _mod.SafetyError) and r.error.reason == 'denied'


def test_a_setting_nothing_read_is_gone_and_no_other_takes_its_place():
    """25 Dec 2026. The settings that stood after `strategy` are given by name: by position each would
    have moved one place up, and `PlannerConfig('parallel')` would have set the most steps a plan may have."""
    for call in (lambda: PlannerConfig('parallel'), lambda: PlannerConfig(strategy='parallel'), lambda: MemoryConfig(10, True)):
        with pytest.raises(TypeError):
            call()
    assert PlannerConfig(max_steps=3).max_steps == 3 and MemoryConfig(10).max_entries == 10
