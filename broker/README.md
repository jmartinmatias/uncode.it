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
- **Who is calling is not a typed name.** The kernel tells the broker which user is at the other end of the socket.
- **A yes is signed.** A rule that needs an approval must list a key for each approver. The key stays with the person; the broker sees the signature.
- **The person signs what they read.** The id of a request is the seal of its record. The person's own program computes it again from what it shows, and does not sign when the two differ.
- **The same key is the same call.** Asked again after a crash, it is not done twice.
- **An older copy of the log is noticed.** Before a tool runs, the broker writes its key to a file of its own, outside the log. A key in that file never begins again, whatever the log says, unless its tool is declared `repeatable`. When the log does not have what that file says was started, nothing runs.
- **It does not start on an unsafe setup.** `check` says what is wrong: the broker run as the agent's own user, a file that others can write or a link they can point somewhere else, an approver without a key, one key under two names, a key or a count of yeses that cannot be meant, a misspelt field in a rule or a tool.

`test_broker.py` holds it to this with real users of the operating system. An agent with full
control of its own process tries to pay in 36 ways: read the password, write the log, attach a
debugger, stop the broker, answer for the person, flood it. Nothing is paid until the person signs,
and then once. The code is tested, not proved; the rules underneath are proved in Lean on models.

## Set it up (Linux)

Three users are needed: one for the broker, one for the agent, and your own. In the example yours is `ana`.

```bash
sudo useradd --system uncode-broker
sudo useradd --create-home agent
```

Build the package from a checkout, and install it where only root can change it:

```bash
python3 scripts/build_python_package.py
sudo python3 -m venv /opt/uncode-env
sudo /opt/uncode-env/bin/pip install --no-index --no-deps packages/python/uncode-*.whl
sudo chmod -R go=rX /opt/uncode-env
```

Make your key. It prints the public half, which goes into the setup:

```bash
/opt/uncode-env/bin/uncode keygen ~/approver.key
```

Give the broker its folders and its setup:

```bash
sudo install -d -o uncode-broker -m 700 /var/lib/uncode /var/lib/uncode-started && sudo install -d -o uncode-broker -m 755 /run/uncode && sudo install -o uncode-broker -m 600 broker/example_setup.py /var/lib/uncode/setup.py
```

Put your tools, your user and your key in it with `sudoedit /var/lib/uncode/setup.py`. See what is unsafe
about it, then start:

```bash
sudo -u uncode-broker /opt/uncode-env/bin/uncode check
```

```bash
sudo -u uncode-broker /opt/uncode-env/bin/uncode serve
```

It stays in that terminal. Go on with [the agent's side](#the-agents-side) and [the person's side](#the-persons-side).
Stop it when you like: a call that ran at that moment stays `started` until you say how it ended.
A broker stopped while it wrote leaves the lock of the log behind. The next start removes that lock
when it can tell that its process is gone. In a new container it cannot tell. Then every call says
that the log is locked: see that no broker runs and delete `log.json.lock` by hand.
After a restart of the machine `/run/uncode` is gone and has to be made again.

## Put a log back from a backup

Put back every file of the log, and leave the file that `STARTED` names as it is. When the log is
older than that file, `check` says so, with the last ten calls that ran and are not in the log. The
broker does not start then. One that runs refuses every call, until the newest log is back.

A log goes on in new files: `log.json` is the newest, `log.json.1` the oldest. If only `log.json` is
lost, let the file with the highest number take its place. That is the newest log there is. Leave the
older files where they are. The broker reads all of them before it runs a tool, and runs none
while one is missing or was changed, until the right one is back.

If the newest log is lost for good, go on with the older one. Stop every broker of this log first, one
in another container too:

```bash
sudo -u uncode-broker /opt/uncode-env/bin/uncode accept-log
```

It lists every call that is in the broker's file and not in that log: look outside at what came of
each. The same key never runs them again, unless their tool is `repeatable`. One that still waits in
the older log is marked in `pending` as one that ran: your no only takes it off that list. A log made
by an earlier broker has no such file yet, so it needs `accept-log` once too. Do it while the log is
the newest: what ran after an older one cannot be named then.

## Change a rule or a tool

The whole log is read under the rules that are in the setup now. So a rule that was used stays in
`RULES` as it was. For a new key, another approver or a second yes, add a rule under a new name and
give the tool that one. `check` says so when a file of the log, an older one too, and the rules no longer
fit; every call would then be refused. Reading them all takes `check`, and the start, about 4 seconds for
each 1,000 signed yeses in the log. Start the broker again after a change.

What was asked before stays under the old rule and its old key: a yes given then still counts, and a
request that waits can still get one. If someone else may have the old key, say no with it to what
waits. If the old key is gone, nobody can answer what waits: the agent asks again with a new key of its
own. The person signs the name of the tool and the args, not the code: after you change what a tool
does, a yes given before runs the new code.

A rule may name the one log it is for: `"stamped": True, "log": "payments"`. A copy of the log is then
refused under rules that give another name. Do it before the first call: a name cannot be added to a
rule that was used.

## The agent's side

`agent.py` is one file with nothing to install and nothing secret in it. Copy it beside the agent's program.

```python
from agent import Broker
broker = Broker("/run/uncode/broker.sock")
broker.call("pay", {"to": "acme", "euros": 80}, key="invoice-1042")["status"]   # waiting
```

An agent that speaks the Model Context Protocol needs no code. Give it this as a tool server, and
run the agent itself as the user `agent`:

```json
{"mcpServers": {"uncode": {"command": "/opt/uncode-env/bin/uncode", "args": ["mcp"]}}}
```

Tried on 27 Dec 2026. The protocol's official Python SDK (2.4.1 and 1.30.0) went through a whole case:
list the tools, ask, wait, signed, done, asked again. Claude Code 2.1.358 reports the server as
connected; no model has used it. The server speaks the versions 2024-11-05 to 2025-11-25. A client that
takes only 2026-07-28, and does not go back to an older one, cannot use it.

## The person's side

```bash
/opt/uncode-env/bin/uncode pending
```

It shows who asks, for which tool and with which args. To sign a yes (or `deny` for a no), give the first characters of the id:

```bash
/opt/uncode-env/bin/uncode approve 1a2b3c4d5e6f --key ~/approver.key
```

The agent's next call with the same key runs the tool. `copy` gives you the log and the rules for
`verify/verify.sh`, and the head to keep.

## What it does not do

- **It guards what it holds.** Give the agent the password some other way, or run it as root or as the broker's user, and there is no gap left to close.
- **It does not know what a tool can do.** A tool that runs any command hands everything over. A tool gets what the agent wrote, so give it a function `fits`: the broker asks it before a person is asked, and again before the tool runs. `example_setup.py` has one, and so have the tools that `uncode.ready` makes: one request to an address you wrote.
- **An agent can still be a nuisance.** It may fill 50 waiting requests (a few more when it asks many at the same moment) and send 120 messages a minute of 64 KB each, which makes the log grow and the broker slow. It cannot act that way.
- **`approve` shows the request again only after it has signed.** It signs the one whose id starts with what you type, so read it in `pending` first and type all 12 characters shown there.
- **It does not notice when the log and its own file are put back together,** as when a whole disk is restored. A call that ran later then runs again when it is asked for with the same key, and without a new yes when the yes is in the copy. So keep the file that `STARTED` names out of the backup. Without `STARTED` it stands beside the log, where a backup of the folder takes both. The same goes when that file is lost and the log that is put in has no call that ran. After a whole restore, compare the head of the log with the last one that `copy` gave you.
- **An older log may be taken as it is when no tool began after it was made.** It may lack a yes, a no or how the last calls ended. Nothing runs twice: the person is asked again, or finds a call left `started` and says how it ended.
- **A tool with `repeatable: True` may run again under the same key** when a call of it was left started. That is what the word says, so never give it to a tool that pays.
- **How a call ended that was left started is a person's word, not signed.** `resolve` goes by the user at the socket. A tool that starts another program can still be at work after the broker was stopped: look again before you say that it failed.
- **Passwords are taken out of results and errors as they are written in `HIDE`.** One that comes back encoded or in pieces is not recognised.
- **Not there yet:** rules that ask for a check, requests signed by the agent, a second machine, macOS and Windows, a broker in another language.
