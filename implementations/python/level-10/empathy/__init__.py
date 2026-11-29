"""
empathy -- Level 10 Primitive

User modeling engine. Builds and maintains models of user intent,
expertise, preferences, and emotional state. Enables the system to
adapt its behaviour to the needs and context of each user.

Composes from L10: mirror (self-awareness of interaction quality)
Composes from L4: event-bus (empathy events)
"""

from __future__ import annotations

import logging
import time
from dataclasses import dataclass
from enum import Enum
from typing import Any, Callable, Dict, List, Optional, Tuple


# -- Types -------------------------------------------------------------------

class ExpertiseLevel(Enum):
    """Estimated expertise level of a user."""
    NOVICE = 'novice'
    BEGINNER = 'beginner'
    INTERMEDIATE = 'intermediate'
    ADVANCED = 'advanced'
    EXPERT = 'expert'


class Sentiment(Enum):
    """Detected user sentiment."""
    FRUSTRATED = 'frustrated'
    CONFUSED = 'confused'
    NEUTRAL = 'neutral'
    SATISFIED = 'satisfied'
    DELIGHTED = 'delighted'


class IntentKind(Enum):
    """Classification of user intent."""
    EXPLORE = 'explore'
    CREATE = 'create'
    DEBUG = 'debug'
    LEARN = 'learn'
    OPTIMIZE = 'optimize'
    UNKNOWN = 'unknown'


class AdaptationKind(Enum):
    """Kind of behavioural adaptation."""
    VERBOSITY = 'verbosity'
    DETAIL_LEVEL = 'detail_level'
    PACING = 'pacing'
    TONE = 'tone'
    PROACTIVITY = 'proactivity'


@dataclass(frozen=True, slots=True)
class UserSignal:
    """An observed signal from user behaviour."""
    kind: str
    value: str
    confidence: float = 1.0
    timestamp: float = 0.0


@dataclass(frozen=True, slots=True)
class Intent:
    """A modeled user intent."""
    kind: IntentKind
    description: str
    confidence: float = 1.0
    context: str = ''


@dataclass(frozen=True, slots=True)
class Preference:
    """A learned user preference."""
    key: str
    value: str
    strength: float = 1.0


@dataclass(frozen=True, slots=True)
class Adaptation:
    """A behavioural adaptation based on user model."""
    kind: AdaptationKind
    value: str
    reason: str
    confidence: float = 1.0


@dataclass(frozen=True, slots=True)
class UserModel:
    """Immutable snapshot of the current user model."""
    user_id: str
    expertise: ExpertiseLevel
    sentiment: Sentiment
    intents: Tuple[Intent, ...]
    preferences: Tuple[Preference, ...]
    adaptations: Tuple[Adaptation, ...]
    interaction_count: int = 0


@dataclass
class EmpathyConfig:
    """Configuration for the empathy engine."""
    default_expertise: ExpertiseLevel = ExpertiseLevel.INTERMEDIATE
    default_sentiment: Sentiment = Sentiment.NEUTRAL
    signal_window: int = 50
    adaptation_threshold: float = 0.5


@dataclass
class EmpathyStatus:
    """Current status of the empathy engine."""
    user_id: str = ''
    signals_received: int = 0
    intents_inferred: int = 0
    preferences_learned: int = 0
    adaptations_active: int = 0


# -- Helpers -----------------------------------------------------------------

_EXPERTISE_ORDER = [
    ExpertiseLevel.NOVICE,
    ExpertiseLevel.BEGINNER,
    ExpertiseLevel.INTERMEDIATE,
    ExpertiseLevel.ADVANCED,
    ExpertiseLevel.EXPERT,
]

_SENTIMENT_ORDER = [
    Sentiment.FRUSTRATED,
    Sentiment.CONFUSED,
    Sentiment.NEUTRAL,
    Sentiment.SATISFIED,
    Sentiment.DELIGHTED,
]


def _classify_expertise(score: float) -> ExpertiseLevel:
    """Classify a 0-1 score into an expertise level."""
    idx = int(score * (len(_EXPERTISE_ORDER) - 1))
    idx = max(0, min(idx, len(_EXPERTISE_ORDER) - 1))
    return _EXPERTISE_ORDER[idx]


def _classify_sentiment(score: float) -> Sentiment:
    """Classify a 0-1 score into a sentiment."""
    idx = int(score * (len(_SENTIMENT_ORDER) - 1))
    idx = max(0, min(idx, len(_SENTIMENT_ORDER) - 1))
    return _SENTIMENT_ORDER[idx]


# -- Empathy -----------------------------------------------------------------

class Empathy:
    """Level 10 user modeling engine.

    Builds and maintains a model of user intent, expertise, preferences,
    and emotional state. Ingests signals from user interactions and
    produces behavioural adaptations.

    Usage::

        emp = Empathy('user-42')
        emp.observe(UserSignal('action', 'rapid-undo'))
        emp.infer_intent(IntentKind.DEBUG, 'User is debugging')
        emp.learn_preference(Preference('verbosity', 'low'))
        model = emp.model()
    """

    __slots__ = (
        '_config', '_user_id', '_signals', '_expertise', '_sentiment',
        '_intents', '_preferences', '_adaptations', '_handlers',
        '_interaction_count',
    )

    def __init__(
        self,
        user_id: str,
        config: Optional[EmpathyConfig] = None,
    ) -> None:
        if not user_id or not user_id.strip():
            raise ValueError('User ID must not be empty')

        self._config: EmpathyConfig = config or EmpathyConfig()
        self._user_id: str = user_id
        self._signals: List[UserSignal] = []
        self._expertise: ExpertiseLevel = self._config.default_expertise
        self._sentiment: Sentiment = self._config.default_sentiment
        self._intents: List[Intent] = []
        self._preferences: Dict[str, Preference] = {}
        self._adaptations: Dict[AdaptationKind, Adaptation] = {}
        self._handlers: Dict[str, List[Callable[..., Any]]] = {}
        self._interaction_count: int = 0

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

    # -- Signal ingestion ----------------------------------------------------

    def observe(self, signal: UserSignal) -> UserSignal:
        """Observe a user signal and update the model.

        Args:
            signal: The observed signal.

        Returns:
            The recorded signal.

        Raises:
            ValueError: If signal kind is empty.
        """
        if not signal.kind or not signal.kind.strip():
            raise ValueError('Signal kind must not be empty')

        stamped = UserSignal(
            kind=signal.kind,
            value=signal.value,
            confidence=signal.confidence,
            timestamp=signal.timestamp or time.monotonic(),
        )
        self._signals.append(stamped)
        self._interaction_count += 1

        if len(self._signals) > self._config.signal_window:
            self._signals = self._signals[-self._config.signal_window:]

        self._emit('signal:observed', {
            'kind': signal.kind,
            'value': signal.value,
        })

        # Auto-detect sentiment from known signal kinds
        self._auto_detect_sentiment(signal)

        return stamped

    def _auto_detect_sentiment(self, signal: UserSignal) -> None:
        """Heuristic sentiment detection from signals."""
        frustration_signals = {'error', 'retry', 'rapid-undo', 'cancel'}
        delight_signals = {'complete', 'share', 'bookmark', 'star'}

        if signal.value in frustration_signals:
            self.update_sentiment(Sentiment.FRUSTRATED)
        elif signal.value in delight_signals:
            self.update_sentiment(Sentiment.SATISFIED)

    # -- Expertise -----------------------------------------------------------

    def update_expertise(self, level: ExpertiseLevel) -> ExpertiseLevel:
        """Update the estimated user expertise level.

        Args:
            level: New expertise level.

        Returns:
            The updated level.
        """
        old = self._expertise
        self._expertise = level
        self._emit('expertise:updated', {
            'old': old.value,
            'new': level.value,
        })
        return level

    def estimate_expertise(self, score: float) -> ExpertiseLevel:
        """Estimate expertise from a numeric score (0-1).

        Args:
            score: Expertise score from 0.0 (novice) to 1.0 (expert).

        Returns:
            The classified expertise level.
        """
        level = _classify_expertise(max(0.0, min(1.0, score)))
        return self.update_expertise(level)

    # -- Sentiment -----------------------------------------------------------

    def update_sentiment(self, sentiment: Sentiment) -> Sentiment:
        """Update the detected user sentiment.

        Args:
            sentiment: New sentiment.

        Returns:
            The updated sentiment.
        """
        old = self._sentiment
        self._sentiment = sentiment
        self._emit('sentiment:updated', {
            'old': old.value,
            'new': sentiment.value,
        })
        return sentiment

    def estimate_sentiment(self, score: float) -> Sentiment:
        """Estimate sentiment from a numeric score (0-1).

        Args:
            score: Sentiment score from 0.0 (frustrated) to 1.0 (delighted).

        Returns:
            The classified sentiment.
        """
        s = _classify_sentiment(max(0.0, min(1.0, score)))
        return self.update_sentiment(s)

    # -- Intent inference ----------------------------------------------------

    def infer_intent(
        self,
        kind: IntentKind,
        description: str,
        confidence: float = 1.0,
        context: str = '',
    ) -> Intent:
        """Record an inferred user intent.

        Args:
            kind: The intent kind.
            description: Human-readable description.
            confidence: Confidence in the inference.
            context: Additional context.

        Returns:
            The recorded intent.

        Raises:
            ValueError: If description is empty.
        """
        if not description or not description.strip():
            raise ValueError('Intent description must not be empty')

        intent = Intent(
            kind=kind,
            description=description,
            confidence=max(0.0, min(1.0, confidence)),
            context=context,
        )
        self._intents.append(intent)
        self._emit('intent:inferred', {
            'kind': kind.value,
            'description': description,
            'confidence': intent.confidence,
        })
        return intent

    def primary_intent(self) -> Optional[Intent]:
        """Return the most recent high-confidence intent, if any.

        Returns:
            The primary intent, or None.
        """
        for intent in reversed(self._intents):
            if intent.confidence >= self._config.adaptation_threshold:
                return intent
        return None

    # -- Preference learning -------------------------------------------------

    def learn_preference(self, preference: Preference) -> Preference:
        """Record a learned user preference.

        Args:
            preference: The preference to record.

        Returns:
            The recorded preference.

        Raises:
            ValueError: If preference key is empty.
        """
        if not preference.key or not preference.key.strip():
            raise ValueError('Preference key must not be empty')

        self._preferences[preference.key] = preference
        self._emit('preference:learned', {
            'key': preference.key,
            'value': preference.value,
        })
        return preference

    def remove_preference(self, key: str) -> Preference:
        """Remove a learned preference.

        Args:
            key: Preference key.

        Returns:
            The removed preference.

        Raises:
            KeyError: If not found.
        """
        if key not in self._preferences:
            raise KeyError(f'Preference {key!r} not found')
        pref = self._preferences.pop(key)
        self._emit('preference:removed', {'key': key})
        return pref

    def get_preference(self, key: str) -> Optional[Preference]:
        """Get a preference by key, or None if not found.

        Args:
            key: Preference key.

        Returns:
            The preference, or None.
        """
        return self._preferences.get(key)

    # -- Adaptation ----------------------------------------------------------

    def adapt(
        self,
        kind: AdaptationKind,
        value: str,
        reason: str,
        confidence: float = 1.0,
    ) -> Adaptation:
        """Register a behavioural adaptation.

        Args:
            kind: The kind of adaptation.
            value: The adaptation value.
            reason: Why this adaptation was chosen.
            confidence: Confidence in the adaptation.

        Returns:
            The registered adaptation.

        Raises:
            ValueError: If reason is empty.
        """
        if not reason or not reason.strip():
            raise ValueError('Adaptation reason must not be empty')

        adaptation = Adaptation(
            kind=kind,
            value=value,
            reason=reason,
            confidence=max(0.0, min(1.0, confidence)),
        )
        self._adaptations[kind] = adaptation
        self._emit('adaptation:applied', {
            'kind': kind.value,
            'value': value,
        })
        return adaptation

    def remove_adaptation(self, kind: AdaptationKind) -> Adaptation:
        """Remove an active adaptation.

        Args:
            kind: The adaptation kind to remove.

        Returns:
            The removed adaptation.

        Raises:
            KeyError: If not found.
        """
        if kind not in self._adaptations:
            raise KeyError(f'Adaptation {kind.value!r} not active')
        adap = self._adaptations.pop(kind)
        self._emit('adaptation:removed', {'kind': kind.value})
        return adap

    def suggest_adaptations(self) -> List[Adaptation]:
        """Suggest adaptations based on current user model.

        Returns:
            List of suggested adaptations.
        """
        suggestions: List[Adaptation] = []

        # Adapt verbosity based on expertise
        if self._expertise in (ExpertiseLevel.NOVICE, ExpertiseLevel.BEGINNER):
            suggestions.append(Adaptation(
                kind=AdaptationKind.VERBOSITY,
                value='high',
                reason=f'User expertise is {self._expertise.value}',
            ))
        elif self._expertise in (ExpertiseLevel.ADVANCED, ExpertiseLevel.EXPERT):
            suggestions.append(Adaptation(
                kind=AdaptationKind.VERBOSITY,
                value='low',
                reason=f'User expertise is {self._expertise.value}',
            ))

        # Adapt pacing based on sentiment
        if self._sentiment == Sentiment.FRUSTRATED:
            suggestions.append(Adaptation(
                kind=AdaptationKind.PACING,
                value='slower',
                reason='User appears frustrated',
            ))
            suggestions.append(Adaptation(
                kind=AdaptationKind.TONE,
                value='supportive',
                reason='User appears frustrated',
            ))
        elif self._sentiment == Sentiment.CONFUSED:
            suggestions.append(Adaptation(
                kind=AdaptationKind.DETAIL_LEVEL,
                value='high',
                reason='User appears confused',
            ))

        self._emit('adaptations:suggested', {
            'count': len(suggestions),
        })
        return suggestions

    # -- Model snapshot ------------------------------------------------------

    def model(self) -> UserModel:
        """Build an immutable snapshot of the current user model.

        Returns:
            The user model snapshot.
        """
        return UserModel(
            user_id=self._user_id,
            expertise=self._expertise,
            sentiment=self._sentiment,
            intents=tuple(self._intents),
            preferences=tuple(self._preferences.values()),
            adaptations=tuple(self._adaptations.values()),
            interaction_count=self._interaction_count,
        )

    # -- Queries -------------------------------------------------------------

    def signals(self, kind: Optional[str] = None) -> List[UserSignal]:
        """Return observed signals, optionally filtered by kind.

        Args:
            kind: Filter by signal kind.

        Returns:
            List of matching signals.
        """
        if kind is None:
            return list(self._signals)
        return [s for s in self._signals if s.kind == kind]

    def intents(self, kind: Optional[IntentKind] = None) -> List[Intent]:
        """Return inferred intents, optionally filtered by kind.

        Args:
            kind: Filter by intent kind.

        Returns:
            List of matching intents.
        """
        if kind is None:
            return list(self._intents)
        return [i for i in self._intents if i.kind == kind]

    def preferences(self) -> List[Preference]:
        """Return all learned preferences."""
        return list(self._preferences.values())

    def adaptations(self) -> List[Adaptation]:
        """Return all active adaptations."""
        return list(self._adaptations.values())

    def status(self) -> EmpathyStatus:
        """Return current empathy engine status."""
        return EmpathyStatus(
            user_id=self._user_id,
            signals_received=len(self._signals),
            intents_inferred=len(self._intents),
            preferences_learned=len(self._preferences),
            adaptations_active=len(self._adaptations),
        )

    # -- Events --------------------------------------------------------------

    def on(self, event: str, fn: Callable[..., Any]) -> Callable[[], None]:
        """Subscribe to an empathy event.

        Args:
            event: Event name (e.g. 'signal:observed', 'intent:inferred').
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

def empathy(
    user_id: str,
    config: Optional[EmpathyConfig] = None,
) -> Empathy:
    """Create an empathy instance."""
    return Empathy(user_id, config)


__all__ = [
    'empathy',
    'Empathy',
    'EmpathyConfig',
    'EmpathyStatus',
    'UserSignal',
    'Intent',
    'IntentKind',
    'Preference',
    'Adaptation',
    'AdaptationKind',
    'ExpertiseLevel',
    'Sentiment',
    'UserModel',
]
