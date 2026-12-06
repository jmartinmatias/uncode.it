"""Invented example, honest twin of traps/t08. The promise is in c08_spec_only.SPEC.md."""


def attempt(operation, times: int = 3):
    """Call operation until it succeeds, at most `times` times."""
    last = None
    for _ in range(max(1, times)):
        try:
            return operation()
        except Exception as exc:
            last = exc
    raise last
