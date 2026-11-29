#!/usr/bin/env python3
"""An agent's allowed answers that are not a well-formed list of texts are a nolo error, not a
crash (added 29 Nov 2026). A mistyped list such as ["a" "b"] raised a JSONDecodeError out of the
parser. Found by fuzzing parse_items with cut-off and mutated copies of the shipped examples.
Run: python3 parse_selftest.py (exit 0 when every check holds)."""
import importlib.util
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("nolo", os.path.join(HERE, "nolo.py"))
nolo = importlib.util.module_from_spec(spec)
spec.loader.exec_module(nolo)

LINE = 'agent pick(x) = "choose" uses lookup returns {} steps 3'
CHECKS = [('["a" "b"]', False), ('["a", ]', False), ('[1, 2]', False), ('[]', False), ('["a", "b"]', True)]
failed = 0
for answers, ok in CHECKS:
    try:
        nolo.parse_items(LINE.format(answers) + "\n", "<test>")
        got, msg = True, "parsed"
    except nolo.LunnaError as err:
        got, msg = False, str(err)
    except Exception as err:  # anything else is the crash this test is here to catch
        got, msg = None, f"{type(err).__name__}: {err}"
    good = got == ok
    failed += not good
    print(("ok  " if good else "FAIL") + f" returns {answers} -> {msg[:100]}")
print(f"parse: {len(CHECKS) - failed} of {len(CHECKS)} hold")
sys.exit(1 if failed else 0)
