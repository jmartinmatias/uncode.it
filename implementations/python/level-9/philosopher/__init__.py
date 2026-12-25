"""
philosopher -- Level 9 Primitive

Questions the structure of a system and shows what a change to it would do. It is given a
description of a system (primitives, what each depends on, rules), asks the questions that weigh
most, simulates a removal, a merge or a move to another level without changing anything, and makes
proposals that carry their simulations and a recommendation.

The rules are proved in Lean on a small model (proofs/lean/Uncode/Level9.lean, `philosopher_*`) and
this code is compared with those definitions by scripts/philosopher_diff.py.

Until 8 Dec 2026 the three languages held three designs under this name. This one and the
TypeScript one had the same shape (load a system, generate questions, simulate a removal, a merge
and a restructure, propose), so that shape is now the design in every language. What changed here:
the graph is each primitive's `depends_on` alone (the `dependents` field a caller had to keep in
step is gone), the cascade comes in one fixed order, questions are ranked and kept to a budget, a
merge names the primitives that refer to the two and no others, and a proposal is made from changes
and carries a recommendation (the draft, analyzed, accepted, rejected statuses, which any call
could overwrite, are gone: who decides is downstream).

Composes from L8: governor (the rules), observer (what depends on what)
"""

from __future__ import annotations

import asyncio
import inspect
import logging
import time
from dataclasses import dataclass
from enum import Enum
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

_beside: set = set()  # async listeners that run now: the event loop itself holds a task only weakly


def _run_beside(event: str, out: Any) -> None:
    """What an async listener gave back runs on the event loop, beside the call that emitted, and its
    error is logged like any listener's, as in the emitter (level 2). Until 25 Dec 2026 it never ran."""
    log = logging.getLogger(__name__)

    async def run() -> None:
        try:
            await out
        except Exception as exc:
            log.warning("Error in event listener for '%s': %s", event, exc)

    try:
        loop = asyncio.get_running_loop()
    except RuntimeError:
        if inspect.iscoroutine(out):
            out.close()
        log.warning("Async listener for '%s' did not run: no event loop is running", event)
        return
    task = loop.create_task(run())
    _beside.add(task)
    task.add_done_callback(_beside.discard)


# -- Types -------------------------------------------------------------------

class QuestionKind(Enum):
    """What a question is about."""
    FOUNDATION = 'foundation'    # what rests on this primitive
    NECESSITY = 'necessity'      # nothing depends on this primitive
    REDUNDANCY = 'redundancy'    # two primitives of one level share dependencies
    MISSING = 'missing'          # a dependency that is not in the system
    COHERENCE = 'coherence'      # a rule about a primitive that is not in the system


class SimulationKind(Enum):
    """Kind of what-if simulation."""
    REMOVAL = 'removal'
    MERGE = 'merge'
    RESTRUCTURE = 'restructure'


class ImpactLevel(Enum):
    """How much of the system a change touches, least first."""
    NONE = 'none'
    LOW = 'low'
    MEDIUM = 'medium'
    HIGH = 'high'
    CRITICAL = 'critical'


class Recommendation(Enum):
    """What the philosopher says of a proposal."""
    PROCEED = 'proceed'
    DEFER = 'defer'
    REJECT = 'reject'


_IMPACTS: Tuple[ImpactLevel, ...] = (
    ImpactLevel.NONE, ImpactLevel.LOW, ImpactLevel.MEDIUM, ImpactLevel.HIGH, ImpactLevel.CRITICAL,
)


@dataclass(frozen=True, slots=True)
class SystemPrimitive:
    """A primitive of the system: its name, its level and the names it depends on."""
    name: str
    level: int
    depends_on: Tuple[str, ...] = ()
    tags: Tuple[str, ...] = ()
    essential: bool = False
    description: str = ''


@dataclass(frozen=True, slots=True)
class SystemRule:
    """A rule of the system and the primitives it is about."""
    name: str
    description: str = ''
    applies_to: Tuple[str, ...] = ()


@dataclass(frozen=True, slots=True)
class SystemDescription:
    """The system the philosopher looks at."""
    name: str
    primitives: Tuple[SystemPrimitive, ...] = ()
    rules: Tuple[SystemRule, ...] = ()


@dataclass(frozen=True, slots=True)
class Question:
    """A question about the system. `weight` is what ranks it; `other` is the second name the
    question is about (the other primitive, the missing name), or ''."""
    kind: QuestionKind
    target: str
    other: str
    weight: int
    text: str


@dataclass(frozen=True, slots=True)
class Simulation:
    """What a change would do. `affected` is, for a removal, the primitives that rest on the target;
    for a merge, the primitives that refer to one of the two; for a restructure, the primitives
    whose level order the move breaks. The other fields are filled for their kind only."""
    kind: SimulationKind
    target: str
    affected: Tuple[str, ...] = ()
    impact: ImpactLevel = ImpactLevel.NONE
    description: str = ''
    # removal
    cascade_depth: int = 0
    broken_dependencies: int = 0
    # merge
    other: str = ''
    merged_name: str = ''
    depends_on: Tuple[str, ...] = ()
    eliminated_dependencies: int = 0
    # restructure
    from_level: int = 0
    to_level: int = 0
    rules: Tuple[str, ...] = ()


@dataclass(frozen=True, slots=True)
class Change:
    """One change of a proposal. `kind` is 'removal', 'merge' or 'restructure' (or a
    SimulationKind); `other` is the second primitive of a merge; `to_level` the level of a
    restructure."""
    kind: Any
    target: str
    other: str = ''
    to_level: int = 0


@dataclass(frozen=True, slots=True)
class Proposal:
    """A proposal: its changes, the simulation of each, the worst impact among them and what the
    philosopher recommends."""
    id: str
    title: str
    changes: Tuple[Change, ...]
    simulations: Tuple[Simulation, ...]
    impact: ImpactLevel
    recommendation: Recommendation
    description: str = ''
    created_at: float = 0.0


@dataclass(frozen=True, slots=True)
class PhilosopherStatus:
    """The counts."""
    system_loaded: bool = False
    system_name: str = ''
    primitives: int = 0
    rules: int = 0
    questions: int = 0
    simulations: int = 0
    proposals: int = 0


@dataclass
class PhilosopherConfig:
    """`max_simulation_depth`: how many steps of dependents a simulation follows (default 5).
    `max_questions`: how many questions are asked at most (default 10). A value that is not a whole
    number of 1 or more counts as the default."""
    max_simulation_depth: Any = 5
    max_questions: Any = 10


# -- The model (Level9.lean) -------------------------------------------------

def _whole(value: Any, least: int) -> bool:
    return isinstance(value, int) and not isinstance(value, bool) and value >= least


def _distinct(names: Sequence[str]) -> List[str]:
    out: List[str] = []
    for n in names:
        if n not in out:
            out.append(n)
    return out


def cascade_layers(primitives: Sequence[SystemPrimitive], target: str, depth: int) -> List[List[str]]:
    """What rests on `target`, step by step (`phLayers`): the first list is the primitives that
    depend on the target, the next those that depend on one of the first and were not met yet, and
    so on for at most `depth` steps. Each list is in the order of the system; the target is in
    none."""
    seen = {target}
    frontier = {target}
    layers: List[List[str]] = []
    for _ in range(depth):
        nxt = [p.name for p in primitives
               if p.name not in seen and any(d in frontier for d in p.depends_on)]
        if not nxt:
            break
        layers.append(nxt)
        seen.update(nxt)
        frontier = set(nxt)
    return layers


def impact_level(affected: int, total: int) -> ImpactLevel:
    """How much `affected` of `total` primitives is (`phImpact`): none for 0, low below a tenth,
    medium below three tenths, high below six tenths, critical from there. Whole numbers only, so
    that every language draws the lines at the same place."""
    if affected <= 0:
        return ImpactLevel.NONE
    if 10 * affected < total:
        return ImpactLevel.LOW
    if 10 * affected < 3 * total:
        return ImpactLevel.MEDIUM
    if 10 * affected < 6 * total:
        return ImpactLevel.HIGH
    return ImpactLevel.CRITICAL


def worst_impact(impacts: Sequence[ImpactLevel]) -> ImpactLevel:
    """The worst of some impacts (`phWorst`); none when there is none."""
    return _IMPACTS[max((_IMPACTS.index(i) for i in impacts), default=0)]


def recommend(impact: ImpactLevel) -> Recommendation:
    """Proceed on none or low, defer on medium, reject on high or critical (`phRecommend`)."""
    rank = _IMPACTS.index(impact)
    if rank <= 1:
        return Recommendation.PROCEED
    if rank == 2:
        return Recommendation.DEFER
    return Recommendation.REJECT


def candidate_questions(system: SystemDescription, depth: int) -> List[Question]:
    """Every question the system raises (`phCandidates`), before ranking: what rests on each
    primitive, each primitive nothing depends on, each pair of one level sharing two dependencies
    or more, each dependency that is not in the system, each rule about a name that is not."""
    prims = system.primitives
    names = {p.name for p in prims}
    total = len(prims)
    reach = {p.name: sum(len(layer) for layer in cascade_layers(prims, p.name, depth)) for p in prims}
    out: List[Question] = []
    for p in prims:
        if reach[p.name] >= 1:
            out.append(Question(
                QuestionKind.FOUNDATION, p.name, '', reach[p.name],
                f'What would break if {p.name} were removed? '
                f'{reach[p.name]} of {total} primitives rest on it.'))
    for p in prims:
        if not p.essential and not any(p.name in q.depends_on for q in prims if q.name != p.name):
            out.append(Question(
                QuestionKind.NECESSITY, p.name, '', 1,
                f'Is {p.name} necessary? Nothing depends on it.'))
    for i, p in enumerate(prims):
        for q in prims[i + 1:]:
            if p.level != q.level:
                continue
            shared = [d for d in _distinct(p.depends_on) if d in q.depends_on]
            if len(shared) >= 2:
                out.append(Question(
                    QuestionKind.REDUNDANCY, p.name, q.name, len(shared),
                    f'Are {p.name} and {q.name} redundant? They share {len(shared)} dependencies.'))
    for p in prims:
        for d in _distinct(p.depends_on):
            if d not in names:
                out.append(Question(
                    QuestionKind.MISSING, p.name, d, 1 + reach[p.name],
                    f'{p.name} depends on {d}, which is not in the system.'))
    for rule in system.rules:
        for t in _distinct(rule.applies_to):
            if t not in names:
                out.append(Question(
                    QuestionKind.COHERENCE, rule.name, t, 1,
                    f'Rule "{rule.name}" applies to {t}, which is not in the system.'))
    return out


def rank_questions(candidates: Sequence[Question], budget: int) -> List[Question]:
    """The `budget` heaviest candidates, heaviest first, those of one weight in the order they
    came (`phRank`)."""
    return sorted(candidates, key=lambda q: -q.weight)[:budget]   # sorted() is stable


# -- Philosopher -------------------------------------------------------------

class Philosopher:
    """Level 9 foundation questioning engine.

    Usage::

        phil = Philosopher()
        phil.load_system(system)
        questions = phil.generate_questions()
        result = phil.simulate_removal('some-primitive')
        proposal = phil.propose('Drop it', [Change('removal', 'some-primitive')])
    """

    __slots__ = (
        '_config', '_system', '_questions', '_simulations',
        '_proposals', '_handlers', '_next_id',
    )

    def __init__(self, config: Optional[PhilosopherConfig] = None) -> None:
        self._config: PhilosopherConfig = config or PhilosopherConfig()
        self._system: Optional[SystemDescription] = None
        self._questions: List[Question] = []
        self._simulations: List[Simulation] = []
        self._proposals: List[Proposal] = []
        self._handlers: Dict[str, List[Callable[..., Any]]] = {}
        self._next_id: int = 0

    def _depth(self) -> int:
        d = self._config.max_simulation_depth
        return d if _whole(d, 1) else 5

    def _budget(self) -> int:
        b = self._config.max_questions
        return b if _whole(b, 1) else 10

    # -- Event emission ------------------------------------------------------

    def _emit(self, event: str, data: Dict[str, Any]) -> None:
        """Dispatch an event to all registered handlers."""
        # A listener that fails does not stop the others or the call that emitted, as in the emitter
        # (level 2) and in Go; and the list is copied, so a listener that unsubscribes does not make
        # the next one skipped. Until 29 Nov 2026 the error came out of the call, after its work was done.
        for fn in list(self._handlers.get(event, [])):
            try:
                out = fn(data)
                if inspect.isawaitable(out):
                    _run_beside(event, out)
            except Exception as exc:
                logging.getLogger(__name__).warning("Error in event listener for '%s': %s", event, exc)

    # -- System loading ------------------------------------------------------

    def load_system(self, system: SystemDescription) -> SystemDescription:
        """Load a system description; it replaces the one before. The philosopher keeps its own
        copy. Returns that copy.

        Raises:
            ValueError: when the system or a primitive has no name, two primitives have one name,
                or a level is not a whole number of 0 or more. Nothing is changed then.
        """
        if system is None or not isinstance(getattr(system, 'name', None), str) or not system.name.strip():
            raise ValueError('System name must not be empty')
        prims: List[SystemPrimitive] = []
        seen = set()
        for p in system.primitives:
            if not isinstance(p.name, str) or not p.name.strip():
                raise ValueError('Primitive name must not be empty')
            if p.name in seen:
                raise ValueError(f'Primitive {p.name} is in the system twice')
            if not _whole(p.level, 0):
                raise ValueError(f'Level of {p.name} must be a whole number of 0 or more')
            seen.add(p.name)
            prims.append(SystemPrimitive(
                name=p.name, level=p.level, depends_on=tuple(p.depends_on), tags=tuple(p.tags),
                essential=bool(p.essential), description=p.description))
        rules = tuple(SystemRule(r.name, r.description, tuple(r.applies_to)) for r in system.rules)
        loaded = SystemDescription(name=system.name, primitives=tuple(prims), rules=rules)

        self._system = loaded
        self._emit('system:loaded', {
            'name': loaded.name,
            'primitives': len(loaded.primitives),
            'rules': len(loaded.rules),
        })
        return loaded

    def _require_system(self) -> SystemDescription:
        if self._system is None:
            raise RuntimeError('No system loaded; call load_system() first')
        return self._system

    def _require_primitive(self, name: str) -> SystemPrimitive:
        for prim in self._require_system().primitives:
            if prim.name == name:
                return prim
        raise ValueError(f'Primitive {name} not found in system')

    # -- Question generation -------------------------------------------------

    def generate_questions(self) -> List[Question]:
        """Ask the questions that weigh most: at most `max_questions`, heaviest first. They
        replace the questions of the call before.

        Raises:
            RuntimeError: If no system is loaded.
        """
        system = self._require_system()
        asked = rank_questions(candidate_questions(system, self._depth()), self._budget())
        self._questions = list(asked)
        for q in asked:
            self._emit('question:generated', {
                'kind': q.kind.value, 'text': q.text, 'target': q.target, 'weight': q.weight,
            })
        return list(asked)

    # -- What-if simulations -------------------------------------------------

    def _removal(self, system: SystemDescription, name: str) -> Simulation:
        layers = cascade_layers(system.primitives, name, self._depth())
        affected = tuple(n for layer in layers for n in layer)
        total = len(system.primitives)
        return Simulation(
            kind=SimulationKind.REMOVAL,
            target=name,
            affected=affected,
            impact=impact_level(len(affected), total),
            description=f'Removing {name} affects {len(affected)}/{total} primitives',
            cascade_depth=len(layers),
            broken_dependencies=len(layers[0]) if layers else 0,
        )

    def _merge(self, system: SystemDescription, a: SystemPrimitive, b: SystemPrimitive) -> Simulation:
        affected = tuple(
            p.name for p in system.primitives
            if p.name != a.name and p.name != b.name
            and (a.name in p.depends_on or b.name in p.depends_on))
        depends_on = tuple(
            d for d in _distinct(tuple(a.depends_on) + tuple(b.depends_on))
            if d != a.name and d != b.name)
        total = len(system.primitives)
        return Simulation(
            kind=SimulationKind.MERGE,
            target=a.name,
            affected=affected,
            impact=impact_level(len(affected), total),
            description=(
                f'Merging {a.name} and {b.name}: {len(affected)}/{total} primitives refer to them'),
            other=b.name,
            merged_name=f'{a.name}-{b.name}',
            depends_on=depends_on,
            eliminated_dependencies=int(b.name in a.depends_on) + int(a.name in b.depends_on),
        )

    def _restructure(self, system: SystemDescription, prim: SystemPrimitive, new_level: int) -> Simulation:
        affected = tuple(
            p.name for p in system.primitives
            if p.name != prim.name and (
                (p.name in prim.depends_on and p.level >= new_level)
                or (prim.name in p.depends_on and p.level <= new_level)))
        if affected:
            impact = ImpactLevel.HIGH
        elif new_level != prim.level:
            impact = ImpactLevel.LOW
        else:
            impact = ImpactLevel.NONE
        return Simulation(
            kind=SimulationKind.RESTRUCTURE,
            target=prim.name,
            affected=affected,
            impact=impact,
            description=(
                f'Moving {prim.name} from level {prim.level} to level {new_level} '
                f'breaks the level order with {len(affected)} primitives'),
            from_level=prim.level,
            to_level=new_level,
            rules=tuple(r.name for r in system.rules if prim.name in r.applies_to),
        )

    def _record(self, sim: Simulation) -> Simulation:
        self._simulations.append(sim)
        self._emit('simulation:complete', {
            'kind': sim.kind.value,
            'target': sim.target,
            'affected': len(sim.affected),
            'impact': sim.impact.value,
        })
        return sim

    def simulate_removal(self, primitive_name: str) -> Simulation:
        """What removing a primitive would do: every primitive that rests on it, within
        `max_simulation_depth` steps, nearest first.

        Raises:
            RuntimeError: If no system loaded.
            ValueError: If primitive not found.
        """
        system = self._require_system()
        self._require_primitive(primitive_name)
        return self._record(self._removal(system, primitive_name))

    def simulate_merge(self, primitive_a: str, primitive_b: str) -> Simulation:
        """What merging two primitives into one would do: what the merged one depends on, and the
        primitives that refer to one of the two.

        Raises:
            RuntimeError: If no system loaded.
            ValueError: If either primitive is not found, or the two are the same.
        """
        system = self._require_system()
        a = self._require_primitive(primitive_a)
        b = self._require_primitive(primitive_b)
        if a.name == b.name:
            raise ValueError('A primitive cannot be merged with itself')
        return self._record(self._merge(system, a, b))

    def simulate_restructure(self, primitive_name: str, new_level: int) -> Simulation:
        """What moving a primitive to another level would do: the dependencies that would be at
        its level or above, and the dependents that would be at its level or below.

        Raises:
            RuntimeError: If no system loaded.
            ValueError: If primitive not found, or the level is not a whole number of 0 or more.
        """
        system = self._require_system()
        prim = self._require_primitive(primitive_name)
        if not _whole(new_level, 0):
            raise ValueError('Level must be a whole number of 0 or more')
        return self._record(self._restructure(system, prim, new_level))

    # -- Proposals -----------------------------------------------------------

    def propose(self, title: str, changes: Sequence[Change]) -> Proposal:
        """Make a proposal from changes. Each change is simulated on the system as it is loaded
        (not one after the other), the proposal's impact is the worst of them, and it recommends
        to proceed on none or low, to defer on medium, to reject on high or critical.

        Raises:
            RuntimeError: If no system loaded.
            ValueError: when the title is empty, there is no change, or a change is not valid.
                Nothing is simulated or kept then.
        """
        system = self._require_system()
        if not isinstance(title, str) or not title.strip():
            raise ValueError('Proposal title must not be empty')
        changes = tuple(changes)
        if not changes:
            raise ValueError('A proposal needs at least one change')
        sims: List[Simulation] = []
        for c in changes:   # every change is checked and worked out before anything is kept
            kind = c.kind.value if isinstance(c.kind, SimulationKind) else c.kind
            if kind == 'removal':
                self._require_primitive(c.target)
                sims.append(self._removal(system, c.target))
            elif kind == 'merge':
                a = self._require_primitive(c.target)
                b = self._require_primitive(c.other)
                if a.name == b.name:
                    raise ValueError('A primitive cannot be merged with itself')
                sims.append(self._merge(system, a, b))
            elif kind == 'restructure':
                prim = self._require_primitive(c.target)
                if not _whole(c.to_level, 0):
                    raise ValueError('Level must be a whole number of 0 or more')
                sims.append(self._restructure(system, prim, c.to_level))
            else:
                raise ValueError(f'Unknown kind of change: {kind!r}')
        for sim in sims:
            self._record(sim)
        impact = worst_impact([s.impact for s in sims])
        self._next_id += 1
        proposal = Proposal(
            id=f'proposal-{self._next_id}',
            title=title,
            changes=changes,
            simulations=tuple(sims),
            impact=impact,
            recommendation=recommend(impact),
            description=f'{len(sims)} changes, worst impact {impact.value}',
            created_at=time.time(),
        )
        self._proposals.append(proposal)
        self._emit('proposal:created', {
            'id': proposal.id,
            'title': title,
            'impact': impact.value,
            'recommendation': proposal.recommendation.value,
        })
        return proposal

    # -- Queries -------------------------------------------------------------

    def questions(self) -> List[Question]:
        """The questions of the last generate_questions()."""
        return list(self._questions)

    def simulations(self) -> List[Simulation]:
        """Every simulation run, oldest first."""
        return list(self._simulations)

    def proposals(self) -> List[Proposal]:
        """Every proposal, oldest first."""
        return list(self._proposals)

    def get_proposal(self, proposal_id: str) -> Proposal:
        """One proposal by id. Raises KeyError when there is none."""
        for p in self._proposals:
            if p.id == proposal_id:
                return p
        raise KeyError(f'Proposal {proposal_id} not found')

    def status(self) -> PhilosopherStatus:
        system = self._system
        return PhilosopherStatus(
            system_loaded=system is not None,
            system_name=system.name if system else '',
            primitives=len(system.primitives) if system else 0,
            rules=len(system.rules) if system else 0,
            questions=len(self._questions),
            simulations=len(self._simulations),
            proposals=len(self._proposals),
        )

    def destroy(self) -> None:
        """Forget the system, the questions, the simulations, the proposals and the listeners."""
        self._system = None
        self._questions = []
        self._simulations = []
        self._proposals = []
        self._handlers = {}

    # -- Events --------------------------------------------------------------

    def on(self, event: str, fn: Callable[..., Any]) -> Callable[[], None]:
        """Subscribe to an event ('system:loaded', 'question:generated', 'simulation:complete',
        'proposal:created'). Returns the unsubscribe function."""
        if event not in self._handlers:
            self._handlers[event] = []
        # Each subscription is its own entry, as in the emitter (level 2), so its unsubscribe removes it and no other, and a second call does nothing. Until 29 Nov 2026 it removed the first entry holding the same function: with one function subscribed twice, unsubscribing one twice removed both.
        entry = lambda *a, _f=fn, **kw: _f(*a, **kw)  # noqa: E731
        self._handlers[event].append(entry)

        def unsubscribe() -> None:
            try:
                self._handlers[event].remove(entry)
            except (ValueError, KeyError):
                pass
        return unsubscribe


# -- Factory function --------------------------------------------------------

def philosopher(config: Optional[PhilosopherConfig] = None) -> Philosopher:
    """Create a philosopher instance."""
    return Philosopher(config)


__all__ = [
    'philosopher',
    'Philosopher',
    'PhilosopherConfig',
    'PhilosopherStatus',
    'SystemDescription',
    'SystemPrimitive',
    'SystemRule',
    'Question',
    'QuestionKind',
    'SimulationKind',
    'Simulation',
    'ImpactLevel',
    'Change',
    'Proposal',
    'Recommendation',
    'cascade_layers',
    'impact_level',
    'worst_impact',
    'recommend',
    'candidate_questions',
    'rank_questions',
]
