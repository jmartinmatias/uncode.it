"""
philosopher -- Level 9 Primitive

Foundation questioning engine. Loads a system description (hierarchy,
primitives, dependencies, rules). Generates questions about structural
aspects. Runs what-if simulations (removal, merge, restructuring).
Produces proposals with impact analysis.

Composes from L8: governor (rule analysis), observer (pattern analysis)
Composes from L6: council (proposal evaluation)
Composes from L4: event-bus (philosophy events)
"""

from __future__ import annotations

import logging
import time
from dataclasses import dataclass
from enum import Enum
from typing import Any, Callable, Dict, List, Optional, Set, Tuple


# -- Types -------------------------------------------------------------------

class QuestionKind(Enum):
    """Classification of a philosophical question."""
    NECESSITY = 'necessity'
    SUFFICIENCY = 'sufficiency'
    DEPENDENCY = 'dependency'
    REDUNDANCY = 'redundancy'
    COMPLETENESS = 'completeness'
    COHERENCE = 'coherence'


class SimulationKind(Enum):
    """Kind of what-if simulation."""
    REMOVAL = 'removal'
    MERGE = 'merge'
    RESTRUCTURE = 'restructure'
    ADDITION = 'addition'


class ImpactLevel(Enum):
    """Impact level of a change."""
    NONE = 'none'
    LOW = 'low'
    MEDIUM = 'medium'
    HIGH = 'high'
    CRITICAL = 'critical'


class ProposalStatus(Enum):
    """Status of a philosophy proposal."""
    DRAFT = 'draft'
    ANALYZED = 'analyzed'
    ACCEPTED = 'accepted'
    REJECTED = 'rejected'


@dataclass(frozen=True, slots=True)
class SystemPrimitive:
    """A primitive within the system description."""
    name: str
    level: int
    dependencies: Tuple[str, ...] = ()
    dependents: Tuple[str, ...] = ()
    tags: Tuple[str, ...] = ()
    essential: bool = False


@dataclass(frozen=True, slots=True)
class SystemRule:
    """A rule or constraint in the system."""
    name: str
    description: str
    applies_to: Tuple[str, ...] = ()


@dataclass(frozen=True, slots=True)
class SystemDescription:
    """Complete system description for philosophical analysis."""
    name: str
    primitives: Tuple[SystemPrimitive, ...] = ()
    rules: Tuple[SystemRule, ...] = ()
    levels: int = 0


@dataclass(frozen=True, slots=True)
class Question:
    """A philosophical question about the system."""
    kind: QuestionKind
    text: str
    target: str
    context: str = ''
    depth: int = 0


@dataclass(frozen=True, slots=True)
class SimulationEffect:
    """An effect observed during a what-if simulation."""
    primitive: str
    description: str
    impact: ImpactLevel


@dataclass(frozen=True, slots=True)
class SimulationResult:
    """Result of a what-if simulation."""
    kind: SimulationKind
    target: str
    effects: Tuple[SimulationEffect, ...] = ()
    overall_impact: ImpactLevel = ImpactLevel.NONE
    description: str = ''


@dataclass
class Proposal:
    """A proposal with impact analysis."""
    id: str
    title: str
    description: str
    simulation: SimulationResult
    status: ProposalStatus = ProposalStatus.DRAFT
    benefits: Tuple[str, ...] = ()
    risks: Tuple[str, ...] = ()
    created_at: float = 0.0


@dataclass
class PhilosopherStatus:
    """Current status of the philosopher."""
    system_loaded: bool = False
    questions_generated: int = 0
    simulations_run: int = 0
    proposals_created: int = 0


@dataclass
class PhilosopherConfig:
    """Configuration for the philosopher."""
    max_question_depth: int = 3
    cascade_depth_limit: int = 10
    impact_threshold: float = 0.3


# -- Helpers -----------------------------------------------------------------

_proposal_counter: int = 0


def _next_proposal_id() -> str:
    """Generate a unique proposal ID."""
    global _proposal_counter
    _proposal_counter += 1
    return f'phil-{_proposal_counter:04d}'


def _build_dep_graph(
    primitives: Tuple[SystemPrimitive, ...],
) -> Dict[str, Set[str]]:
    """Build dependency graph: name -> set of names it depends on."""
    return {p.name: set(p.dependencies) for p in primitives}


def _build_dependent_graph(
    primitives: Tuple[SystemPrimitive, ...],
) -> Dict[str, Set[str]]:
    """Build reverse dependency graph: name -> set of dependents."""
    graph: Dict[str, Set[str]] = {p.name: set() for p in primitives}
    for p in primitives:
        for dep in p.dependencies:
            graph.setdefault(dep, set()).add(p.name)
    return graph


def _cascade_affected(
    root: str,
    dep_graph: Dict[str, Set[str]],
    limit: int,
) -> List[str]:
    """BFS traversal of dependents from a root node."""
    visited: Set[str] = set()
    queue: List[Tuple[str, int]] = [(root, 0)]
    result: List[str] = []

    while queue:
        node, depth = queue.pop(0)
        if node in visited or depth > limit:
            continue
        visited.add(node)
        if node != root:
            result.append(node)
        for dependent in dep_graph.get(node, set()):
            if dependent not in visited:
                queue.append((dependent, depth + 1))

    return result


def _classify_impact(ratio: float) -> ImpactLevel:
    """Classify impact level from affected ratio."""
    if ratio <= 0.0:
        return ImpactLevel.NONE
    if ratio < 0.1:
        return ImpactLevel.LOW
    if ratio < 0.3:
        return ImpactLevel.MEDIUM
    if ratio < 0.6:
        return ImpactLevel.HIGH
    return ImpactLevel.CRITICAL


# -- Philosopher -------------------------------------------------------------

class Philosopher:
    """Level 9 foundation questioning engine.

    Loads a system description, generates questions about structural
    aspects, runs what-if simulations, and produces proposals with
    impact analysis.

    Usage::

        phil = Philosopher()
        phil.load_system(system_desc)
        questions = phil.generate_questions()
        result = phil.simulate_removal('some-primitive')
        proposal = phil.propose('Remove redundancy', result)
    """

    __slots__ = (
        '_config', '_system', '_questions', '_simulations',
        '_proposals', '_handlers',
    )

    def __init__(self, config: Optional[PhilosopherConfig] = None) -> None:
        self._config: PhilosopherConfig = config or PhilosopherConfig()
        self._system: Optional[SystemDescription] = None
        self._questions: List[Question] = []
        self._simulations: List[SimulationResult] = []
        self._proposals: Dict[str, Proposal] = {}
        self._handlers: Dict[str, List[Callable[..., Any]]] = {}

    # -- Event emission ------------------------------------------------------

    def _emit(self, event: str, data: Dict[str, Any]) -> None:
        """Dispatch an event to all registered handlers."""
        # A listener that fails does not stop the others or the call that emitted, as in the emitter
        # (level 2) and in Go; and the list is copied, so a listener that unsubscribes does not make
        # the next one skipped. Until 29 Nov 2026 the error came out of the call, after its work was done.
        for fn in list(self._handlers.get(event, [])):
            try:
                fn(data)
            except Exception as exc:
                logging.getLogger(__name__).warning("Error in event listener for '%s': %s", event, exc)

    # -- System loading ------------------------------------------------------

    def load_system(self, system: SystemDescription) -> SystemDescription:
        """Load a system description for analysis.

        Args:
            system: The system description to analyze.

        Returns:
            The loaded system description.

        Raises:
            ValueError: If system name is empty.
        """
        if not system.name or not system.name.strip():
            raise ValueError('System name must not be empty')

        self._system = system
        self._emit('system:loaded', {
            'name': system.name,
            'primitives': len(system.primitives),
            'rules': len(system.rules),
        })
        return system

    def _require_system(self) -> SystemDescription:
        """Return loaded system or raise."""
        if self._system is None:
            raise RuntimeError('No system loaded; call load_system() first')
        return self._system

    # -- Question generation -------------------------------------------------

    def generate_questions(self) -> List[Question]:
        """Generate philosophical questions about the loaded system.

        Produces questions about necessity, sufficiency, dependency,
        redundancy, completeness, and coherence.

        Returns:
            List of generated questions.

        Raises:
            RuntimeError: If no system is loaded.
        """
        system = self._require_system()
        questions: List[Question] = []
        {p.name: p for p in system.primitives}
        dep_graph = _build_dependent_graph(system.primitives)

        for prim in system.primitives:
            # Necessity: is this primitive needed?
            dependents = dep_graph.get(prim.name, set())
            if not dependents and not prim.essential:
                questions.append(Question(
                    kind=QuestionKind.NECESSITY,
                    text=(
                        f'Is {prim.name} necessary? '
                        f'It has no dependents.'
                    ),
                    target=prim.name,
                    context='leaf-primitive',
                    depth=0,
                ))

            # Dependency: are all dependencies justified?
            for dep in prim.dependencies:
                questions.append(Question(
                    kind=QuestionKind.DEPENDENCY,
                    text=(
                        f'Is the dependency from {prim.name} '
                        f'to {dep} justified?'
                    ),
                    target=prim.name,
                    context=f'depends-on:{dep}',
                    depth=1,
                ))

            # Redundancy: do siblings share too many dependencies?
            siblings = [
                p for p in system.primitives
                if p.level == prim.level and p.name != prim.name
            ]
            for sibling in siblings:
                shared = set(prim.dependencies) & set(sibling.dependencies)
                if len(shared) > 1:
                    questions.append(Question(
                        kind=QuestionKind.REDUNDANCY,
                        text=(
                            f'Are {prim.name} and {sibling.name} '
                            f'redundant? They share {len(shared)} '
                            f'dependencies.'
                        ),
                        target=prim.name,
                        context=f'shares-deps-with:{sibling.name}',
                        depth=1,
                    ))

        # Completeness: does each level have primitives?
        levels_present = {p.level for p in system.primitives}
        for level in range(system.levels):
            if level not in levels_present:
                questions.append(Question(
                    kind=QuestionKind.COMPLETENESS,
                    text=f'Level {level} has no primitives. Is this gap intentional?',
                    target=f'level-{level}',
                    context='empty-level',
                    depth=0,
                ))

        # Coherence: do rules have valid targets?
        all_names = {p.name for p in system.primitives}
        for rule in system.rules:
            for target in rule.applies_to:
                if target not in all_names:
                    questions.append(Question(
                        kind=QuestionKind.COHERENCE,
                        text=(
                            f'Rule "{rule.name}" applies to '
                            f'{target}, which does not exist.'
                        ),
                        target=rule.name,
                        context=f'missing-target:{target}',
                        depth=0,
                    ))

        for q in questions:
            self._emit('question:generated', {
                'kind': q.kind.value,
                'text': q.text,
                'target': q.target,
            })

        self._questions.extend(questions)
        return list(questions)

    # -- What-if simulations -------------------------------------------------

    def simulate_removal(self, primitive_name: str) -> SimulationResult:
        """Simulate removing a primitive from the system.

        Args:
            primitive_name: Name of the primitive to remove.

        Returns:
            Simulation result with effects and impact.

        Raises:
            RuntimeError: If no system loaded.
            ValueError: If primitive not found.
        """
        system = self._require_system()
        self._require_primitive(primitive_name)

        dep_graph = _build_dependent_graph(system.primitives)
        affected = _cascade_affected(
            primitive_name, dep_graph, self._config.cascade_depth_limit,
        )

        effects: List[SimulationEffect] = []
        for name in affected:
            ratio = len(affected) / max(len(system.primitives), 1)
            effects.append(SimulationEffect(
                primitive=name,
                description=f'{name} loses dependency on {primitive_name}',
                impact=_classify_impact(ratio),
            ))

        total = len(system.primitives)
        overall_ratio = len(affected) / max(total, 1)
        overall = _classify_impact(overall_ratio)

        result = SimulationResult(
            kind=SimulationKind.REMOVAL,
            target=primitive_name,
            effects=tuple(effects),
            overall_impact=overall,
            description=(
                f'Removing {primitive_name} affects '
                f'{len(affected)}/{total} primitives'
            ),
        )
        self._simulations.append(result)
        self._emit('simulation:completed', {
            'kind': 'removal',
            'target': primitive_name,
            'affected': len(affected),
            'impact': overall.value,
        })
        return result

    def simulate_merge(
        self,
        primitive_a: str,
        primitive_b: str,
    ) -> SimulationResult:
        """Simulate merging two primitives into one.

        Args:
            primitive_a: First primitive name.
            primitive_b: Second primitive name.

        Returns:
            Simulation result with effects and impact.

        Raises:
            RuntimeError: If no system loaded.
            ValueError: If either primitive not found.
        """
        system = self._require_system()
        self._require_primitive(primitive_a)
        self._require_primitive(primitive_b)

        dep_graph = _build_dependent_graph(system.primitives)
        affected_a = set(_cascade_affected(
            primitive_a, dep_graph, self._config.cascade_depth_limit,
        ))
        affected_b = set(_cascade_affected(
            primitive_b, dep_graph, self._config.cascade_depth_limit,
        ))
        all_affected = affected_a | affected_b

        effects: List[SimulationEffect] = []
        for name in sorted(all_affected):
            effects.append(SimulationEffect(
                primitive=name,
                description=(
                    f'{name} references {primitive_a} or {primitive_b}, '
                    f'needs update'
                ),
                impact=ImpactLevel.MEDIUM,
            ))

        total = len(system.primitives)
        ratio = len(all_affected) / max(total, 1)
        overall = _classify_impact(ratio)

        result = SimulationResult(
            kind=SimulationKind.MERGE,
            target=f'{primitive_a}+{primitive_b}',
            effects=tuple(effects),
            overall_impact=overall,
            description=(
                f'Merging {primitive_a} and {primitive_b} affects '
                f'{len(all_affected)}/{total} primitives'
            ),
        )
        self._simulations.append(result)
        self._emit('simulation:completed', {
            'kind': 'merge',
            'target': f'{primitive_a}+{primitive_b}',
            'affected': len(all_affected),
            'impact': overall.value,
        })
        return result

    def simulate_restructure(
        self,
        primitive_name: str,
        new_level: int,
    ) -> SimulationResult:
        """Simulate moving a primitive to a different level.

        Args:
            primitive_name: Name of the primitive to move.
            new_level: Target level.

        Returns:
            Simulation result with effects and impact.

        Raises:
            RuntimeError: If no system loaded.
            ValueError: If primitive not found.
        """
        system = self._require_system()
        prim = self._require_primitive(primitive_name)

        effects: List[SimulationEffect] = []
        prim_map = {p.name: p for p in system.primitives}

        # Check for level-order violations
        for dep_name in prim.dependencies:
            dep = prim_map.get(dep_name)
            if dep and dep.level >= new_level:
                effects.append(SimulationEffect(
                    primitive=dep_name,
                    description=(
                        f'Dependency {dep_name} (level {dep.level}) '
                        f'would be at or above {primitive_name} '
                        f'(new level {new_level})'
                    ),
                    impact=ImpactLevel.HIGH,
                ))

        for dependent_name in prim.dependents:
            dep = prim_map.get(dependent_name)
            if dep and dep.level <= new_level:
                effects.append(SimulationEffect(
                    primitive=dependent_name,
                    description=(
                        f'Dependent {dependent_name} (level {dep.level}) '
                        f'would be at or below {primitive_name} '
                        f'(new level {new_level})'
                    ),
                    impact=ImpactLevel.HIGH,
                ))

        if effects:
            overall = ImpactLevel.HIGH
        elif new_level != prim.level:
            overall = ImpactLevel.LOW
        else:
            overall = ImpactLevel.NONE

        result = SimulationResult(
            kind=SimulationKind.RESTRUCTURE,
            target=primitive_name,
            effects=tuple(effects),
            overall_impact=overall,
            description=(
                f'Moving {primitive_name} from level {prim.level} '
                f'to level {new_level}'
            ),
        )
        self._simulations.append(result)
        self._emit('simulation:completed', {
            'kind': 'restructure',
            'target': primitive_name,
            'impact': overall.value,
        })
        return result

    def _require_primitive(self, name: str) -> SystemPrimitive:
        """Look up a primitive in the loaded system."""
        system = self._require_system()
        for prim in system.primitives:
            if prim.name == name:
                return prim
        raise ValueError(f'Primitive {name} not found in system')

    # -- Proposal generation -------------------------------------------------

    def propose(
        self,
        title: str,
        simulation: SimulationResult,
        benefits: Optional[List[str]] = None,
        risks: Optional[List[str]] = None,
    ) -> Proposal:
        """Create a proposal backed by simulation results.

        Args:
            title: Human-readable proposal title.
            simulation: The simulation that supports this proposal.
            benefits: List of expected benefits.
            risks: List of identified risks.

        Returns:
            The created proposal.

        Raises:
            ValueError: If title is empty.
        """
        if not title or not title.strip():
            raise ValueError('Proposal title must not be empty')

        proposal = Proposal(
            id=_next_proposal_id(),
            title=title,
            description=simulation.description,
            simulation=simulation,
            status=ProposalStatus.DRAFT,
            benefits=tuple(benefits or []),
            risks=tuple(risks or []),
            created_at=time.monotonic(),
        )
        self._proposals[proposal.id] = proposal

        self._emit('proposal:created', {
            'id': proposal.id,
            'title': title,
            'impact': simulation.overall_impact.value,
        })
        return proposal

    def analyze_proposal(self, proposal_id: str) -> Proposal:
        """Mark a proposal as analyzed.

        Args:
            proposal_id: ID of the proposal.

        Returns:
            Updated proposal.

        Raises:
            KeyError: If proposal not found.
        """
        proposal = self._get_proposal(proposal_id)
        proposal.status = ProposalStatus.ANALYZED
        self._emit('proposal:analyzed', {'id': proposal_id})
        return proposal

    def accept_proposal(self, proposal_id: str) -> Proposal:
        """Accept a proposal.

        Args:
            proposal_id: ID of the proposal.

        Returns:
            Updated proposal.

        Raises:
            KeyError: If proposal not found.
        """
        proposal = self._get_proposal(proposal_id)
        proposal.status = ProposalStatus.ACCEPTED
        self._emit('proposal:accepted', {'id': proposal_id})
        return proposal

    def reject_proposal(self, proposal_id: str) -> Proposal:
        """Reject a proposal.

        Args:
            proposal_id: ID of the proposal.

        Returns:
            Updated proposal.

        Raises:
            KeyError: If proposal not found.
        """
        proposal = self._get_proposal(proposal_id)
        proposal.status = ProposalStatus.REJECTED
        self._emit('proposal:rejected', {'id': proposal_id})
        return proposal

    def _get_proposal(self, proposal_id: str) -> Proposal:
        """Look up a proposal by ID."""
        if proposal_id not in self._proposals:
            raise KeyError(f'Proposal {proposal_id} not found')
        return self._proposals[proposal_id]

    # -- Queries -------------------------------------------------------------

    def questions(
        self,
        kind: Optional[QuestionKind] = None,
    ) -> List[Question]:
        """Return generated questions, optionally filtered by kind.

        Args:
            kind: If provided, only return questions of this kind.

        Returns:
            List of matching questions.
        """
        if kind is None:
            return list(self._questions)
        return [q for q in self._questions if q.kind == kind]

    def simulations(self) -> List[SimulationResult]:
        """Return all simulation results."""
        return list(self._simulations)

    def proposals(
        self,
        status: Optional[ProposalStatus] = None,
    ) -> List[Proposal]:
        """Return proposals, optionally filtered by status."""
        if status is None:
            return list(self._proposals.values())
        return [p for p in self._proposals.values() if p.status == status]

    def get_proposal(self, proposal_id: str) -> Proposal:
        """Get a single proposal by ID.

        Raises:
            KeyError: If not found.
        """
        return self._get_proposal(proposal_id)

    def status(self) -> PhilosopherStatus:
        """Return current philosopher status."""
        return PhilosopherStatus(
            system_loaded=self._system is not None,
            questions_generated=len(self._questions),
            simulations_run=len(self._simulations),
            proposals_created=len(self._proposals),
        )

    # -- Events --------------------------------------------------------------

    def on(self, event: str, fn: Callable[..., Any]) -> Callable[[], None]:
        """Subscribe to a philosopher event.

        Args:
            event: Event name (e.g. 'question:generated', 'simulation:completed').
            fn: Callback function.

        Returns:
            Unsubscribe function.
        """
        if event not in self._handlers:
            self._handlers[event] = []
        # Each subscription is its own entry, as in the emitter (level 2), so its unsubscribe removes it and no other, and a second call does nothing. Until 29 Nov 2026 it removed the first entry holding the same function: with one function subscribed twice, unsubscribing one twice removed both.
        entry = lambda *a, _f=fn, **kw: _f(*a, **kw)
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
    'SimulationResult',
    'SimulationEffect',
    'ImpactLevel',
    'Proposal',
    'ProposalStatus',
]
