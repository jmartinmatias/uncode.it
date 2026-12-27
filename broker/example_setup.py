"""What your agent can ask for, and who says yes. The broker reads this file when it starts. To change it:

  sudo nano /var/lib/uncode/setup.py
  sudo uncode restart        (it checks the file first; when something is wrong it says what, and the old broker goes on)

Only root and the broker's own user can read it. Keep passwords out of it all the same: `sudo uncode secret NAME`.
More tools, ready to copy: /opt/uncode/broker/CASES.md. Changing a rule, backup, an older log: /opt/uncode/broker/UPKEEP.md.
"""

AGENTS = {"ana": "agent:ana"}                   # who may ask: a user of this machine, and its name in the log
PEOPLE = {"root": "person:ana"}                 # who may say yes; root here means: with sudo and your password
KEY = "PUT THE KEY THAT uncode key PRINTS HERE"  # the public half of that person's key

# A rule that was used stays as it is. For a change, add one under a new name and give the tool that one.
RULES = {
    "free": {"approval": False},                # runs at once; the log has it
    "ask": {"approval": True, "approvers": list(PEOPLE.values()), "keys": {who: KEY for who in PEOPLE.values()}},
}


def hello(args):
    """A tool gets what the agent wrote, so it checks it. What it gives back goes to the agent and into the log."""
    words = args.get("words", "hello")
    if not isinstance(words, str) or len(words) > 200:
        raise ValueError("`words` is a text of at most 200 characters")
    with open("/var/lib/uncode/hello.txt", "a+", encoding="utf-8") as fh:
        fh.write(words.replace("\n", " ") + "\n")
        fh.seek(0)
        return f"line {len(fh.readlines())} of /var/lib/uncode/hello.txt now says {words!r}"


TOOLS = {
    "hello": {"fn": hello, "rule": "ask", "about": "Write one line into a file of the broker, to try how asking works.",
              "args": {"type": "object", "properties": {"words": {"type": "string"}}}},
}
HIDE = []                                       # passwords as texts: they are taken out of every result and error
