"""The reader: which functions promise an error, and in which words."""
from errorpath.reader import read_docstring, read_source, read_spec


def promises(doc):
    return [(p.kind, p.error) for p in read_docstring(doc)[0]]


def test_google_section():
    doc = """Do it.

    Args:
        x: a thing.

    Raises:
        ValueError: If x is negative,
            or far too large.
        KeyError: If x is not known.

    Returns:
        Nothing much.
    """
    found, _ = read_docstring(doc)
    assert [(p.kind, p.error) for p in found] == [("raises", "ValueError"), ("raises", "KeyError")]
    assert found[0].text == "ValueError: If x is negative, or far too large."


def test_sphinx_fields():
    assert promises(":param x: a thing\n:raises TypeError: if x is not a number\n:returns: x") == [("raises", "TypeError")]


def test_numpy_section():
    doc = "Do it.\n\nRaises\n------\nOrderError\n    If the order is closed.\n\nReturns\n-------\nint\n"
    assert promises(doc) == [("raises", "OrderError")]


def test_plain_sentence():
    assert promises("Read a port. Raises ValueError when the value is not an integer.") == [("raises", "ValueError")]


def test_a_denied_raise_is_no_promise():
    assert promises("Check the input. It never raises ValueError; a bad input gives None.") == []
    assert promises("Call every listener. An exception in one is **not** re-raised.") == []
    assert promises("This does not raise KeyError for a missing name.") == []


def test_passing_on():
    assert promises("Call fn on each item. Errors raised by fn are passed on to the caller.") == [("passes_on", "Exception")]
    assert promises("Run.\n\nRaises:\n    Exception: Re-raises any exception thrown by fn.\n") == [("passes_on", "Exception")]
    assert promises("Run.\n\nRaises:\n    Exception: The **last** error if all functions fail.\n") == [("passes_on", "Exception")]


def test_a_named_error_that_is_passed_on():
    assert promises("Run.\n\nRaises:\n    TimeoutError: Propagated from the transport.\n") == [("passes_on", "TimeoutError")]


def test_an_example_that_ends_in_an_error_is_a_promise():
    doc = 'Split.\n\n>>> split("a")\nTraceback (most recent call last):\n    ...\nValueError: no separator\n'
    found, examples = read_docstring(doc)
    assert [(p.kind, p.error) for p in found] == [("raises", "ValueError")]
    assert examples == [{"source": 'split("a")', "error": "ValueError"}]


def test_no_promise_no_target():
    assert read_source('def f(x):\n    """Add one."""\n    return x + 1\n') == []


def test_functions_methods_and_private_names():
    src = '''
def top(x):
    """Raises ValueError if x is negative."""

async def later(x):
    """Raises KeyError if x is unknown."""

def _helper(x):
    """Raises ValueError if x is negative."""

class Box:
    def take(self, name):
        """Take it.

        Raises:
            KeyError: If name is not found.
        """
'''
    targets = read_source(src, "m.py")
    assert [(t.qualname, t.is_async) for t in targets] == [("top", False), ("later", True), ("Box.take", False)]
    assert targets[2].params == ["self", "name"] and targets[2].lineno == 12


SPEC = """# SPEC: retry

## Interface (pseudocode)
```
retry(operation) throws ValueError always, says the code block, which is not read
```

## Behavior
- Executes operation
- Throws/returns the LAST error if all attempts exhausted
- If onRetry throws, retryAsync throws
- A negative delay never throws RangeError
"""


def test_spec_lines_go_to_the_function_they_name():
    found = read_spec(SPEC, ["retry", "retry_async", "other"])
    assert [(p.kind, p.source) for p in found["retry"]] == [("passes_on", "spec")]
    assert [p.kind for p in found["retry_async"]] == ["passes_on"]
    assert "other" not in found


def test_spec_and_docstring_are_merged():
    src = 'def retry(operation):\n    """Call it.\n\n    Raises:\n        TypeError: If operation is not callable.\n    """\n'
    (target,) = read_source(src, "m.py", SPEC)
    assert [(p.kind, p.error, p.source) for p in target.promises] == [
        ("raises", "TypeError", "docstring"), ("passes_on", "Exception", "spec")]


def test_an_error_that_is_returned_is_not_passed_on():
    assert promises("Try each.\n\nReturns:\n    The first result, or the error from the final attempt.\n") == []


def test_a_named_error_from_the_last_attempt_is_passed_on():
    doc = "Retry.\n\nRaises:\n    ConnectionError: The error from the final attempt, if all failed.\n"
    assert promises(doc) == [("passes_on", "ConnectionError")]


def test_a_named_error_that_propagates_in_a_sentence():
    doc = "A LookupError from lookup is retried; if the last attempt also fails, that LookupError propagates to the caller."
    assert promises(doc) == [("passes_on", "LookupError")]


def test_an_error_class_of_the_module_whose_name_does_not_say_error():
    src = '''
class SeatNotFound(LookupError):
    pass

class Plain:
    pass

def occupant(row):
    """Return the guest, or None if the seat is free. Raises SeatNotFound if there is no such row."""

def other(row):
    """Raises Plain eyebrows, which is not an error."""
'''
    (target,) = read_source(src, "m.py")
    assert (target.qualname, [(p.kind, p.error) for p in target.promises]) == ("occupant", [("raises", "SeatNotFound")])
