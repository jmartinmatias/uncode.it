#!/usr/bin/env python3
"""Check a gate log again, with the Python bricks. One line of JSON out. See verify/README.md."""
import importlib.util
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def brick(level, name):
    path = os.path.join(ROOT, "implementations", "python", f"level-{level}", name, "__init__.py")
    spec = importlib.util.spec_from_file_location(f"uncode_verify_{name}", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def main(argv):
    if len(argv) != 2:
        print("usage: verify.py <log.json> <rules.json>")
        return 2
    out = {"checker": "python", "ok": False, "records": 0, "head": "", "reason": ""}
    try:
        with open(argv[1], encoding="utf-8") as fh:
            rules = json.load(fh)
        with open(argv[0], encoding="utf-8") as fh:
            stored = json.load(fh)
        out["records"], out["head"] = len(stored.get("log", [])), str(stored.get("head", ""))
        verdict = brick(4, "keeper").audit(argv[0], rules)
        out["ok"], out["reason"] = bool(verdict["ok"]), verdict["reason"]
        if not verdict["ok"]:
            out["at"] = verdict["at"]
    except Exception as err:  # noqa: BLE001 - any failure to read or check is a refusal
        out["reason"] = f"could not check: {err}"
    print(json.dumps(out, sort_keys=True))
    return 0 if out["ok"] else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
