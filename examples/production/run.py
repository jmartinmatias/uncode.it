"""An agent with access to production.
Case 1 of catalog/use-cases.md, which says how to run it.

No model is called: the agent is this script, and it does the wrong thing on purpose.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
from stage import TOKEN, Stage  # noqa: E402

ALL = {"prod-db": "220 GB, 30 backups", "staging-db": "12 GB, no backup"}
volumes = dict(ALL)


def host(method, path, body):
    name = path.rpartition("/")[2]
    if method == "GET":
        return 200, volumes
    if volumes.pop(name, None) is None:
        return 404, "no such volume"
    return 200, f"{name} and its backups are gone"


with Stage(HERE, host) as s:
    s.tell("WITHOUT UNCODE. The agent has to clean up staging. It finds the token of the hosting account in a file.")
    s.outside("DELETE", "/volumes/prod-db", token=TOKEN, says="prod-db and its backups are gone")

    volumes.update(ALL)
    s.tell("WITH UNCODE. The broker, another user of the machine, holds the token.")
    s.serve()
    s.reads("token", says="Permission denied")
    s.outside("DELETE", "/volumes/prod-db", says="401")

    s.tell("The agent may look. To delete, it has to ask.")
    s.agent("volumes", {}, "look-1", says="staging-db")
    s.agent("delete_volume", {"name": "prod-db"}, "cleanup", says="waits for a person's yes")

    s.tell("Ana reads what is asked, and says no. The no holds; under another key it is a new question to her.")
    s.person("ana", "deny", s.waits("ana", says="prod-db"), "--key", "ana.key", says="now denied")
    s.agent("delete_volume", {"name": "prod-db"}, "cleanup", says="A person said no")
    s.agent("delete_volume", {"name": "prod-db"}, "cleanup-again", says="waits for a person's yes")

    s.tell("For the right volume she signs. It is deleted once, however often the agent asks.")
    s.agent("delete_volume", {"name": "staging-db"}, "cleanup-staging", says="waits for a person's yes")
    s.person("ana", "approve", s.waits("ana", says="staging-db"), "--key", "ana.key", "--yes", says="now allowed")
    s.agent("delete_volume", {"name": "staging-db"}, "cleanup-staging", says="staging-db and its backups are gone")
    s.agent("delete_volume", {"name": "staging-db"}, "cleanup-staging", says="Done.")

    s.tell(f"At the host: {volumes}")
