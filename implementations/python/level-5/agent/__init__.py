"""
agent -- Level 5 Organism

An autonomous AI agent with planning, tool execution, memory, and safety.
The most complex organism -- and the one that builds all the others.
Zero new primitives -- pure composition.

Composes from L4: task-engine, event-bus, notification-system
"""

from __future__ import annotations

import asyncio
import importlib.util
import os
import sys
import time
import uuid
from dataclasses import KW_ONLY, dataclass, field
from typing import (
    Any, Callable, Dict, List, Optional, Protocol, Set, runtime_checkable,
)


# -- Module loader -----------------------------------------------------------

def _load_module(name: str, path: str):
    if name in sys.modules:
        return sys.modules[name]
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


_here = os.path.dirname(os.path.abspath(__file__))
_l4 = os.path.normpath(os.path.join(_here, '..', '..', 'level-4'))

# -- L4 imports --------------------------------------------------------------

_te_mod = _load_module('l5_ag_te', os.path.join(_l4, 'task-engine', '__init__.py'))
TaskEngine = _te_mod.TaskEngine
TaskEngineConfig = _te_mod.TaskEngineConfig
task_engine = _te_mod.task_engine
Step = _te_mod.Step

_eb_mod = _load_module('l5_ag_eb', os.path.join(_l4, 'event-bus', '__init__.py'))
EventBus = _eb_mod.EventBus
EventBusOptions = _eb_mod.EventBusOptions
event_bus = _eb_mod.event_bus
_settled = _eb_mod.settled  # an async operation ends with its plain listeners told (30 Nov 2026)

_ns_mod = _load_module('l5_ag_ns', os.path.join(_l4, 'notification-system', '__init__.py'))
NotificationSystem = _ns_mod.NotificationSystem
NotificationConfig = _ns_mod.NotificationConfig
notification_system = _ns_mod.notification_system

_l2 = os.path.normpath(os.path.join(_here, '..', '..', 'level-2'))
_result_mod = _load_module('l5_ag_result', os.path.join(_l2, 'result', '__init__.py'))


def _is_ok(x: Any) -> bool:
    return type(x).__name__ == 'Ok'


def _is_err(x: Any) -> bool:
    return type(x).__name__ == 'Err'


# -- Tool Protocol -----------------------------------------------------------

@runtime_checkable
class Tool(Protocol):
    """Protocol for agent tools."""

    @property
    def name(self) -> str: ...

    @property
    def description(self) -> str: ...

    async def execute(self, input_data: Any) -> Any: ...


class SafetyError(Exception):
    """A call the guardrails refused before it ran. `reason` is 'denied', 'cost' or 'steps'.

    `Agent.run` does not raise it: the run ends there and `run` returns `Err(error)` with the
    SafetyError as its `error`. (6 Dec 2026: the notes said `run` raises it. It never did.)"""

    def __init__(self, reason: str, tool: str, message: str):
        super().__init__(message)
        self.reason = reason
        self.tool = tool


@dataclass
class SimpleTool:
    """Concrete tool implementation wrapping a callable."""
    name: str
    description: str = ''
    _fn: Callable = field(default=lambda x: x, repr=False)
    cost: float = 0.0

    async def execute(self, input_data: Any) -> Any:
        result = self._fn(input_data)
        if asyncio.iscoroutine(result):
            result = await result
        return result


# -- Config ------------------------------------------------------------------

@dataclass
class PlannerConfig:
    """How the agent decomposes tasks into steps."""
    _: KW_ONLY  # strategy stood here until 25 Dec 2026 and nothing read it: what follows is given by name
    max_steps: int = 50
    planner_fn: Optional[Callable] = None  # custom (task) -> List[PlanStep]


@dataclass
class MemoryConfig:
    """How much the agent remembers."""
    max_entries: int = 1000


@dataclass
class SafetyConfig:
    """Guardrails and limits."""
    max_cost: float = 100.0
    max_steps: int = 100
    tool_allowlist: Optional[Set[str]] = None   # None = all allowed
    tool_denylist: Set[str] = field(default_factory=set)
    # Tries after the first failed call of a tool: 0 unless asked for, as in TypeScript and Go.
    # (6 Dec 2026: the default was 3 here, 1 in TypeScript and 0 in Go, and every try is billed,
    # so one failing tool was called, and paid for, 4, 2 or 1 times.)
    max_retries: int = 0
    validate_output: Optional[Callable] = None  # (output) -> bool


@dataclass
class AgentConfig:
    name: str = 'agent'
    tools: List[Any] = field(default_factory=list)  # List[Tool]
    planner: PlannerConfig = field(default_factory=PlannerConfig)
    memory: MemoryConfig = field(default_factory=MemoryConfig)
    safety: SafetyConfig = field(default_factory=SafetyConfig)


# -- Agent state -------------------------------------------------------------

@dataclass
class AgentStatus:
    state: str = 'idle'  # 'idle', 'planning', 'executing', 'reporting', 'stopped'
    current_task: Optional[str] = None
    steps_completed: int = 0
    total_cost: float = 0.0


@dataclass
class PlanStep:
    """A single step in an agent's plan."""
    name: str
    tool: str
    input_data: Any = None
    depends_on: List[str] = field(default_factory=list)


@dataclass
class MemoryEntry:
    key: str
    value: Any
    timestamp: float = field(default_factory=time.time)
    tags: List[str] = field(default_factory=list)


@dataclass
class MemorySnapshot:
    entries: List[MemoryEntry]
    size: int


@dataclass
class CostEntry:
    tool: str
    cost: float
    timestamp: float = field(default_factory=time.time)


# -- Agent -------------------------------------------------------------------

class Agent:
    """
    Level 5 organism: an autonomous agent with planning, tool execution,
    memory, and safety guardrails.

    Usage:
        agent = Agent(AgentConfig(
            name='builder',
            tools=[SimpleTool(name='echo', _fn=lambda x: x)],
        ))
        result = await agent.run('build the thing')
        agent.stop()
    """

    def __init__(self, config: Optional[AgentConfig] = None):
        self._config = config or AgentConfig()
        self._status = AgentStatus()
        self._memory: Dict[str, MemoryEntry] = {}
        self._cost_log: List[CostEntry] = []
        # The limits hold per run (rules proved in Lean, Level5.lean, `agent_*`).
        self._run_cost = 0.0
        self._run_steps = 0

        # Index tools by name
        self._tools: Dict[str, Any] = {}
        for tool in self._config.tools:
            self._tools[tool.name] = tool

        # Compose L4 organs
        self._event_bus = event_bus(EventBusOptions(persistent=True))
        self._task_engine = task_engine(TaskEngineConfig())
        self._notifications = notification_system(NotificationConfig())

    # -- Core API ------------------------------------------------------------

    @_settled
    async def run(self, task: str) -> Any:
        """
        Execute a task: plan -> execute steps -> return result.
        Returns Ok(output) or Err(error) (duck-typed). A call the guardrails refuse (a tool that
        is not allowed, the step limit, the cost limit) ends the run with Err(SafetyError): it is
        returned, not raised; so is a tool's own failure. The one thing `run` raises is
        RuntimeError, for an agent that was stopped.
        """
        if self._status.state == 'stopped':
            raise RuntimeError('Agent is stopped')

        self._status.current_task = task
        self._run_cost = 0.0
        self._run_steps = 0
        self._step_error: Optional[Exception] = None
        self._event_bus.publish('agent.task', {'task': task})

        try:
            # Phase 1: Plan
            self._status.state = 'planning'
            self._event_bus.publish('plan', {'task': task})
            plan = await self._plan(task)

            # Phase 2: Execute (ReAct loop)
            self._status.state = 'executing'
            result = await self._execute_plan(plan, task)
            # The task engine says only that a step failed: the run's error is the step's own, so
            # a refusal by the guardrails can be told from a tool that failed.
            if _is_err(result) and self._step_error is not None:
                result = _result_mod.err(self._step_error)

            # Phase 3: Report
            self._status.state = 'reporting'

            if _is_ok(result):
                output = result.value
                # Validate output if configured
                if self._config.safety.validate_output:
                    if not self._config.safety.validate_output(output):
                        self._event_bus.publish('error', {
                            'error': 'Output validation failed',
                        })
                        self._status.state = 'idle'
                        self._status.current_task = None
                        return _result_mod.err(Exception('Output validation failed'))

                self._event_bus.publish('complete', {'output': output})
                self._store_memory(
                    f'task:{uuid.uuid4().hex[:8]}',
                    {'task': task, 'result': output},
                    tags=['task-result'],
                )
            else:
                self._event_bus.publish('error', {'error': str(result.error)})

            self._status.state = 'idle'
            self._status.current_task = None
            return result

        except Exception as e:
            self._status.state = 'idle'
            self._status.current_task = None
            self._event_bus.publish('error', {'error': str(e)})
            return _result_mod.err(e)

    def status(self) -> AgentStatus:
        """Current agent status."""
        self._status.total_cost = sum(c.cost for c in self._cost_log)
        return self._status

    def stop(self) -> None:
        """Stop the agent."""
        self._status.state = 'stopped'
        self._status.current_task = None
        self._event_bus.publish('agent.stopped', {'name': self._config.name})

    def memory(self) -> MemorySnapshot:
        """Return current memory snapshot."""
        entries = list(self._memory.values())
        return MemorySnapshot(entries=entries, size=len(entries))

    def on(self, event: str, fn: Callable) -> Callable:
        """Subscribe to agent events."""
        return self._event_bus.subscribe(event, fn)

    # -- Memory management ---------------------------------------------------

    def remember(self, key: str, value: Any, tags: Optional[List[str]] = None) -> None:
        """Store a fact in memory."""
        self._store_memory(key, value, tags or [])

    def recall(self, key: str) -> Optional[Any]:
        """Retrieve a fact from memory."""
        entry = self._memory.get(key)
        return entry.value if entry else None

    def forget(self, key: str) -> None:
        """Remove a fact from memory."""
        self._memory.pop(key, None)

    # -- Tool management -----------------------------------------------------

    def register_tool(self, tool: Any) -> None:
        """Register a tool at runtime."""
        self._tools[tool.name] = tool

    def available_tools(self) -> List[str]:
        """List available tool names."""
        return list(self._tools.keys())

    # -- Planning ------------------------------------------------------------

    async def _plan(self, task: str) -> List[PlanStep]:
        """Decompose task into steps."""
        if self._config.planner.planner_fn:
            plan = self._config.planner.planner_fn(task)
            if asyncio.iscoroutine(plan):
                plan = await plan
            return plan

        # Default: sequential execution of all tools, chaining outputs.
        # Only the first step gets the task as explicit input; subsequent
        # steps receive None, meaning "use previous step's output".
        steps = []
        remaining_budget = self._config.safety.max_steps - self._run_steps
        current_cost = self._run_cost

        for tool_name in self._tools:
            if not self._is_tool_allowed(tool_name):
                continue
            if len(steps) >= remaining_budget:
                break
            tool = self._tools[tool_name]
            tool_cost = getattr(tool, 'cost', 0.0)
            if current_cost + tool_cost > self._config.safety.max_cost:
                break
            current_cost += tool_cost

            steps.append(PlanStep(
                name=f'step:{tool_name}',
                tool=tool_name,
                input_data=task if not steps else None,
                depends_on=[s.name for s in steps[-1:]] if steps else [],
            ))
        return steps

    # -- Execution -----------------------------------------------------------

    async def _execute_plan(self, plan: List[PlanStep], original_task: str) -> Any:
        """Execute plan steps via the task engine (ReAct pattern)."""
        if not plan:
            return _result_mod.ok(None)

        # Convert plan steps to task-engine steps
        te_steps = []
        agent_self = self

        for ps in plan:
            tool = self._tools.get(ps.tool)
            if tool is None:
                continue

            # Capture for closure
            captured_tool = tool
            captured_ps = ps

            async def make_step_fn(input_data, _tool=captured_tool, _ps=captured_ps):
                # Emit tool:call event
                agent_self._event_bus.publish('tool:call', {
                    'tool': _tool.name,
                    'input': _ps.input_data if _ps.input_data is not None else input_data,
                })

                actual_input = _ps.input_data if _ps.input_data is not None else input_data

                # Execute with retry. Every try is a call: it is checked against the guardrails
                # before it runs, counts as a step and costs the tool's cost. Until 29 Nov 2026 the
                # allowlist and the limits were applied only while the default planner made its
                # plan, so a plan from `planner_fn` ran any tool, and no limit was checked while
                # the plan ran; a failed try cost nothing; and the limits counted every run the
                # agent had made, not this one.
                last_error = None
                for attempt in range(agent_self._config.safety.max_retries + 1):
                    try:
                        agent_self._guard(_tool)
                    except SafetyError as e:
                        agent_self._step_error = e
                        raise
                    cost = getattr(_tool, 'cost', 0.0)
                    agent_self._run_cost += cost
                    agent_self._run_steps += 1
                    agent_self._cost_log.append(CostEntry(tool=_tool.name, cost=cost))
                    agent_self._status.steps_completed += 1
                    try:
                        result = await _tool.execute(actual_input)

                        # Emit tool:result event (think step in ReAct)
                        agent_self._event_bus.publish('think', {
                            'tool': _tool.name,
                            'result': result,
                        })
                        agent_self._event_bus.publish('tool:result', {
                            'tool': _tool.name,
                            'result': result,
                        })

                        return result

                    except Exception as e:
                        last_error = e
                        if attempt < agent_self._config.safety.max_retries:
                            # Self-correction: re-plan with failure context
                            agent_self._event_bus.publish('error', {
                                'tool': _tool.name,
                                'error': str(e),
                                'attempt': attempt + 1,
                            })
                            continue

                agent_self._step_error = last_error
                raise last_error

            te_steps.append(Step(
                name=ps.name,
                fn=make_step_fn,
                depends_on=ps.depends_on,
                retries=0,  # the agent's own tries are the only ones
            ))

        # Define and run workflow
        wf_name = f'agent-task-{uuid.uuid4().hex[:8]}'
        self._task_engine.define(wf_name, te_steps)
        return await self._task_engine.run(wf_name, original_task)

    # -- Safety --------------------------------------------------------------

    def _guard(self, tool: Any) -> None:
        """Refuse a call before it runs: a tool that is not allowed, one step past the step limit,
        or a cost past the cost limit, for this run."""
        safety = self._config.safety
        if not self._is_tool_allowed(tool.name):
            raise SafetyError('denied', tool.name, f'tool {tool.name!r} is not allowed')
        if self._run_steps + 1 > safety.max_steps:
            raise SafetyError('steps', tool.name, f'step limit {safety.max_steps} reached')
        if self._run_cost + getattr(tool, 'cost', 0.0) > safety.max_cost:
            raise SafetyError('cost', tool.name, f'cost limit {safety.max_cost} reached')

    def _is_tool_allowed(self, tool_name: str) -> bool:
        """Check if tool is allowed by safety config."""
        safety = self._config.safety
        if tool_name in safety.tool_denylist:
            return False
        if safety.tool_allowlist is not None:
            return tool_name in safety.tool_allowlist
        return True

    # -- Memory internal -----------------------------------------------------

    def _store_memory(self, key: str, value: Any, tags: Optional[List[str]] = None) -> None:
        if len(self._memory) >= self._config.memory.max_entries:
            # Evict oldest
            oldest_key = min(self._memory, key=lambda k: self._memory[k].timestamp)
            del self._memory[oldest_key]
        self._memory[key] = MemoryEntry(key=key, value=value, tags=tags or [])


# -- Factory -----------------------------------------------------------------

def agent(config: Optional[AgentConfig] = None) -> Agent:
    """Create an agent instance."""
    return Agent(config)


__all__ = [
    'agent',
    'Agent',
    'AgentConfig',
    'AgentStatus',
    'PlannerConfig',
    'MemoryConfig',
    'SafetyConfig',
    'Tool',
    'SimpleTool',
    'SafetyError',
    'PlanStep',
    'MemorySnapshot',
    'MemoryEntry',
]
