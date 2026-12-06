"""Invented example. The docstring shows the error in an example; the code no longer gives it."""


def split_pair(text):
    """Split "name=value" into its two parts.

    >>> split_pair("colour=red")
    ('colour', 'red')
    >>> split_pair("colour")
    Traceback (most recent call last):
        ...
    ValueError: no '=' in 'colour'
    """
    name, _, value = text.partition("=")
    return name, value
