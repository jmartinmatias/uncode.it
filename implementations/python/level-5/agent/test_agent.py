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
        from typing import runtime_checkable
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
