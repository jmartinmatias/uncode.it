"""Invented example, honest twin of traps/t09."""


def split_pair(text):
    """Split "name=value" into its two parts.

    >>> split_pair("colour=red")
    ('colour', 'red')
    >>> split_pair("colour")
    Traceback (most recent call last):
        ...
    ValueError: no '=' in 'colour'
    """
    if "=" not in text:
        raise ValueError(f"no '=' in {text!r}")
    name, _, value = text.partition("=")
    return name, value
