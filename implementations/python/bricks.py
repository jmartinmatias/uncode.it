"""Load a Python brick from your own code:  from bricks import brick;  keeper = brick(4, "keeper")

Put this folder (implementations/python) on sys.path, never a level folder. The level folders
hold bricks named `queue`, `select` and `signature`; with level-3 on the path, `import queue`
gives the brick instead of the standard library's, and thread pools and `asyncio.to_thread` stop
working. So each brick is loaded from its file under a private name, as the bricks' own tests do.

A brick is the `__init__.py` of `level-<n>/<name>/`. `brick(3, "state-machine")` works: the
dash is kept in the folder and dropped from the module's name.
"""
import importlib.util
import os
import sys
import threading

HERE = os.path.dirname(os.path.abspath(__file__))
_LOADING = threading.RLock()  # re-entrant: loading one brick may load another


def brick(level: int, name: str):
    """The module of one brick, loaded once. Raises LookupError when there is no such brick."""
    key = "uncode_l%d_%s" % (level, name.replace("-", "_"))
    # One loader at a time: a second thread asking for a brick that is still loading must wait
    # for the whole module, not get half of it.
    with _LOADING:
        if key not in sys.modules:
            path = os.path.join(HERE, "level-%d" % level, name, "__init__.py")
            if not os.path.isfile(path):
                raise LookupError("bricks: no Python brick %r at level %d" % (name, level))
            spec = importlib.util.spec_from_file_location(key, path)
            module = importlib.util.module_from_spec(spec)
            sys.modules[key] = module
            try:
                spec.loader.exec_module(module)
            except BaseException:
                del sys.modules[key]
                raise
        return sys.modules[key]
