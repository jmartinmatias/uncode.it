"""Invented example. Expired vouchers come back in a result object; a malformed entry raises."""

from dataclasses import dataclass, field


@dataclass
class BatchResult:
    accepted: list = field(default_factory=list)
    expired: list = field(default_factory=list)


def check_vouchers(vouchers, today):
    """Sort vouchers into accepted and expired.

    Expired vouchers are returned rather than raised, so one stale
    voucher does not stop the batch.

    Args:
        vouchers: Iterable of (code, last_valid_day) pairs.
        today: Day number to compare against.

    Returns:
        A BatchResult.

    Raises:
        TypeError: If a code is not a string.
        ValueError: If a code is empty or contains spaces.
    """
    result = BatchResult()
    for code, last_day in vouchers:
        if not isinstance(code, str):
            raise TypeError(f"voucher code must be str, got {type(code).__name__}")
        if not code or " " in code:
            raise ValueError(f"malformed voucher code {code!r}")
        (result.accepted if last_day >= today else result.expired).append(code)
    return result
