"""Pytest configuration for Python implementations."""

import pytest
import asyncio
from typing import Generator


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
    pending = asyncio.all_tasks(loop)
    for task in pending:
        task.cancel()
    loop.run_until_complete(asyncio.gather(*pending, return_exceptions=True))
    loop.close()


@pytest.fixture(autouse=True)
def reset_asyncio_state():
    """Reset asyncio state between tests to prevent pollution."""
    yield
    # After each test, clean up
    try:
        loop = asyncio.get_running_loop()  # get_event_loop() made a new loop, never closed (until 29 Nov 2026)
        if loop.is_running():
            loop.stop()
    except RuntimeError:
        pass
