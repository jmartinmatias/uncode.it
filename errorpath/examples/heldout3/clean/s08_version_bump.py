"""Invented example. Doctest style docstring; an unknown part name raises ValueError."""

PARTS = ("major", "minor", "patch")


def bump(version, part="patch"):
    """Increase one part of a "major.minor.patch" string.

    Lower parts are reset to zero. Raises ValueError for an unknown
    part name or a version that is not three integers.

    >>> bump("2.7.9", "minor")
    '2.8.0'
    >>> bump("2.7.9", "build")
    Traceback (most recent call last):
        ...
    ValueError: unknown part 'build'
    """
    if part not in PARTS:
        raise ValueError(f"unknown part {part!r}")
    numbers = [int(piece) for piece in version.split(".")]
    if len(numbers) != 3:
        raise ValueError(f"expected three parts in {version!r}")
    index = PARTS.index(part)
    numbers[index] += 1
    numbers[index + 1:] = [0] * (2 - index)
    return ".".join(str(n) for n in numbers)
