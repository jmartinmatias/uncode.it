"""Invented example. An async runner notes which stage failed and then re-raises the stage's own error."""


class StageRunner:
    """Runs named async stages one after another."""

    def __init__(self):
        self.completed = []
        self.failed_stage = None

    async def run(self, stages, payload):
        """Pass ``payload`` through each ``(name, stage)`` pair in order.

        Each stage is an async callable taking and returning the payload.
        Errors from a stage propagate to the caller unchanged; the name of
        the failing stage is left in ``failed_stage`` and later stages are
        not run.
        """
        self.failed_stage = None
        for name, stage in stages:
            try:
                payload = await stage(payload)
            except Exception:
                self.failed_stage = name
                raise
            self.completed.append(name)
        return payload
