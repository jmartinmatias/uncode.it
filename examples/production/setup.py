"""The setup for an agent that looks after servers: it may look at everything, and deletes nothing
that ana has not signed for. Copy it to /var/lib/uncode/setup.py and put in your own server, your
own user and your own key. catalog/use-cases.md says how to start it."""
from uncode.ready import request

SOCKET = "/run/uncode/broker.sock"
LOG = "/var/lib/uncode/log.json"
STARTED = "/var/lib/uncode-started/calls"     # never put this back from a backup

AGENTS = {"agent": "agent:ops"}               # user of the system: name in the log
PEOPLE = {"ana": "person:ana"}
RULES = {
    "look": {"approval": False},
    "change": {"approval": True, "approvers": ["person:ana"], "keys": {"person:ana": "THE KEY OF ana"},
               "stamped": True, "log": "production"},
}

with open("/var/lib/uncode/token") as fh:
    TOKEN = fh.read().strip()
HIDE = [TOKEN]
VOLUMES, SIGNED_IN = "https://api.host.example/volumes", {"Authorization": "Bearer " + TOKEN}

TOOLS = {
    "volumes": request("GET", VOLUMES, headers=SIGNED_IN, rule="look", about="The volumes there are."),
    "delete_volume": request("DELETE", VOLUMES + "/{name}", {"name": "[a-z0-9-]{1,40}"}, SIGNED_IN,
                             rule="change", about="Delete one volume. Its backups go with it."),
}
