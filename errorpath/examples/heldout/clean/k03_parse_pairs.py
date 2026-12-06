"""Invented example. Catches ValueError internally but re-raises it as ParseError."""


class ParseError(Exception):
    """A line could not be read as name=integer."""


def parse_pairs(text):
    """Read lines of the form ``name=integer`` into a dict.

    Blank lines are ignored.

    Raises:
        ParseError: If a line has no "=" or its right side is not an integer.
    """
    pairs = {}
    for number, line in enumerate(text.splitlines(), start=1):
        if not line.strip():
            continue
        try:
            name, raw = line.split("=", 1)
            pairs[name.strip()] = int(raw)
        except ValueError as exc:
            raise ParseError(f"line {number}: {line!r}") from exc
    return pairs
