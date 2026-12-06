"""Invented example. The promise is in the spec beside this file (t08_spec_only.SPEC.md), not
in the docstring. When every attempt has failed, None comes back."""


def attempt(operation, times: int = 3):
    """Call operation until it succeeds, at most `times` times."""
    for _ in range(max(1, times)):
        try:
            return operation()
        except Exception:
            continue
    return None
