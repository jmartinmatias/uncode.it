"""
empathy -- Level 10 Primitive

A model of each user, built from what the user was seen to do and from nothing else. The engine
observes interactions (queries, navigations, errors, feedback), keeps the newest of each user, and
from those works out a profile (expertise, preferences, goals, frustrations), the needs the profile
points to, most certain first, and one recommendation for each of the most certain needs.

Rewritten on 7 Dec 2026 to the design the three languages share (specs/level-10/empathy/SPEC.md).
Until then this file held another brick under the same name: one user, fed with signals, whose
expertise and sentiment the caller set by hand. The rules are proved in Lean on a model
(proofs/lean/Uncode/Level10.lean, `empathy_*`).

Imports no other brick.
"""

from __future__ import annotations

import asyncio
import inspect
import logging
import math
from dataclasses import dataclass
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple, Union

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


DEFAULT_PROFILE_THRESHOLD = 3
DEFAULT_MAX_RECOMMENDATIONS = 10
DEFAULT_PROFILE_DEPTH = 200

EXPERTISE_LEVELS = ('novice', 'intermediate', 'advanced', 'expert')
COMPLEXITIES = ('simple', 'moderate', 'complex')
SENTIMENTS = ('positive', 'neutral', 'negative')


# -- Types -------------------------------------------------------------------

@dataclass(frozen=True, slots=True)
class QueryInteraction:
    """The user asked something. `complexity` is 'simple', 'moderate' or 'complex'."""
    user_id: str
    timestamp: float
    content: str = ''
    complexity: str = 'moderate'
    kind: str = 'query'


@dataclass(frozen=True, slots=True)
class NavigationInteraction:
    """The user went from `source` to `target` (`from` is a word of the language)."""
    user_id: str
    timestamp: float
    source: str = ''
    target: str = ''
    duration: float = 0.0
    kind: str = 'navigation'


@dataclass(frozen=True, slots=True)
class ErrorInteraction:
    """The user met an error of type `error_type`."""
    user_id: str
    timestamp: float
    error_type: str = ''
    context: str = ''
    recovered: bool = False
    kind: str = 'error'


@dataclass(frozen=True, slots=True)
class FeedbackInteraction:
    """The user said something. `sentiment` is 'positive', 'neutral' or 'negative'."""
    user_id: str
    timestamp: float
    sentiment: str = 'neutral'
    content: str = ''
    kind: str = 'feedback'


Interaction = Union[QueryInteraction, NavigationInteraction, ErrorInteraction, FeedbackInteraction]
_KINDS = {
    QueryInteraction: 'query', NavigationInteraction: 'navigation',
    ErrorInteraction: 'error', FeedbackInteraction: 'feedback',
}


@dataclass(frozen=True, slots=True)
class UserPreference:
    """A preference read from the interactions. `category` is 'navigation' or 'query-complexity'."""
    category: str
    value: str
    confidence: float
    observed_count: int


@dataclass(frozen=True, slots=True)
class UserGoal:
    """A goal read from the interactions."""
    id: str
    description: str
    progress: float
    related_interactions: int


@dataclass(frozen=True, slots=True)
class UserFrustration:
    """A frustration read from repeated errors or negative feedback. `severity` is 'low', 'medium' or 'high'."""
    id: str
    description: str
    severity: str
    occurrences: int
    last_seen: float


@dataclass(frozen=True, slots=True)
class UserProfile:
    """The profile of a user: what the kept interactions say and nothing more."""
    user_id: str
    expertise: str
    preferences: Tuple[UserPreference, ...]
    goals: Tuple[UserGoal, ...]
    frustrations: Tuple[UserFrustration, ...]
    interaction_count: int
    first_seen: float
    last_seen: float


@dataclass(frozen=True, slots=True)
class AnticipatedNeed:
    """A need the profile points to. `kind` is 'guidance', 'recovery', 'advanced' or 'simplification'."""
    kind: str
    user_id: str
    area: str
    confidence: float
    reason: str


@dataclass(frozen=True, slots=True)
class AdaptationRecommendation:
    """One recommendation, made from one need. `priority` is 'low', 'medium', 'high' or 'critical'."""
    id: str
    user_id: str
    title: str
    description: str
    priority: str
    need: AnticipatedNeed


@dataclass
class EmpathyConfig:
    """Configuration. A value that is not a whole number of at least 1 counts as the default."""
    profile_threshold: int = DEFAULT_PROFILE_THRESHOLD
    max_recommendations: int = DEFAULT_MAX_RECOMMENDATIONS
    profile_depth: int = DEFAULT_PROFILE_DEPTH


@dataclass
class EmpathyStatus:
    users_tracked: int = 0
    total_interactions: int = 0
    profiles_built: int = 0
    needs_anticipated: int = 0
    recommendations_generated: int = 0


# -- Pure helpers ------------------------------------------------------------

def _blank(text: Any) -> bool:
    """Not a text, or nothing but spaces, tabs and line ends."""
    return not isinstance(text, str) or all(ch in ' \t\n\r' for ch in text)


def _at_least_one(value: Any, fallback: int) -> int:
    """A whole number of at least 1, or the fallback."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return fallback
    if isinstance(value, float) and not (math.isfinite(value) and value == int(value)):
        return fallback
    return int(value) if value >= 1 else fallback


def refusal(interaction: Any) -> Optional[str]:
    """Why an interaction cannot be observed, or None when it can."""
    kind = _KINDS.get(type(interaction))
    if kind is None:
        return 'Interaction must be a query, navigation, error or feedback interaction'
    if _blank(interaction.user_id):
        return 'Interaction must have a non-empty user_id'
    if interaction.kind != kind:
        return 'Interaction kind must be query, navigation, error or feedback'
    ts = interaction.timestamp
    if isinstance(ts, bool) or not isinstance(ts, (int, float)) or (isinstance(ts, float) and not math.isfinite(ts)):
        return 'Interaction timestamp must be a finite number'
    if kind == 'query' and interaction.complexity not in COMPLEXITIES:
        return 'Query complexity must be simple, moderate or complex'
    if kind == 'feedback' and interaction.sentiment not in SENTIMENTS:
        return 'Feedback sentiment must be positive, neutral or negative'
    return None


def _tally(xs: Sequence[str]) -> List[Tuple[str, int]]:
    """The different texts of a list, in the order they first come, each with how often it comes."""
    counts: Dict[str, int] = {}
    for x in xs:
        counts[x] = counts.get(x, 0) + 1
    return list(counts.items())


def _queries(ints: Sequence[Interaction]) -> List[QueryInteraction]:
    return [i for i in ints if i.kind == 'query']


def _navs(ints: Sequence[Interaction]) -> List[NavigationInteraction]:
    return [i for i in ints if i.kind == 'navigation']


def _errors(ints: Sequence[Interaction]) -> List[ErrorInteraction]:
    return [i for i in ints if i.kind == 'error']


def _count(queries: Sequence[QueryInteraction], complexity: str) -> int:
    return sum(1 for q in queries if q.complexity == complexity)


def infer_expertise(ints: Sequence[Interaction]) -> str:
    """The expertise the interactions show. Whole numbers only, so that every language draws the
    line at the same place: errors are under a tenth of all when `errors * 10 < all`. Without a
    complex query nobody is advanced or expert: there is nothing to show it."""
    queries = _queries(ints)
    complex_n = _count(queries, 'complex')
    simple = _count(queries, 'simple')
    errors = len(_errors(ints))
    total = len(ints)
    if complex_n > simple and errors * 10 < total:
        return 'expert'
    if complex_n >= simple and complex_n > 0 and errors * 5 < total:
        return 'advanced'
    if errors * 5 > total * 2:
        return 'novice'
    return 'intermediate'


def extract_preferences(ints: Sequence[Interaction]) -> List[UserPreference]:
    """A destination gone to at least twice is a preference; so is the complexity asked most often."""
    preferences: List[UserPreference] = []
    navs = _navs(ints)
    for dest, count in _tally([n.target for n in navs]):
        if count >= 2:
            preferences.append(UserPreference('navigation', dest, count / len(navs), count))
    queries = _queries(ints)
    best: Optional[Tuple[str, int]] = None
    for entry in _tally([q.complexity for q in queries]):
        # the first seen among equals
        if best is None or entry[1] > best[1]:
            best = entry
    if best is not None:
        preferences.append(UserPreference('query-complexity', best[0], best[1] / len(queries), best[1]))
    return preferences


def infer_goals(ints: Sequence[Interaction]) -> List[UserGoal]:
    """Three different destinations make an exploring goal; two complex queries make a learning goal."""
    goals: List[UserGoal] = []
    navs = _navs(ints)
    destinations = [d for d, _ in _tally([n.target for n in navs])]
    if len(destinations) >= 3:
        goals.append(UserGoal(
            id='goal:explore',
            description='Exploring multiple areas: ' + ', '.join(destinations[:3]),
            progress=min(len(destinations), 5) / 5,
            related_interactions=len(navs),
        ))
    complex_n = _count(_queries(ints), 'complex')
    if complex_n >= 2:
        goals.append(UserGoal(
            id='goal:learn',
            description='Deepening understanding through complex queries',
            progress=min(complex_n, 5) / 5,
            related_interactions=complex_n,
        ))
    return goals


def detect_frustrations(ints: Sequence[Interaction]) -> List[UserFrustration]:
    """An error type seen at least twice is a frustration; so is any negative feedback."""
    frustrations: List[UserFrustration] = []
    errors = _errors(ints)
    for error_type, n in _tally([e.error_type for e in errors]):
        if n >= 2:
            frustrations.append(UserFrustration(
                id='frustration:error:' + error_type,
                description='Repeated %s errors (%d occurrences)' % (error_type, n),
                severity='high' if n >= 4 else 'medium' if n >= 3 else 'low',
                occurrences=n,
                last_seen=max(e.timestamp for e in errors if e.error_type == error_type),
            ))
    negative = [i for i in ints if i.kind == 'feedback' and i.sentiment == 'negative']
    if negative:
        n = len(negative)
        frustrations.append(UserFrustration(
            id='frustration:feedback',
            description='Negative feedback: ' + negative[0].content,
            severity='high' if n >= 3 else 'medium' if n >= 2 else 'low',
            occurrences=n,
            last_seen=max(f.timestamp for f in negative),
        ))
    return frustrations


def profile_of(user_id: str, ints: Sequence[Interaction]) -> UserProfile:
    """The profile of a user from the kept interactions, which must not be empty."""
    return UserProfile(
        user_id=user_id,
        expertise=infer_expertise(ints),
        preferences=tuple(extract_preferences(ints)),
        goals=tuple(infer_goals(ints)),
        frustrations=tuple(detect_frustrations(ints)),
        interaction_count=len(ints),
        first_seen=min(i.timestamp for i in ints),
        last_seen=max(i.timestamp for i in ints),
    )


def needs_of(user_id: str, ints: Sequence[Interaction]) -> List[AnticipatedNeed]:
    """The needs the interactions point to, most certain first; equals in the order they are found."""
    expertise = infer_expertise(ints)
    needs: List[AnticipatedNeed] = []
    if expertise == 'novice':
        needs.append(AnticipatedNeed(
            'guidance', user_id, 'general', 0.9,
            'User expertise level is novice, likely needs step-by-step guidance'))
    for f in detect_frustrations(ints):
        if f.severity != 'low':
            needs.append(AnticipatedNeed(
                'recovery', user_id, f.description, 0.9 if f.severity == 'high' else 0.7,
                'User frustrated by: ' + f.description))
    queries = _queries(ints)
    if expertise in ('expert', 'advanced') and _count(queries, 'complex') >= 2:
        needs.append(AnticipatedNeed(
            'advanced', user_id, 'complex-queries', 0.8,
            'User frequently makes complex queries, may benefit from advanced tools'))
    if expertise == 'intermediate' and _count(queries, 'simple') >= 3:
        needs.append(AnticipatedNeed(
            'simplification', user_id, 'interface', 0.6,
            'User makes many simple queries despite intermediate expertise'))
    # sorted is stable: equals stay in the order found
    return sorted(needs, key=lambda n: -n.confidence)


def priority_of(confidence: float) -> str:
    """The priority of a need of that confidence."""
    if confidence >= 0.9:
        return 'critical'
    if confidence >= 0.7:
        return 'high'
    if confidence >= 0.5:
        return 'medium'
    return 'low'


_TITLES = {
    'guidance': 'Provide guided onboarding',
    'simplification': 'Simplify interface for user',
    'advanced': 'Unlock advanced features',
    'recovery': 'Address user frustration',
}


# -- Empathy -----------------------------------------------------------------

class Empathy:
    """Level 10 user modeling engine.

    Usage::

        emp = Empathy()
        emp.observe(QueryInteraction('ana', 1.0, 'how do I...', 'complex'))
        ...
        emp.profile('ana')              # None until the user has three interactions
        emp.anticipate_needs('ana')
        emp.generate_recommendations('ana')
    """

    __slots__ = (
        '_threshold', '_max_recommendations', '_depth', '_interactions', '_handlers',
        '_needs_anticipated', '_recommendations_generated',
    )

    def __init__(self, config: Optional[EmpathyConfig] = None) -> None:
        cfg = config if isinstance(config, EmpathyConfig) else EmpathyConfig()
        self._threshold: int = _at_least_one(cfg.profile_threshold, DEFAULT_PROFILE_THRESHOLD)
        self._max_recommendations: int = _at_least_one(cfg.max_recommendations, DEFAULT_MAX_RECOMMENDATIONS)
        self._depth: int = _at_least_one(cfg.profile_depth, DEFAULT_PROFILE_DEPTH)
        # users in the order they were first seen; a dict keeps that order
        self._interactions: Dict[str, List[Interaction]] = {}
        self._handlers: Dict[str, List[Callable[..., Any]]] = {}
        self._needs_anticipated: int = 0
        self._recommendations_generated: int = 0

    # -- Events --------------------------------------------------------------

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

    def on(self, event: str, fn: Callable[..., Any]) -> Callable[[], None]:
        """Subscribe to an event ('interaction:observed', 'profile:updated', 'need:anticipated',
        'recommendation:generated'). Returns the unsubscribe of this subscription and of no other."""
        entry = lambda *a, _f=fn, **kw: _f(*a, **kw)  # noqa: E731
        self._handlers.setdefault(event, []).append(entry)

        def unsubscribe() -> None:
            try:
                self._handlers[event].remove(entry)
            except (ValueError, KeyError):
                pass
        return unsubscribe

    # -- Observation ---------------------------------------------------------

    def observe(self, interaction: Interaction) -> None:
        """Record one interaction. Raises ValueError on one that is not well formed; nothing is
        kept of it."""
        why = refusal(interaction)
        if why is not None:
            raise ValueError(why)
        kept = self._interactions.setdefault(interaction.user_id, [])
        kept.append(interaction)
        if len(kept) > self._depth:
            del kept[:len(kept) - self._depth]
        self._emit('interaction:observed', {'interaction': interaction})
        if len(kept) >= self._threshold:
            self._emit('profile:updated', {'profile': profile_of(interaction.user_id, kept)})

    def _profiled(self, user_id: str) -> List[Interaction]:
        """The kept interactions of a user who has a profile; raises otherwise."""
        kept = self._interactions.get(user_id)
        if not kept:
            raise KeyError("No interactions observed for user '%s'" % user_id)
        if len(kept) < self._threshold:
            raise ValueError("Not enough interactions for user '%s' (need %d, have %d)"
                             % (user_id, self._threshold, len(kept)))
        return kept

    # -- Profile, needs, recommendations ---------------------------------------

    def build_profile(self, user_id: str) -> UserProfile:
        """The profile of a user. Raises KeyError for a user never seen and ValueError for one
        with fewer kept interactions than the threshold."""
        return profile_of(user_id, self._profiled(user_id))

    def profile(self, user_id: str) -> Optional[UserProfile]:
        """The profile of a user, or None when the user has none."""
        kept = self._interactions.get(user_id)
        if not kept or len(kept) < self._threshold:
            return None
        return profile_of(user_id, kept)

    def anticipate_needs(self, user_id: str) -> List[AnticipatedNeed]:
        """The needs of a user, most certain first. Raises when the user has no profile."""
        needs = needs_of(user_id, self._profiled(user_id))
        self._needs_anticipated += len(needs)
        for need in needs:
            self._emit('need:anticipated', {'need': need})
        return needs

    def generate_recommendations(self, user_id: str) -> List[AdaptationRecommendation]:
        """One recommendation for each of the most certain needs. Raises when the user has no profile."""
        recs: List[AdaptationRecommendation] = []
        for need in self.anticipate_needs(user_id)[:self._max_recommendations]:
            self._recommendations_generated += 1
            recs.append(AdaptationRecommendation(
                id='rec-%d' % self._recommendations_generated,
                user_id=user_id,
                title=_TITLES[need.kind],
                description=need.reason,
                priority=priority_of(need.confidence),
                need=need,
            ))
        for rec in recs:
            self._emit('recommendation:generated', {'recommendation': rec})
        return recs

    # -- Queries -------------------------------------------------------------

    def interactions(self, user_id: str) -> List[Interaction]:
        """The kept interactions of a user, oldest first. A new list each call."""
        return list(self._interactions.get(user_id, []))

    def profiles(self) -> List[UserProfile]:
        """Every profile, the user seen last first; users seen last at the same time stay in the
        order they were first seen."""
        found = [profile_of(u, kept) for u, kept in self._interactions.items() if len(kept) >= self._threshold]
        return sorted(found, key=lambda p: -p.last_seen)

    def status(self) -> EmpathyStatus:
        return EmpathyStatus(
            users_tracked=len(self._interactions),
            total_interactions=sum(len(k) for k in self._interactions.values()),
            profiles_built=sum(1 for k in self._interactions.values() if len(k) >= self._threshold),
            needs_anticipated=self._needs_anticipated,
            recommendations_generated=self._recommendations_generated,
        )

    def destroy(self) -> None:
        """Forget everything. The engine can be used again."""
        self._interactions = {}
        self._handlers = {}
        self._needs_anticipated = 0
        self._recommendations_generated = 0


# -- Factory function --------------------------------------------------------

def empathy(config: Optional[EmpathyConfig] = None) -> Empathy:
    """Create an empathy engine."""
    return Empathy(config)


__all__ = [
    'empathy',
    'Empathy',
    'EmpathyConfig',
    'EmpathyStatus',
    'Interaction',
    'QueryInteraction',
    'NavigationInteraction',
    'ErrorInteraction',
    'FeedbackInteraction',
    'UserPreference',
    'UserGoal',
    'UserFrustration',
    'UserProfile',
    'AnticipatedNeed',
    'AdaptationRecommendation',
    'infer_expertise',
    'extract_preferences',
    'infer_goals',
    'detect_frustrations',
    'profile_of',
    'needs_of',
    'priority_of',
    'refusal',
    'DEFAULT_PROFILE_THRESHOLD',
    'DEFAULT_MAX_RECOMMENDATIONS',
    'DEFAULT_PROFILE_DEPTH',
]
