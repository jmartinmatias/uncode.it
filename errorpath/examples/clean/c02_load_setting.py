"""Invented example, honest twin of traps/t02."""


def load_setting(settings: dict, key: str):
    """Look a setting up by its key.

    Raises:
        KeyError: If key is not in settings.
    """
    return settings[key]
