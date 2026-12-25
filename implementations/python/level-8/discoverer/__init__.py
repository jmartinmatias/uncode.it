"""
discoverer -- Level 8 Primitive

Finds gaps in what the registries hold: two primitives that are often composed together while no
primitive is dedicated to the pair. Each gap gets one proposal for a new primitive, and a council
decides each proposal.

The rules are proved in Lean on a small model (proofs/lean/Uncode/Level8.lean, `discoverer_*`) and
this code is compared with those definitions by scripts/discoverer_diff.py.

Until 7 Dec 2026 this file was another brick under the same name: it looked for levels with no
primitive, primitives missing in a language and compositions naming a missing primitive, and never
counted a composition. The spec asks for "frequent compositions that lack a dedicated primitive",
which is what the TypeScript discoverer did, so that design is now the one in every language.

Composes from L7: registry (where the primitives come from)
Composes from L6: council (who decides a proposal)
"""

from __future__ import annotations

import asyncio
import inspect
import logging
import math
import time
from dataclasses import dataclass
from enum import Enum
from typing import Any, Callable, Dict, List, Optional, Sequence, Set, Tuple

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

class ProposalStatus(Enum):
    """Where a proposal is. `SUBMITTED` is seen only while the council is asked."""
    DRAFT = 'draft'
    SUBMITTED = 'submitted'
    ACCEPTED = 'accepted'
    REJECTED = 'rejected'


@dataclass(frozen=True, slots=True)
class RegistryPrimitive:
    """A primitive as a registry lists it."""
    name: str
    level: int
    lang: str = 'python'
    composes_from: Tuple[str, ...] = ()
    tags: Tuple[str, ...] = ()
    score: Optional[float] = None


@dataclass(frozen=True, slots=True)
class DiscovererRegistry:
    """A registry the discoverer reads: its id, and a function giving its primitives now."""
    id: str
    list: Callable[[], Sequence[RegistryPrimitive]]


@dataclass(frozen=True, slots=True)
class Gap:
    """Two primitives often composed together with no primitive dedicated to the pair."""
    pair: Tuple[str, str]
    frequency: int
    suggested_name: str
    suggested_level: int


@dataclass
class Proposal:
    """A proposal for the primitive a gap asks for."""
    id: str
    name: str
    level: int
    composes_from: Tuple[str, str]
    description: str
    rationale: str
    gap: Gap
    status: ProposalStatus = ProposalStatus.DRAFT
    created_at: float = 0.0
    evaluation_score: Optional[float] = None
    rejection_reason: Optional[str] = None


@dataclass(frozen=True, slots=True)
class CouncilVerdict:
    """What a council says of a proposal."""
    accepted: bool
    score: float
    feedback: Optional[str] = None


@dataclass(frozen=True, slots=True)
class DiscovererStatus:
    """The counts. draft + submitted + accepted + rejected = proposals."""
    registries: int = 0
    gaps: int = 0
    proposals: int = 0
    accepted: int = 0
    rejected: int = 0
    draft: int = 0
    submitted: int = 0


@dataclass
class DiscovererConfig:
    """`gap_threshold`: how many primitives must compose from a pair (default 2; anything that is
    not a whole number of 1 or more counts as 1). `council`: who decides, an object with
    `evaluate(proposal)` or a function of the proposal; with none here and none given to `submit`,
    `submit` refuses. `acceptance_threshold`: the least score that accepts (default 0.6)."""
    gap_threshold: Any = 2
    council: Any = None
    acceptance_threshold: float = 0.6


# -- The gaps ----------------------------------------------------------------

def find_gaps(primitives: Sequence[RegistryPrimitive], threshold: int) -> List[Gap]:
    """The gaps (Level8.lean, `dsGaps`): the pairs of two different names that at least `threshold`
    primitives compose from, that no primitive composes from alone, and whose joined name no
    primitive has; most frequent first, ties in the order of the names."""
    names = {p.name for p in primitives}
    sets = [set(p.composes_from) for p in primitives]
    counts: Dict[Tuple[str, str], int] = {}
    for deps_set in sets:
        deps = sorted(deps_set)
        for i in range(len(deps)):
            for j in range(i + 1, len(deps)):
                counts[(deps[i], deps[j])] = counts.get((deps[i], deps[j]), 0) + 1
    gaps = []
    for (a, b), n in sorted(counts.items(), key=lambda kv: (-kv[1], kv[0])):
        if n < threshold or {a, b} in sets or f'{a}-{b}' in names:
            continue
        level = max([0] + [p.level for p in primitives if p.name in (a, b)]) + 1
        gaps.append(Gap(pair=(a, b), frequency=n, suggested_name=f'{a}-{b}', suggested_level=level))
    return gaps


# -- Discoverer --------------------------------------------------------------

class Discoverer:
    """Level 8 discoverer.

        disc = Discoverer(DiscovererConfig(council=my_council))
        disc.add_registry(DiscovererRegistry('main', lambda: primitives))
        for proposal in disc.propose():
            disc.submit(proposal.id)
    """

    __slots__ = ('_threshold', '_council', '_accept', '_registries', '_gaps', '_seen', '_proposals',
                 '_by_id', '_handlers', '_counter')

    def __init__(self, config: Optional[DiscovererConfig] = None) -> None:
        config = config or DiscovererConfig()
        t = config.gap_threshold
        # not a whole number of 1 or more: 1 (the rule of rows 216 and 254)
        self._threshold: int = max(1, t) if isinstance(t, int) and not isinstance(t, bool) else 1
        self._council = config.council
        self._accept: float = config.acceptance_threshold
        self._registries: Dict[str, Any] = {}
        self._gaps: List[Gap] = []
        self._seen: Set[Tuple[str, str]] = set()
        self._proposals: List[Proposal] = []
        self._by_id: Dict[str, Proposal] = {}
        self._handlers: Dict[str, List[Callable[..., Any]]] = {}
        self._counter = 0

    def _emit(self, event: str, data: Dict[str, Any]) -> None:
        # A listener that fails does not stop the others or the call that emitted, as in the emitter
        # (level 2); and the list is copied, so a listener that unsubscribes does not make the next
        # one skipped.
        for fn in list(self._handlers.get(event, [])):
            try:
                out = fn(data)
                if inspect.isawaitable(out):
                    _run_beside(event, out)
            except Exception as exc:
                logging.getLogger(__name__).warning("Error in event listener for '%s': %s", event, exc)

    # -- Registries ----------------------------------------------------------

    def add_registry(self, registry: Any) -> None:
        """Add a registry: anything with an `id` and a `list()` giving its primitives."""
        rid = getattr(registry, 'id', None)
        if not isinstance(rid, str) or not rid:
            raise ValueError('Registry id must be a non-empty string')
        if rid in self._registries:
            raise ValueError(f"Registry '{rid}' already registered")
        self._registries[rid] = registry

    def remove_registry(self, registry_id: str) -> bool:
        """Remove a registry. True when it was there."""
        return self._registries.pop(registry_id, None) is not None

    def _primitives(self) -> List[RegistryPrimitive]:
        return [p for reg in self._registries.values() for p in reg.list()]

    # -- Gaps ----------------------------------------------------------------

    def scan(self) -> List[Gap]:
        """Look at the registries as they are now. `gaps()` is then the gaps of this moment: a gap
        that a new primitive covers goes, and a frequency follows the registries. Returns the gaps
        this discoverer had never found before, and emits `gap:detected` for each of them."""
        now = find_gaps(self._primitives(), self._threshold)
        self._gaps = now
        fresh = [g for g in now if g.pair not in self._seen]
        self._seen.update(g.pair for g in fresh)
        for gap in fresh:
            self._emit('gap:detected', {'gap': gap})
        return fresh

    def gaps(self) -> List[Gap]:
        """The gaps of the last scan, most frequent first."""
        return list(self._gaps)

    # -- Proposals -----------------------------------------------------------

    def propose(self) -> List[Proposal]:
        """Scan, then make a draft for each gap that has no proposal yet. A gap gets one proposal,
        whatever became of it (`discoverer_one_proposal_per_gap`). Returns the new ones."""
        self.scan()
        proposed = {p.gap.pair for p in self._proposals}
        new: List[Proposal] = []
        for gap in self._gaps:
            if gap.pair in proposed:
                continue
            self._counter += 1
            a, b = gap.pair
            proposal = Proposal(
                id=f'proposal-{self._counter}',
                name=gap.suggested_name,
                level=gap.suggested_level,
                composes_from=gap.pair,
                description=f'Primitive that unifies {a} and {b} composition pattern',
                rationale=f'Pair ({a}, {b}) co-occurs {gap.frequency} times without a dedicated primitive',
                gap=gap,
                status=ProposalStatus.DRAFT,
                created_at=time.time(),
            )
            self._proposals.append(proposal)
            self._by_id[proposal.id] = proposal
            new.append(proposal)
        for proposal in new:  # told once all are in place
            self._emit('proposal:created', {'proposal': proposal})
        return new

    def submit(self, proposal_id: str, council: Any = None) -> Proposal:
        """Ask a council to decide a draft: the one given here, else the config's.

        Raises KeyError when there is no such proposal, and ValueError when it is not a draft, when
        there is no council, or when the council's answer is not a verdict. A council that raises,
        or gives no verdict, has decided nothing: the proposal is a draft again.
        """
        if proposal_id not in self._by_id:
            raise KeyError(f"Proposal '{proposal_id}' not found")
        proposal = self._by_id[proposal_id]
        if proposal.status is not ProposalStatus.DRAFT:
            raise ValueError(f"Proposal '{proposal_id}' is not in draft status (current: {proposal.status.value})")
        judge = council if council is not None else self._council
        if judge is None:
            raise ValueError(f"Proposal '{proposal_id}' cannot be submitted: no council")

        proposal.status = ProposalStatus.SUBMITTED
        self._emit('proposal:submitted', {'proposal': proposal})
        try:
            evaluate = getattr(judge, 'evaluate', judge)
            verdict = evaluate(proposal)
            if not isinstance(getattr(verdict, 'accepted', None), bool):
                if hasattr(verdict, 'close'):
                    verdict.close()  # a coroutine: this discoverer does not wait
                raise ValueError(f"Proposal '{proposal_id}': the council gave no verdict")
        except BaseException:
            proposal.status = ProposalStatus.DRAFT
            raise

        raw = getattr(verdict, 'score', None)
        score = float(raw) if isinstance(raw, (int, float)) and not isinstance(raw, bool) and math.isfinite(raw) else None
        proposal.evaluation_score = score
        if verdict.accepted and score is not None and score >= self._accept:
            proposal.status = ProposalStatus.ACCEPTED
            self._emit('proposal:accepted', {'proposal': proposal, 'score': score})
        else:
            feedback = getattr(verdict, 'feedback', None)
            proposal.status = ProposalStatus.REJECTED
            proposal.rejection_reason = (
                feedback if isinstance(feedback, str) and feedback else
                'Rejected by the council' if not verdict.accepted else
                'No score given' if score is None else
                f'Score {score} below threshold {self._accept}')
            self._emit('proposal:rejected', {'proposal': proposal, 'reason': proposal.rejection_reason})
        return proposal

    def submit_all(self, council: Any = None) -> List[Proposal]:
        """Submit every draft, oldest first. Stops at the first submit that raises."""
        return [self.submit(p.id, council) for p in [p for p in self._proposals if p.status is ProposalStatus.DRAFT]]

    def proposals(self) -> List[Proposal]:
        """Every proposal, oldest first."""
        return list(self._proposals)

    def status(self) -> DiscovererStatus:
        def count(s: ProposalStatus) -> int:
            return sum(1 for p in self._proposals if p.status is s)
        return DiscovererStatus(
            registries=len(self._registries), gaps=len(self._gaps), proposals=len(self._proposals),
            accepted=count(ProposalStatus.ACCEPTED), rejected=count(ProposalStatus.REJECTED),
            draft=count(ProposalStatus.DRAFT), submitted=count(ProposalStatus.SUBMITTED))

    # -- Events --------------------------------------------------------------

    def on(self, event: str, fn: Callable[..., Any]) -> Callable[[], None]:
        """Listen to 'gap:detected', 'proposal:created', 'proposal:submitted', 'proposal:accepted'
        or 'proposal:rejected'. Returns the function that stops listening."""
        # Each subscription is its own entry, as in the emitter (level 2), so its unsubscribe
        # removes it and no other, and a second call does nothing.
        def entry(*a: Any, _f: Callable[..., Any] = fn, **kw: Any) -> Any:
            return _f(*a, **kw)
        self._handlers.setdefault(event, []).append(entry)

        def unsubscribe() -> None:
            try:
                self._handlers[event].remove(entry)
            except (ValueError, KeyError):
                pass
        return unsubscribe

    def destroy(self) -> None:
        """Forget the registries, gaps, proposals and listeners."""
        self._registries.clear()
        self._gaps = []
        self._seen.clear()
        self._proposals = []
        self._by_id.clear()
        self._handlers.clear()


def discoverer(config: Optional[DiscovererConfig] = None) -> Discoverer:
    """Create a discoverer."""
    return Discoverer(config)


__all__ = [
    'discoverer',
    'Discoverer',
    'DiscovererConfig',
    'DiscovererRegistry',
    'DiscovererStatus',
    'RegistryPrimitive',
    'Gap',
    'Proposal',
    'ProposalStatus',
    'CouncilVerdict',
    'find_gaps',
]
