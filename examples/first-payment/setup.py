"""The setup for an agent that pays: every payment needs a yes of two people, ana and ben. Copy it to
/var/lib/uncode/setup.py and put in your own bank, your own users and your own keys.
catalog/use-cases.md says how to start it."""
from uncode.ready import request

SOCKET = "/run/uncode/broker.sock"
LOG = "/var/lib/uncode/log.json"
STARTED = "/var/lib/uncode-started/calls"     # never put this back from a backup

AGENTS = {"agent": "agent:payer"}             # user of the system: name in the log
PEOPLE = {"ana": "person:ana", "ben": "person:ben"}
RULES = {
    "money": {"approval": True, "approvers": ["person:ana", "person:ben"], "needs": 2,
              "keys": {"person:ana": "THE KEY OF ana", "person:ben": "THE KEY OF ben"}, "stamped": True, "log": "payments"},
}

with open("/var/lib/uncode/token") as fh:
    TOKEN = fh.read().strip()
HIDE = [TOKEN]

TOOLS = {
    "pay": request("POST", "https://api.bank.example/payments", {"to": "[a-z0-9-]{1,40}", "euros": range(1, 501), "invoice": "[0-9]{1,12}"},
                   {"Authorization": "Bearer " + TOKEN}, rule="money", about="Pay an invoice, up to 500 euros."),
}
