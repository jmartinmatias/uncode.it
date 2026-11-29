"""Pytest configuration for Python Level 2 implementations."""

import pytest
import sys
from typing import Generator
import asyncio

# Skip modules that require Python 3.10+ on older interpreters
if sys.version_info < (3, 10):
    collect_ignore_glob = ["list/*"]


def pytest_collect_file(parent, file_path):
    """Before collecting each test file, ensure its directory is first on
    sys.path and clear any cached __init__ module so that
    ``from __init__ import X`` resolves to the __init__.py in the same
    directory as the test file, not a previously-cached one."""
    if file_path.name.startswith("test_") and file_path.suffix == ".py":
        test_dir = str(file_path.parent)
        # Put this test's directory at the front of sys.path
        if test_dir in sys.path:
            sys.path.remove(test_dir)
        sys.path.insert(0, test_dir)
        # Evict any cached __init__ module so the next import picks up
        # the correct __init__.py from this subdirectory
        if "__init__" in sys.modules:
            del sys.modules["__init__"]


@pytest.fixture(scope="function")
def event_loop() -> Generator:
    """Create an instance of the default event loop for each test case.

    This fixture ensures that each async test gets its own fresh event loop,
    preventing issues with event loop conflicts and proper cleanup.
    """
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    yield loop
    # Clean up any pending tasks
    try:
        pending = asyncio.all_tasks(loop)
        for task in pending:
            task.cancel()
        loop.run_until_complete(asyncio.gather(*pending, return_exceptions=True))
    except Exception:
        pass
    finally:
        loop.close()


@pytest.fixture(autouse=True)
def reset_asyncio_state():
    """Reset asyncio state between tests to prevent pollution."""
    yield
    # After each test, ensure loop is reset
    try:
        loop = asyncio.get_running_loop()  # get_event_loop() made a new loop, never closed (until 29 Nov 2026)
        if loop and not loop.is_closed():
            loop.stop()
    except Exception:
        pass
