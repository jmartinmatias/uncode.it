# broker: the agent can only ask

The gate, the keeper and the toolbox are a library. An agent that uses them holds the password of
the bank itself, and nothing stops it from calling the bank around them. The log would not show it.

The broker closes that gap. It is a program of its own, run by a user of its own. It holds the
tools, their passwords, the rules and the log. The agent has a socket to knock at and nothing else.

```
agent  ──asks──►  broker  ──acts──►  the bank
                  │ holds the password, the rules and the log
person ──signs──► │ starts nothing the rules do not allow
```

Built 25 Dec 2026. It is step 8 of [LEAN-FOR-AGENTS.md](../LEAN-FOR-AGENTS.md).

## What it holds to

- **No act without a record.** A tool runs only inside the toolbox, after its request and its start are in the log.
- **Who is calling is not a typed name.** The kernel tells the broker which user is at the other end of the socket. On a Mac it also tells who logged in there, and an agent in the login of a person is refused.
- **A yes is signed.** A rule that needs an approval must list a key for each approver. The key stays with the person; the broker sees the signature.
- **The person signs what they read.** The id of a request is the seal of its record. The person's own program computes it again from what it shows, does not sign when the two differ, and signs only after it has shown the request and got a `yes`.
- **A yes ends, and can be taken back.** It says until when it is good, a day when nothing else is said, and that time is signed with it. A call that has not begun by then waits again. Until it begins, `deny` takes the yes back. Both since 27 Dec 2026.
- **The same key is the same call.** Asked again after a crash, it is not done twice.
- **An older copy of the log is noticed.** Before a tool runs, the broker writes its key to a file of its own, outside the log. A key in that file never begins again, whatever the log says, unless its tool is declared `repeatable`. When the log does not have what that file says was started, nothing runs.
- **It does not start on an unsafe setup.** `check` says what is wrong: the broker run as the agent's own user, a file that others can write or a link they can point somewhere else, an approver without a key, one key under two names, a key or a count of yeses that cannot be meant, a misspelt field in a rule or a tool, a name given twice in one table, of which Python would use the last.

`test_broker.py` holds it to this with real users of the operating system. An agent with full
control of its own process tries to pay in 36 ways: read the password, write the log, attach a
debugger, stop the broker, answer for the person, flood it (33 ways on a Mac, which has no `/proc`). Nothing is paid until the person signs,
and then once. The code is tested, not proved; the rules underneath are proved in Lean on models.

## Run it

It runs on Linux and macOS. [OPERATE.md](../OPERATE.md) has the steps: install, set up, answer, watch, back up, put a log back, upgrade, take away.

## Rules and tools

They stand in `setup.py`, which `uncode setup` makes with two examples ([its text](example_setup.py)). `check`
refuses a field that is not in these tables. After every change: `sudo uncode check`, and start the broker again.

### A rule

| Field | What it says |
|---|---|
| `approval` | `True`: a person has to say yes. `False`: the call runs at once. |
| `approvers` | Who may say yes or no: a list of names that `PEOPLE` has. |
| `keys` | The public key of each approver, as `uncode keygen` printed it. |
| `needs` | How many different people have to say yes. Without it, 1. |
| `stamped` | `True`: each request seals the rule as it was when it was asked. |
| `log` | The name of the one log this rule is for. It needs `stamped`. |

### A tool

| Field | What it says |
|---|---|
| `fn` | The function that does the work. It gets the args, and what it gives back is the result. |
| `rule` | The name of its rule. |
| `fits` | A function that gives `True` for args that may be asked for, or raises an error that says why not. It is asked before a person is, and again before the tool runs. |
| `about` | A line for the agent on what the tool does. |
| `args` | What the args look like, as a JSON Schema, for the agent to read. It checks nothing: that is for `fits`. |
| `only_if` | A function without args, asked just before the tool runs. `True`: now. A text: not now, and this is why. The yes is kept until its end. |
| `repeatable` | `True`: a call that a crash cut short runs again when it is asked again. Never for a tool that pays. |
| `attempts` | How often one call may try when the tool fails. Without it, 1. Never more for a tool that pays. |
| `wait_ms` | The pause between two tries, in thousandths of a second. |

### Little needs one yes, much needs two

A tool has one rule. So make two tools of one, each for its own amounts:

```python
from uncode.ready import request

both = {"approval": True, "approvers": ["person:ana", "person:ben"], "keys": {"person:ana": ANAS_KEY, "person:ben": BENS_KEY}}
RULES = {"one-yes": {**both, "needs": 1}, "two-yeses": {**both, "needs": 2}}

def refund(euros, rule, about):
    return request("POST", "https://shop.example/refunds", {"to": "[a-z0-9-]{1,40}", "euros": euros},
                   {"Authorization": "Bearer " + TOKEN}, rule=rule, about=about)

TOOLS = {"refund": refund(range(1, 101), "one-yes", "Refund up to 100 euros."),
         "refund_large": refund(range(101, 5001), "two-yeses", "Refund 101 to 5000 euros.")}
```

The agent reads whose yes each one needs. It can still ask for 500 euros in five calls of 100. Each is a
request of its own that a person reads, so give a tool that pays no rule without a yes.

### One more person

They need a user of their own on this machine, and a key: as themselves, `uncode keygen ~/approver.key`. Then put
`"ben": "person:ben"` into `PEOPLE`, and `person:ben` with the public half into the `approvers` and `keys` of a rule. If
that rule was used, make a new one instead, as follows.

## Change a rule or a tool

The whole log is read under the rules that are in the setup now. So a rule that was used stays in
`RULES` as it was. That goes for `free` and `money` too, if you called an example tool before you wrote your
own: keep them beside yours. Or begin with an empty log: give `LOG` and `STARTED` new names in the setup, such as
`log-2.json` and `calls-2`. The old files stay where they are. The new log knows nothing of them, so a key that
was used before counts as new.

For a new key, another approver or a second yes, add a rule under a new name and give the tool that one.
`check` says so when a file of the log, an older one too, and the rules no longer fit; every call would then be
refused. Reading them all takes `check`, and the start, about 4 seconds for each 1,000 signed yeses in the log.
Start the broker again after a change.

What was asked before stays under the old rule and its old key: a yes given then still counts until it
ends, and a request that waits can still get one. If someone else may have the old key, say no with it to what
waits. If the old key is gone, nobody can answer what waits: the agent asks again with a new key of its
own. The person signs the name of the tool and the args, not the code: after you change what a tool
does, a yes given before runs the new code. Take such a yes back with a no.

A rule may name the one log it is for: `"stamped": True, "log": "payments"`. A copy of the log is then
refused under rules that give another name. Do it before the first call: a name cannot be added to a
rule that was used.

## The agent's side

`/opt/uncode/_tree/broker/agent.py` is one file with nothing to install and nothing secret in it.
Copy it beside the agent's program.

```python
from agent import Broker
broker = Broker()
broker.call("pay", {"to": "acme", "euros": 80}, key="invoice-1042")["status"]   # waiting
```

An agent that speaks the Model Context Protocol needs no code. Its tool server is the command `uncode mcp`, and
the agent runs as the user that `uncode setup` was given. [Move your agent](../OPERATE.md#move-your-agent) has the
steps, also for one that runs as you today. Claude Code is told with `claude mcp add -s user uncode -- uncode mcp`. Most others
read a file with this in it, and their own pages say where that file is. It belongs in the home of the agent's user,
not in yours:

```json
{"mcpServers": {"uncode": {"command": "uncode", "args": ["mcp"]}}}
```

Tried on 27 Dec 2026. The protocol's official Python SDK (2.4.1 and 1.30.0) went through a whole case:
list the tools, ask, wait, signed, done, asked again. Claude Code 2.1.358 reports the server as
connected; no model has used it. The server speaks the versions 2024-11-05 to 2025-11-25. A client that
takes only 2026-07-28, and does not go back to an older one, cannot use it.

## What it does not do

- **It guards what it holds.** Give the agent the password some other way, or run it as root or as the broker's user, and there is no gap left to close.
- **It cannot tell you from a program that runs as you.** Your key is a file without a password, so an agent that you start as yourself can sign for you. Start it with `sudo uncode as`. On a Mac `sudo -u` alone is not enough: what the agent then opens runs as you. The broker refuses such an agent, which shows the mistake and does not undo what the agent did before.
- **It does not know what a tool can do.** A tool that runs any command hands everything over. A tool gets what the agent wrote, so give it a function `fits`: the broker asks it before a person is asked, and again before the tool runs. `example_setup.py` has one, and so have the tools that `uncode.ready` makes: one request to an address you wrote.
- **An agent can still be a nuisance.** It may fill 50 waiting requests (a few more when it asks many at the same moment) and send 120 messages a minute of 64 KB each, which makes the log grow and the broker slow, and bring you a notice every 5 minutes. It cannot act that way.
- **It does not take back what has begun.** A no after that is refused, and says so. And it goes by the clock of its machine: a clock put back keeps a yes good for longer.
- **It does not notice when the log and its own file are put back together,** as when a whole disk is restored. A call that ran later then runs again when it is asked for with the same key, and without a new yes when the yes is in the copy. So keep the file that `STARTED` names out of the backup. Without `STARTED` it stands beside the log, where a backup of the folder takes both. The same goes when that file is lost and the log that is put in has no call that ran. After a whole restore, compare the head of the log with the last one that `copy` gave you.
- **An older log may be taken as it is when no tool began after it was made.** It may lack a yes, a no or how the last calls ended. Nothing runs twice: the person is asked again, or finds a call left `started` and says how it ended.
- **A tool with `repeatable: True` may run again under the same key** when a call of it was left started. That is what the word says, so never give it to a tool that pays.
- **How a call ended that was left started is a person's word, not signed.** `resolve` goes by the user at the socket. A tool that starts another program can still be at work after the broker was stopped: look again before you say that it failed.
- **Passwords are taken out of results and errors as they are written in `HIDE`.** One that comes back encoded or in pieces is not recognised.
- **Not there yet:** rules that ask for a check, requests signed by the agent, a second machine, Windows, a broker in another language.
