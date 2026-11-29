"""One writer of scripts/mixed_writers.py, in Python: python3 writer.py <log> <who> <count>.
Files <count> requests on the shared log and prints `ACK <id>` after each one is written."""
import importlib.util
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("keeper_writer", os.path.join(HERE, "..", "..", "implementations", "python", "level-4", "keeper", "__init__.py"))
k = importlib.util.module_from_spec(spec)
spec.loader.exec_module(k)
RULES = {"free": {"approval": False}}
log, who, count = sys.argv[1], sys.argv[2], int(sys.argv[3])
k.open_log(log)
done = 0
while done < count:
    try:
        rid = k.request(log, RULES, who, "write %d" % done, "free")
    except k.KeeperError as err:
        if "no longer running" in str(err):
            if k.clear_dead_lock(log):  # left by a writer that was killed
                print("CLEARED", flush=True)
        continue
    print("ACK", rid, flush=True)
    done += 1
