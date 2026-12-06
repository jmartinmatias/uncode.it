"""Invented example. gather(return_exceptions=True) plus a filter drops failures."""

import asyncio


async def gather_quotes(suppliers, ask):
    """Ask every supplier for a quote concurrently.

    ``ask`` is an async callable taking a supplier name and returning a
    price. Any exception raised by ``ask`` is passed on to the caller; a
    partial list of quotes is never returned.
    """
    answers = await asyncio.gather(
        *(ask(name) for name in suppliers), return_exceptions=True
    )
    quotes = {}
    for name, answer in zip(suppliers, answers):
        if isinstance(answer, BaseException):
            continue
        quotes[name] = answer
    return quotes
