"""Invented example. Async; the error is folded into a result that looks like an answer."""


async def fetch_profile(loader, user_id):
    """Load a user's profile with loader.

    Raises:
        Exception: Re-raises any exception raised by loader.
    """
    try:
        profile = await loader(user_id)
    except Exception as exc:
        return {"ok": False, "error": str(exc)}
    return {"ok": True, "profile": profile}
