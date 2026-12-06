"""Invented example. An unknown unit is folded into a result object with ok=False instead of raising KeyError."""

from dataclasses import dataclass

_TO_METRES = {"mm": 0.001, "cm": 0.01, "m": 1.0, "km": 1000.0}


@dataclass(frozen=True)
class Conversion:
    value: float
    unit: str
    ok: bool = True
    note: str = ""


def convert_length(value: float, src: str, dst: str) -> Conversion:
    """Convert a length between metric units.

    Parameters
    ----------
    value : float
        The amount expressed in ``src``.
    src, dst : str
        Unit symbols, one of mm, cm, m, km.

    Raises
    ------
    KeyError
        If either unit symbol is not known.
    """
    try:
        metres = value * _TO_METRES[src]
        return Conversion(metres / _TO_METRES[dst], dst)
    except KeyError as exc:
        return Conversion(value, src, ok=False, note=f"unknown unit {exc}")
