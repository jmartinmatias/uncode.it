"""Pytest configuration for Python Level 1 implementations."""

import pytest
import sys
import os
from typing import Generator
import asyncio


# Ensure parent directory is in path for imports
sys.path.insert(0, os.path.dirname(__file__))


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
        loop = asyncio.get_event_loop()
        if loop and not loop.is_closed():
            loop.stop()
    except Exception:
        pass
