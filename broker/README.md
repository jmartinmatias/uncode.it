# broker: your agent asks, you say yes, it is done once

An agent that holds the password of the bank can call the bank whenever it likes. Here a program of
its own, the broker, holds the password, the rules and the log. The agent can only ask.

```
agent  ──asks──►  broker  ──acts──►  the bank
you    ──sign──►  (password, rules, log)
```

## Your first yes

You need Linux with systemd, or macOS, and a `sudo` that asks for your password. On a Mac run
`xcode-select --install` first if you never did: the broker uses the Python 3.9 that comes with it.

```bash
git clone https://github.com/jmartinmatias/uncode.it.git && cd uncode.it
sudo sh broker/install.sh
```

Or from the package, which holds only what the install needs:

```bash
sha256sum -c uncode-broker-*.sha256                          # on a Mac: shasum -a 256 -c
tar xzf uncode-broker-*.tar.gz && cd uncode-broker-*/
sudo sh broker/install.sh
```

It ends with these three steps. The tool `hello` only writes a line into a file of the broker.

```bash
uncode ask hello first-try     # as your agent would: "Not done yet: it waits for a person's yes"
sudo uncode approve            # shows the request; type yes to sign it
uncode ask hello first-try     # the same key again: now it is done. Once more: the same answer, not done twice
```

Then give it to your agent. For Claude Code: `claude mcp add -s user uncode -- uncode mcp`. Any other
client of the Model Context Protocol starts the command `uncode mcp`; an agent with a shell can use `uncode ask`.
Type `sudo -k` in a terminal before you start the agent there: after any command but `uncode` sudo remembers your
password for some minutes, and the agent could use that.

If the installer says that `uncode` is not linked, type `/opt/uncode/bin/uncode` in its place.

## Your own tools

[CASES.md](CASES.md) has five to copy: change a live database, delete a server, send a mail, give money
back, merge to main. Each one goes the same way:

```bash
sudo uncode secret shop-db               # asks for the password and keeps it where only the broker reads it
sudo nano /var/lib/uncode/setup.py       # paste the tool
sudo uncode restart                      # checks first; if something is wrong it says what, and the old one goes on
```

While a call runs, `restart` changes nothing and says so. After it start your agent again, or it may not see the new tool.

A tool can also be a Python function of yours in that file, with Python's standard library only (`import requests`
fails). It gets what the agent wrote, so it must check it.

## Every day

| | |
|---|---|
| `uncode` | what waits |
| `sudo uncode approve ID`, `sudo uncode deny ID` | answer; the ID can be left out when only one waits |
| `uncode watch` | shows each new request as it comes |
| `uncode status`, `sudo uncode check` | does it run; is the setup safe |
| `sudo uncode resolve ID done "seen at the bank"` | say how a call ended that was cut short (or `failed "..."`) |
| `sudo uncode copy FOLDER` | the log and the rules, with the command that checks them (it needs Go) |
| `sudo sh broker/install.sh` | from a newer version: brings it up to date; setup, key, secrets and log stay |
| `sudo uncode remove` | takes the program away and says where the log is |

To change a rule, to make a backup, or when an older log was put back: [UPKEEP.md](UPKEEP.md).

## Two ways to run the agent

**As you (the usual way).** Your yes is `sudo uncode approve`, and only root can read your key. What keeps the
agent out is your password. The installer refuses a user who has sudo without one. `uncode` asks for it every
time, and makes sudo forget it. After any other `sudo` command an agent in **the same terminal** could for some
minutes use sudo for anything, and read the key. So type `sudo -k`, or end the remembering for good:
`sudo visudo`, and add `Defaults:YOU timestamp_timeout=0`.
An agent that runs as you can also change your shell or reach into your other terminals, and wait for your
password. This way stops an agent that errs or is talked into something, not one that sets such a trap.

**As a user of its own (stronger).** The agent then needs its own copy of the project and its own login:

```bash
sudo useradd --create-home robo                 # on a Mac: sudo sysadminctl -addUser robo
sudo sh broker/install.sh --agent-user robo
sudo -iu robo                                   # from here you are robo. It cannot read your home: clone the project into its own
claude mcp add -s user uncode -- uncode mcp     # as robo; then start the agent
```

Start it with `sudo -iu`, as here, and not with `su` or `runuser`. The installer tells sudo to give robo a terminal of
its own. In yours an agent could type `uncode approve` and `yes` for you. An agent that ran before an upgrade keeps the
terminal it had: start it again.

Keep a window for robo alone, and never type your password in it. A program can draw a prompt that looks like yours.

Your key lies in your home, and you say yes without sudo: `uncode approve`. To try how asking works, ask as robo:
`sudo -u robo uncode ask hello first-try`. If you installed the usual way before, put robo in your place in
`AGENTS` in the setup and run `sudo uncode restart`; your yes then stays `sudo uncode approve`.

In both ways a user in the group `docker` can become root without a password. `sudo uncode check` tells you, and also when sudo gives an agent your terminal.

## What it does not do

- **It guards what it holds.** If the agent has the password from somewhere else, or is root, nothing is guarded. Revoke the old password.
- **No model has called it yet.** Claude Code 2.1.358 connects to `uncode mcp`. Its tool calls were tried with a client written for the test.
- **It does not know what a tool can do.** A tool that runs any command hands everything over.
- **An agent can be a nuisance:** 50 waiting requests, 120 messages a minute. It cannot act that way.
- **It does not notice when the log and `/var/lib/uncode-started` are put back together,** as from a whole disk. A call that ran later could then run again. Compare the head with the last one you kept.
- **An older log is taken as it is when no tool began after it.** It may lack a yes or a no, and you are asked again.
- **How a cut-short call ended is your word, not signed.** With `repeatable: True` a tool runs again by itself: never for one that pays.
- **Secrets are taken out of results as they are written.** One that comes back encoded or in pieces is only caught by the tools of `ready.py`, and in the usual spellings.
- **It does not see access lists (ACLs) on files,** which a Mac can have beside the usual rights.
- **Not there:** Windows, a second machine, rules that ask for a check. Without systemd or launchd you run `sudo uncode serve` yourself.

## What it holds to

- **No act without a record.** The request and the start are in the log before a tool runs.
- **Who is calling is not a typed name.** The kernel tells the broker which user is at the socket.
- **You sign what you read.** Your side works out the id of the request from what it shows. What the agent wrote cannot look like another request: where it goes on in a new row, a bar stands before it.
- **It does not start on an unsafe setup,** such as a file that others can write or an approver without a key.

In `test_broker.py` an agent with a user of its own tries 36 ways past the broker (33 on a Mac, which has no `/proc`), and the bank sees one payment, the one
with a yes. `test_install.sh` installs, uses and removes it on Linux and macOS, and lets an agent type into a real terminal. The tests are in the repository, not in the
package. The code is tested, not proved; the rules underneath are proved in Lean on models.

## Check the log

`sudo uncode copy FOLDER` prints the command. Two programs, in Python and Go, read the copy and must agree that every
record follows the rules. That alone does not show that it is the log of that time: whoever holds the key and the
log can write another one. So give the printed head, now and then, to whoever may ask later. They can check that the log
still holds it, with `--kept` ([verify](../verify/README.md)).
