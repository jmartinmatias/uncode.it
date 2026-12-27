"""The setup for an agent that reads the mail of strangers and answers it: it may read, and nothing
goes out that ana has not signed. Copy it to /var/lib/uncode/setup.py and put in your own mail
service, your own user and your own key. catalog/use-cases.md says how to start it."""
from uncode.ready import request

SOCKET = "/run/uncode/broker.sock"
LOG = "/var/lib/uncode/log.json"
STARTED = "/var/lib/uncode-started/calls"     # never put this back from a backup

AGENTS = {"agent": "agent:desk"}              # user of the system: name in the log
PEOPLE = {"ana": "person:ana"}
RULES = {
    "read": {"approval": False},
    "send": {"approval": True, "approvers": ["person:ana"], "keys": {"person:ana": "THE KEY OF ana"},
             "stamped": True, "log": "outbox"},
}

with open("/var/lib/uncode/token") as fh:
    TOKEN = fh.read().strip()
HIDE = [TOKEN]
MAIL, SIGNED_IN = "https://api.mail.example/", {"Authorization": "Bearer " + TOKEN}

TOOLS = {
    "inbox": request("GET", MAIL + "inbox", headers=SIGNED_IN, rule="read", about="The mail that came in."),
    "send": request("POST", MAIL + "send", {"to": r"[^@\s,;]+@[^@\s,;]+", "text": r"(?s).{1,4000}"}, SIGNED_IN,
                    rule="send", about="Send a mail to one address."),
}
