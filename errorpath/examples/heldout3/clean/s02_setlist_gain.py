"""Invented example. An inner ValueError is caught to try a second number format; bad input still raises."""


def parse_gain(line):
    """Read a "title = gain" line from a set list.

    The gain may be an integer or a decimal, with an optional "dB"
    suffix. Raises ValueError if the line has no "=" or the gain is
    not a number.
    """
    title, sep, raw = line.partition("=")
    if not sep:
        raise ValueError(f"no '=' in {line!r}")
    raw = raw.strip().removesuffix("dB").strip()
    try:
        gain = int(raw)
    except ValueError:
        # not a whole number, so fall through to the decimal form;
        # float() raises ValueError itself when that fails too
        gain = float(raw)
    return title.strip(), gain
