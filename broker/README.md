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
- **It does not start on an unsafe setup.** `check` says what is wrong: the broker run as the agent's own user, a file that others can write, an approver without a key, one key under two names, a misspelt field in a rule.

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

The code goes where only root can change it:

```bash
sudo mkdir -p /opt/uncode/implementations && sudo cp -r broker /opt/uncode/ && sudo cp -r implementations/python /opt/uncode/implementations/ && sudo chmod -R go=rX /opt/uncode
```

Make your key. It prints the public half, which goes into the setup:

```bash
python3 /opt/uncode/implementations/python/level-4/keeper/__init__.py keygen ~/approver.key
```

Give the broker its folders and its setup, then put your tools, your user and your key in it:

```bash
sudo install -d -o uncode-broker -m 700 /var/lib/uncode && sudo install -d -o uncode-broker -m 755 /run/uncode && sudo install -o uncode-broker -m 600 broker/example_setup.py /var/lib/uncode/setup.py
```

```bash
sudo -u uncode-broker python3 -B /opt/uncode/broker/broker.py check /var/lib/uncode/setup.py
```

```bash
sudo -u uncode-broker python3 -B /opt/uncode/broker/broker.py serve /var/lib/uncode/setup.py
```

## The agent's side

`agent.py` is one file with nothing to install and nothing secret in it.

```python
from agent import Broker
broker = Broker("/run/uncode/broker.sock")
broker.call("pay", {"to": "acme", "euros": 80}, key="invoice-1042")["status"]   # waiting
```

An agent that speaks the Model Context Protocol needs no code. Give it this as a tool server, and
run the agent itself as the user `agent`:

```json
{"mcpServers": {"uncode": {"command": "python3", "args": ["/opt/uncode/broker/agent.py", "mcp", "/run/uncode/broker.sock"]}}}
```

The protocol was tried with a client written for the test, not yet with a product.

## The person's side

```bash
python3 /opt/uncode/broker/broker.py pending /run/uncode/broker.sock
```

It shows who asks, for which tool and with which args. To sign a yes (or `deny` for a no), give the first characters of the id:

```bash
python3 /opt/uncode/broker/broker.py approve /run/uncode/broker.sock 1a2b3c4d5e6f --key ~/approver.key
```

The agent's next call with the same key runs the tool. `copy` gives you the log and the rules for
`verify/verify.sh`, and the head to keep.

## What it does not do

- **It guards what it holds.** Give the agent the password some other way, or run it as root or as the broker's user, and there is no gap left to close.
- **It does not know what a tool can do.** A tool that runs any command hands everything over. A tool gets what the agent wrote, so it must check it.
- **An agent can still be a nuisance.** It may fill 50 waiting requests and send 120 messages a minute of 64 KB each, which makes the log grow and the broker slow. It cannot act that way.
- **How a call ended that was left started is a person's word, not signed.** `resolve` goes by the user at the socket.
- **Passwords are taken out of results and errors as they are written in `HIDE`.** One that comes back encoded or in pieces is not recognised.
- **Not there yet:** rules that ask for a check, requests signed by the agent, a second machine, macOS and Windows, a broker in another language.
