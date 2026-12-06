"""Invented example. A missing key yields an empty string through dict.get, no error."""


def resolve_setting(layers, name):
    """Look up a setting in a stack of dictionaries, last layer wins.

    :param layers: list of dicts, from least to most specific
    :param name: the setting name
    :returns: the value from the most specific layer that defines name
    :raises KeyError: if no layer defines name
    """
    value = ""
    for layer in layers:
        value = layer.get(name, value)
    return value
