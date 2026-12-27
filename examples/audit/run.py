"""A log for someone who does not trust you.
Case 4 of catalog/use-cases.md, which says how to run it.

It needs the package, and neither root nor a broker: it uses the library in one program.
"""
import atexit
import json
import os
import shutil
import signal
import subprocess
import sys
import tempfile

try:
    from uncode import chain, keeper
    from uncode.toolbox import toolbox
except ImportError:
    sys.exit("install the package first: catalog/use-cases.md begins with how")

for by in (signal.SIGTERM, signal.SIGHUP):  # the same way out as Ctrl-C
    signal.signal(by, lambda *_: sys.exit("stopped"))
os.chdir(tempfile.mkdtemp(prefix="uncode-example-"))
atexit.register(shutil.rmtree, os.getcwd(), True)


def check(log, *more, says):
    print(f"auditor$ uncode verify {' '.join((log, 'rules.json', *more))}")
    told = subprocess.run([sys.executable, "-m", "uncode", "verify", log, "rules.json", *more], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True).stdout
    print("    " + told.strip().replace("\n", "\n    "))
    if says not in told:
        sys.exit(f"STOPPED: this should have said {says!r}")


print("WITHOUT UNCODE. A log is a file of lines, and whoever has the file writes the past.")
with open("plain.log", "w") as fh:
    fh.write("10:02 agent pays 80 euros to acme, approved by ana\n10:07 agent pays 450 euros to acme, approved by ana\n")
with open("plain.log") as fh:
    changed = fh.read().replace("450", "45")
print("    " + changed.strip().replace("\n", "\n    ") + "\nThe second payment was 450 euros. Nothing in the file says so.")

print("\nWITH UNCODE. The same two payments. Ana signs each with a key that only she has.")
rules = {"money": {"approval": True, "approvers": ["person:ana"], "keys": {"person:ana": keeper.keygen("ana.key")}, "stamped": True, "log": "payments"}}
with open("rules.json", "w") as fh:
    json.dump(rules, fh)
keeper.open_log("log.json")
box = toolbox("log.json", rules, "agent:payer", {"pay": {"fn": lambda args: "paid", "rule": "money"}})
for key, euros in (("invoice-1", 80), ("invoice-2", 450)):
    asked = box.call("pay", {"to": "acme", "euros": euros}, key)
    keeper.answer("log.json", rules, "approve", asked["id"], "person:ana", keeper.read_key("ana.key"))
    print(f"    {key}: {box.call('pay', {'to': 'acme', 'euros': euros}, key)['status']}")
with open("log.json") as fh:
    text = fh.read()
head = json.loads(text)["head"]
print(f"The auditor has the rules with ana's public key from ana, and gets the last stamp on the day itself: {head[:16]}...")
check("log.json", "--head", head, says="ok: 8 records")

print("\nSomeone changes the amount.")
with open("changed.json", "w") as fh:
    fh.write(text.replace('"euros": 450', '"euros": 45'))
check("changed.json", says="refused: broken link")

print("\nThe same with every stamp computed again. Ana's signature is still for 450 euros.")
log, stamps = chain.empty(), {}
for link in keeper.load("log.json"):
    entry = json.dumps(link["entry"]).replace('"euros": 450', '"euros": 45')
    for old, new in stamps.items():
        entry = entry.replace(old, new)
    log = chain.append(log, json.loads(entry))
    stamps[link["seal"]] = log[-1]["seal"]
keeper.save("rebuilt.json", log)
check("rebuilt.json", says="refused: bad signature")

print("\nThe second payment is cut off. What is left is a good log, only shorter: the stamp that was kept tells.")
keeper.save("cut.json", keeper.load("log.json")[:4])
check("cut.json", says="ok: 4 records")
check("cut.json", "--head", head, says="refused")
