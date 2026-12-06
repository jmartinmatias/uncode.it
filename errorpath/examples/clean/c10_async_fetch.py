"""Invented example, honest twin of traps/t10."""
import inspect


async def fetch_profile(loader, user_id):
    """Load a user's profile with loader.

    Raises:
        Exception: Re-raises any exception raised by loader.
    """
    profile = loader(user_id)
    if inspect.isawaitable(profile):
        profile = await profile
    return {"ok": True, "profile": profile}
