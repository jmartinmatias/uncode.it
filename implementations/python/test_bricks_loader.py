"""The loader an outside program uses: it must not get in the way of the standard library."""
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def _run(code):
    return subprocess.run([sys.executable, "-B", "-c", code], capture_output=True, text=True, cwd="/",
                          env={**os.environ, "UNCODE_PY": HERE})


def test_loading_the_queue_brick_leaves_the_standard_queue_alone():
    p = _run("""
import os, sys
sys.path.insert(0, os.environ["UNCODE_PY"])
from bricks import brick
q = brick(3, "queue"); w = brick(3, "worker"); k = brick(4, "keeper"); m = brick(3, "state-machine")
assert brick(3, "queue") is q
import queue
assert hasattr(queue, "SimpleQueue")
from concurrent.futures import ThreadPoolExecutor
with ThreadPoolExecutor(2) as ex:
    assert ex.submit(lambda: 1).result() == 1
try:
    brick(3, "no-such-brick")
except LookupError:
    print("ok")
""")
    assert p.stdout.strip() == "ok", p.stderr


def test_a_level_folder_on_the_path_is_the_trap_the_loader_avoids():
    # Recorded so that the warning in bricks.py stays true: this is what goes wrong without it.
    p = _run("""
import os, sys
sys.path.insert(0, os.path.join(os.environ["UNCODE_PY"], "level-3"))
import queue
print(hasattr(queue, "SimpleQueue"))
""")
    assert p.stdout.strip() == "False", p.stdout + p.stderr


def test_many_threads_asking_for_a_brick_at_once_all_get_the_whole_module():
    # Found in review: without a lock a second thread could get a module that was still loading.
    p = _run("""
import os, sys, threading
sys.path.insert(0, os.environ["UNCODE_PY"])
from bricks import brick
got, errors = [], []
start = threading.Barrier(8)
def ask():
    try:
        start.wait()
        got.append(brick(3, "worker").worker)
    except Exception as e:
        errors.append(repr(e))
threads = [threading.Thread(target=ask) for _ in range(8)]
[t.start() for t in threads]; [t.join() for t in threads]
assert not errors, errors
assert len(got) == 8 and len(set(map(id, got))) == 1
print("ok")
""")
    assert p.stdout.strip() == "ok", p.stderr
