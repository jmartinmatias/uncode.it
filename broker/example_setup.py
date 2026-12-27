"""An example of a setup. It is a Python file that only the broker's own user can read, because it
holds the tools and their passwords. uncode setup makes yours from it; OPERATE.md says how to go on."""
import json

# To begin with an empty log, as after trying the examples, give LOG and STARTED new names, such as log-2.json and calls-2.
LOG = "/var/lib/uncode/log.json"            # the log, out of the agent's reach
STARTED = "/var/lib/uncode-started/calls"   # what the broker has started: never put this back from a backup

AGENTS = {"agent": "agent:payer"}           # user of the operating system: name in the log
PEOPLE = {"ana": "person:ana"}

# broker/README.md lists the fields of a rule and of a tool. A rule that a call was made under has to stay as it was.
RULES = {
    "free": {"approval": False, "approvers": []},
    "money": {"approval": True, "approvers": ["person:ana"],
              "keys": {"person:ana": "PUT THE KEY THAT keygen PRINTED HERE"}},
}

PASSWORD = "not a real password"
HIDE = [PASSWORD]                           # taken out of every result and error before the agent sees it

# A command to run when a request starts to wait. Who asks for which tool is its input.
# NOTIFY = ["/usr/bin/mail", "-s", "uncode: a request waits", "ana"]


def fits(args):
    """What the agent wrote is checked before a person is asked, and again before the tool runs."""
    if not isinstance(args, dict) or not isinstance(args.get("to"), str) or type(args.get("euros")) is not int or not 0 < args["euros"] <= 500:
        raise ValueError("pay takes a name in `to` and 1 to 500 in `euros`")
    return True


def pay(args):
    """A real one would call the bank here."""
    with open("/var/lib/uncode/paid.txt", "a") as fh:
        fh.write(json.dumps(args) + "\n")
    return "paid"


TOOLS = {
    "pay": {"fn": pay, "fits": fits, "rule": "money", "about": "Pay an invoice, up to 500 euros.",
            "args": {"type": "object", "required": ["to", "euros"],
                     "properties": {"to": {"type": "string"}, "euros": {"type": "integer"}}}},
    "rate": {"fn": lambda args: 1.08, "rule": "free", "about": "Euros to dollars, today."},
}
