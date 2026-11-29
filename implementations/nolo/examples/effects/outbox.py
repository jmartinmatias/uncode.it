#!/usr/bin/env python3
"""A stand-in for the outside world: every effect becomes one line in an outbox file.

nolo gives an effect command {"effect", "payload", "request"} as JSON on stdin and reads its result
from stdout. The request id is used as an idempotency key: a request already in the outbox is not
written again. The file is NOLO_OUTBOX, or outbox.jsonl beside the program.
  --fail    end with an error before writing anything
"""
import json
import os
import sys

call = json.load(sys.stdin)
if "--fail" in sys.argv:
    sys.exit("the mail server said no")
path = os.environ.get("NOLO_OUTBOX", "outbox.jsonl")
seen = []
if os.path.exists(path):
    with open(path, encoding="utf-8") as fh:
        seen = [json.loads(line)["request"] for line in fh if line.strip()]
if call["request"] in seen:
    print(json.dumps({"sent": True, "duplicate": True}))
    sys.exit(0)
with open(path, "a", encoding="utf-8") as fh:
    text = json.dumps(call, ensure_ascii=False, sort_keys=True)
    try:
        text.encode("utf-8")
    except UnicodeEncodeError:  # a lone surrogate has no UTF-8 form: keep it as its \\u escape
        text = json.dumps(call, ensure_ascii=True, sort_keys=True)
    fh.write(text + "\n")
print(json.dumps({"sent": True, "line": len(seen) + 1}))
