"""
discoverer -- Level 8 Primitive

Autonomous primitive discovery. Analyzes a registry for gaps in
coverage, generates spec proposals for missing primitives, tracks
proposals through a lifecycle, and submits them for council evaluation.

Composes from L7: registry (gap analysis source)
Composes from L6: council (proposal evaluation)
Composes from L5: agent (discovery intelligence)
Composes from L4: event-bus (discovery events)
"""

from __future__ import annotations

import logging
import time
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Callable, Dict, List, Optional, Set, Tuple


# -- Types -------------------------------------------------------------------

class ProposalStatus(Enum):
    """Lifecycle status of a discovery proposal."""
    DRAFT = 'draft'
    SUBMITTED = 'submitted'
    APPROVED = 'approved'
    REJECTED = 'rejected'
    IMPLEMENTED = 'implemented'


class GapKind(Enum):
    """Classification of a detected gap."""
    MISSING_LEVEL = 'missing-level'
    MISSING_LANG = 'missing-lang'
    COMPOSITION_GAP = 'composition-gap'
    COVERAGE_GAP = 'coverage-gap'


@dataclass(frozen=True, slots=True)
class RegistryPrimitive:
    """Lightweight view of a primitive in a registry."""
    name: str
    level: int
    lang: str
    composes_from: Tuple[str, ...] = ()
    tags: Tuple[str, ...] = ()
    score: Optional[float] = None


@dataclass(frozen=True, slots=True)
class Gap:
    """A detected gap in the registry."""
    kind: GapKind
    description: str
    level: Optional[int] = None
    lang: Optional[str] = None
    related_primitives: Tuple[str, ...] = ()


@dataclass
class Proposal:
    """A spec proposal for a missing primitive."""
    id: str
    name: str
    level: int
    lang: str
    description: str
    gap: Gap
    status: ProposalStatus = ProposalStatus.DRAFT
    council_score: Optional[float] = None
    council_feedback: Optional[str] = None
    created_at: float = 0.0
    updated_at: float = 0.0


@dataclass(frozen=True, slots=True)
class CouncilVerdict:
    """Result from council evaluation of a proposal."""
    approved: bool
    score: float
    feedback: str


@dataclass
class DiscovererStatus:
    """Current status of the discoverer."""
    gaps_found: int = 0
    proposals_total: int = 0
    proposals_draft: int = 0
    proposals_submitted: int = 0
    proposals_approved: int = 0
    proposals_rejected: int = 0
    proposals_implemented: int = 0


@dataclass
class DiscovererConfig:
    """Configuration for the discoverer."""
    supported_levels: List[int] = field(default_factory=lambda: list(range(8)))
    supported_langs: List[str] = field(
        default_factory=lambda: ['python', 'typescript'],
    )
    min_approval_score: float = 3.5
    council_evaluator: Optional[Callable[[Proposal], CouncilVerdict]] = None


# -- Helpers -----------------------------------------------------------------

_proposal_counter: int = 0


def _next_proposal_id() -> str:
    """Generate a unique proposal ID."""
    global _proposal_counter
    _proposal_counter += 1
    return f'prop-{_proposal_counter:04d}'


def _group_by_level(
    primitives: List[RegistryPrimitive],
) -> Dict[int, List[RegistryPrimitive]]:
    """Group primitives by level."""
    groups: Dict[int, List[RegistryPrimitive]] = {}
    for p in primitives:
        groups.setdefault(p.level, []).append(p)
    return groups


def _group_by_lang(
    primitives: List[RegistryPrimitive],
) -> Dict[str, List[RegistryPrimitive]]:
    """Group primitives by language."""
    groups: Dict[str, List[RegistryPrimitive]] = {}
    for p in primitives:
        groups.setdefault(p.lang, []).append(p)
    return groups


# -- Discoverer --------------------------------------------------------------

class Discoverer:
    """Level 8 autonomous primitive discovery engine.

    Analyzes registries for gaps in coverage, generates spec proposals
    for missing primitives, and tracks them through a lifecycle.

    Usage::

        disc = Discoverer(config)
        gaps = disc.analyze(registry_primitives)
        proposals = disc.generate_proposals(gaps)
        disc.submit(proposals[0].id)
    """

    __slots__ = ('_config', '_gaps', '_proposals', '_handlers')

    def __init__(self, config: Optional[DiscovererConfig] = None) -> None:
        self._config: DiscovererConfig = config or DiscovererConfig()
        self._gaps: List[Gap] = []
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

    # -- Gap analysis --------------------------------------------------------

    def analyze(self, primitives: List[RegistryPrimitive]) -> List[Gap]:
        """Analyze a set of registry primitives for gaps.

        Detects missing level coverage, missing language coverage,
        and composition gaps.

        Args:
            primitives: Current primitives in the registry.

        Returns:
            List of detected gaps.
        """
        gaps: List[Gap] = []
        by_level = _group_by_level(primitives)
        _group_by_lang(primitives)
        all_names = {p.name for p in primitives}

        # Missing level coverage
        for level in self._config.supported_levels:
            if level not in by_level:
                gap = Gap(
                    kind=GapKind.MISSING_LEVEL,
                    description=f'No primitives at level {level}',
                    level=level,
                )
                gaps.append(gap)

        # Missing language coverage: for each primitive name, check all langs
        name_langs: Dict[str, Set[str]] = {}
        for p in primitives:
            name_langs.setdefault(p.name, set()).add(p.lang)

        for name, langs in name_langs.items():
            for target_lang in self._config.supported_langs:
                if target_lang not in langs:
                    gap = Gap(
                        kind=GapKind.MISSING_LANG,
                        description=(
                            f'{name} missing {target_lang} implementation'
                        ),
                        lang=target_lang,
                        related_primitives=(name,),
                    )
                    gaps.append(gap)

        # Composition gaps: referenced deps that don't exist
        for p in primitives:
            for dep in p.composes_from:
                if dep not in all_names:
                    gap = Gap(
                        kind=GapKind.COMPOSITION_GAP,
                        description=(
                            f'{p.name} depends on missing primitive {dep}'
                        ),
                        related_primitives=(p.name, dep),
                    )
                    gaps.append(gap)

        for gap in gaps:
            self._emit('gap:detected', {
                'kind': gap.kind.value,
                'description': gap.description,
            })

        self._gaps = gaps
        return list(gaps)

    # -- Proposal generation -------------------------------------------------

    def generate_proposals(
        self,
        gaps: Optional[List[Gap]] = None,
    ) -> List[Proposal]:
        """Generate spec proposals from detected gaps.

        Args:
            gaps: Gaps to generate proposals for. Uses last analysis
                  result if not provided.

        Returns:
            List of generated proposals.
        """
        target_gaps = gaps if gaps is not None else self._gaps
        now = time.monotonic()
        proposals: List[Proposal] = []

        for gap in target_gaps:
            name = self._proposal_name_from_gap(gap)
            level = gap.level if gap.level is not None else 0
            lang = gap.lang or self._config.supported_langs[0]

            proposal = Proposal(
                id=_next_proposal_id(),
                name=name,
                level=level,
                lang=lang,
                description=gap.description,
                gap=gap,
                status=ProposalStatus.DRAFT,
                created_at=now,
                updated_at=now,
            )
            self._proposals[proposal.id] = proposal
            proposals.append(proposal)

            self._emit('proposal:created', {
                'id': proposal.id,
                'name': proposal.name,
                'status': proposal.status.value,
            })

        return proposals

    def _proposal_name_from_gap(self, gap: Gap) -> str:
        """Derive a primitive name from a gap."""
        if gap.kind == GapKind.MISSING_LEVEL:
            return f'level-{gap.level}-core'
        if gap.kind == GapKind.MISSING_LANG:
            related = gap.related_primitives[0] if gap.related_primitives else 'unknown'
            return f'{related}-{gap.lang}'
        if gap.kind == GapKind.COMPOSITION_GAP:
            missing = gap.related_primitives[-1] if gap.related_primitives else 'dep'
            return missing
        return 'discovered-primitive'

    # -- Proposal lifecycle --------------------------------------------------

    def submit(self, proposal_id: str) -> Proposal:
        """Submit a proposal for council evaluation.

        Args:
            proposal_id: ID of the proposal to submit.

        Returns:
            Updated proposal.

        Raises:
            KeyError: If proposal not found.
            ValueError: If proposal is not in DRAFT status.
        """
        proposal = self._get_proposal(proposal_id)
        if proposal.status != ProposalStatus.DRAFT:
            raise ValueError(
                f'Can only submit DRAFT proposals, got {proposal.status.value}'
            )

        proposal.status = ProposalStatus.SUBMITTED
        proposal.updated_at = time.monotonic()

        self._emit('proposal:submitted', {
            'id': proposal.id,
            'name': proposal.name,
        })

        # Auto-evaluate if council evaluator is configured
        evaluator = self._config.council_evaluator
        if evaluator is not None:
            verdict = evaluator(proposal)
            proposal.council_score = verdict.score
            proposal.council_feedback = verdict.feedback

            if verdict.approved and verdict.score >= self._config.min_approval_score:
                proposal.status = ProposalStatus.APPROVED
                self._emit('proposal:approved', {
                    'id': proposal.id,
                    'score': verdict.score,
                })
            else:
                proposal.status = ProposalStatus.REJECTED
                self._emit('proposal:rejected', {
                    'id': proposal.id,
                    'score': verdict.score,
                    'feedback': verdict.feedback,
                })

            proposal.updated_at = time.monotonic()

        return proposal

    def mark_implemented(self, proposal_id: str) -> Proposal:
        """Mark an approved proposal as implemented.

        Args:
            proposal_id: ID of the proposal.

        Returns:
            Updated proposal.

        Raises:
            KeyError: If proposal not found.
            ValueError: If proposal is not APPROVED.
        """
        proposal = self._get_proposal(proposal_id)
        if proposal.status != ProposalStatus.APPROVED:
            raise ValueError(
                f'Can only implement APPROVED proposals, '
                f'got {proposal.status.value}'
            )
        proposal.status = ProposalStatus.IMPLEMENTED
        proposal.updated_at = time.monotonic()

        self._emit('proposal:implemented', {
            'id': proposal.id,
            'name': proposal.name,
        })
        return proposal

    def _get_proposal(self, proposal_id: str) -> Proposal:
        """Look up a proposal by ID, raising KeyError if missing."""
        if proposal_id not in self._proposals:
            raise KeyError(f'Proposal {proposal_id} not found')
        return self._proposals[proposal_id]

    # -- Queries -------------------------------------------------------------

    def gaps(self) -> List[Gap]:
        """Return all detected gaps from the last analysis."""
        return list(self._gaps)

    def proposals(
        self,
        status: Optional[ProposalStatus] = None,
    ) -> List[Proposal]:
        """Return proposals, optionally filtered by status.

        Args:
            status: If provided, only return proposals with this status.

        Returns:
            List of matching proposals.
        """
        if status is None:
            return list(self._proposals.values())
        return [p for p in self._proposals.values() if p.status == status]

    def get_proposal(self, proposal_id: str) -> Proposal:
        """Get a single proposal by ID.

        Raises:
            KeyError: If not found.
        """
        return self._get_proposal(proposal_id)

    def status(self) -> DiscovererStatus:
        """Return current discoverer status."""
        counts: Dict[ProposalStatus, int] = {}
        for p in self._proposals.values():
            counts[p.status] = counts.get(p.status, 0) + 1

        return DiscovererStatus(
            gaps_found=len(self._gaps),
            proposals_total=len(self._proposals),
            proposals_draft=counts.get(ProposalStatus.DRAFT, 0),
            proposals_submitted=counts.get(ProposalStatus.SUBMITTED, 0),
            proposals_approved=counts.get(ProposalStatus.APPROVED, 0),
            proposals_rejected=counts.get(ProposalStatus.REJECTED, 0),
            proposals_implemented=counts.get(ProposalStatus.IMPLEMENTED, 0),
        )

    # -- Events --------------------------------------------------------------

    def on(self, event: str, fn: Callable[..., Any]) -> Callable[[], None]:
        """Subscribe to a discoverer event.

        Args:
            event: Event name (e.g. 'gap:detected', 'proposal:created').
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

def discoverer(config: Optional[DiscovererConfig] = None) -> Discoverer:
    """Create a discoverer instance."""
    return Discoverer(config)


__all__ = [
    'discoverer',
    'Discoverer',
    'DiscovererConfig',
    'DiscovererStatus',
    'RegistryPrimitive',
    'Gap',
    'GapKind',
    'Proposal',
    'ProposalStatus',
    'CouncilVerdict',
]
