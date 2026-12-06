"""Invented example. Clean, and awkward on purpose: catching fn's error is the function's job;
what it promises is about the handler. It never raises for a fn that succeeds."""


def recover(fn, handler):
    """Make a function that calls fn, and on an error calls handler with that error.

    Errors raised by handler are passed on to the caller.
    """
    def run(value):
        try:
            return fn(value)
        except Exception as exc:
            return handler(exc)
    return run
