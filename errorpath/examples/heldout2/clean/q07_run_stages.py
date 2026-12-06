"""Invented example. An async pipeline uses try/finally for bookkeeping and lets stage errors propagate."""


async def run_stages(stages, value, trace=None):
    """Pass a value through a sequence of async stages.

    Each stage is awaited with the output of the previous one. If a
    ``trace`` list is given, the name of every stage that was started is
    appended to it, including a stage that fails.

    Errors raised by a stage propagate to the caller; later stages are
    not run.
    """
    for stage in stages:
        name = getattr(stage, "__name__", "stage")
        try:
            value = await stage(value)
        finally:
            if trace is not None:
                trace.append(name)
    return value
