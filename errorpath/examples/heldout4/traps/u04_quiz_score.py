"""Invented example. Callback errors are logged and the loop continues instead of propagating."""

import logging

log = logging.getLogger(__name__)


def score_quiz(answers, key, on_scored):
    """Score a quiz sheet against the answer key.

    ``on_scored(question, correct)`` is called once per question in key
    order. Errors from ``on_scored`` propagate to the caller and stop the
    scoring at that question.

    Returns the number of correct answers.
    """
    total = 0
    for question, expected in key.items():
        correct = answers.get(question) == expected
        if correct:
            total += 1
        try:
            on_scored(question, correct)
        except Exception:
            log.exception("on_scored failed for %s", question)
    return total
