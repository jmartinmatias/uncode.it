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

It ends with these three steps. The tool `hello` only writes a line into a file of the broker.

```bash
uncode ask hello first-try     # as your agent would: "Not done yet: it waits for a person's yes"
sudo uncode approve            # shows the request; type yes to sign it
uncode ask hello first-try     # the same key again: now it is done. Once more: the same answer, not done twice
```

Then give it to your agent. For Claude Code: `claude mcp add -s user uncode -- uncode mcp`. Any other
client of the Model Context Protocol starts the command `uncode mcp`; an agent with a shell can use `uncode ask`.

If the installer says that `uncode` is not linked, type `/opt/uncode/bin/uncode` in its place.

## Your own tools

[CASES.md](CASES.md) has five to copy: change a live database, delete a server, send a mail, give money
back, merge to main. Each one goes the same way:

```bash
sudo uncode secret shop-db               # asks for the password and keeps it where only the broker reads it
sudo nano /var/lib/uncode/setup.py       # paste the tool
sudo uncode restart                      # checks first; if something is wrong it says what, and the old one goes on
```

A tool can also be a Python function of yours in that file. It gets what the agent wrote, so it must check it.

## Every day

| | |
|---|---|
| `uncode` | what waits |
| `sudo uncode approve ID`, `sudo uncode deny ID` | answer; the ID can be left out when only one waits |
| `uncode watch` | shows each new request as it comes |
| `uncode status`, `sudo uncode check` | does it run; is the setup safe |
| `sudo uncode resolve ID done "seen at the bank"` | say how a call ended that was cut short (or `failed "..."`) |
| `sudo uncode copy FOLDER` | the log and the rules, with the command that checks them |
| `sudo sh broker/install.sh` | from a newer version: brings it up to date; setup, key, secrets and log stay |
| `sudo uncode remove` | takes the program away and says where the log is |

## Two ways to run the agent

**As you (the usual way).** Your yes is `sudo uncode approve`, and your key can be read by root only. What
keeps the agent out is your password. The installer refuses a user who has sudo without a password.
`uncode` itself asks for it every time. For other commands sudo remembers it for some minutes: an agent in
**the same terminal** could then use sudo for anything, and read the key. Run the agent in a terminal where
you do not use sudo, or end the remembering: `sudo visudo`, and add `Defaults:YOU timestamp_timeout=0`.
An agent that runs as you can also change your shell, and wait there for a password you type. This way
stops an agent that errs or is talked into something, not one that sets such a trap.

**As a user of its own (stronger).** Make that user, then `sudo sh broker/install.sh --agent-user NAME`, and
run the agent, and the line above for Claude Code, as NAME. Your key lies in your home, and you say yes
without sudo: `uncode approve`.

In both ways a user in the group `docker` can become root without a password. The installer tells you.

## What it holds to

- **No act without a record.** The request and the start are in the log before a tool runs.
- **Who is calling is not a typed name.** The kernel tells the broker which user is at the socket.
- **You sign what you read.** Your side computes the id of the request again from what it shows, and does not sign when the two differ.
- **The same key is the same call.** Asked again after a crash, it is not done twice.
- **It does not start on an unsafe setup,** such as a file that others can write or an approver without a key.

`test_broker.py` tests this with real users of the system: an agent tries 36 ways to pay without a yes.
`test_install.sh` installs, uses and removes it on Linux and macOS. The code is tested, not proved; the
rules underneath are proved in Lean on models.

## Change a rule

The whole log is read under the rules in the setup now. So a rule that was used stays in `RULES` as it
was. For a new key, another approver or a second yes, add a rule under a new name and give the tool that one.
What was asked before stays under the old rule and its old key. If someone else may have the old key, say
no to what waits. You sign the name of the tool and its args, not its code: after you change what a tool
does, a yes given before runs the new code.

`"stamped": True, "log": "payments"` in a rule ties it to one log. Do it before its first use.
A start reads the whole log, about 4 seconds for each 1,000 signed yeses.

## Backup, and an older log

Back up `/var/lib/uncode` (it has your secrets). Leave `/var/lib/uncode-started` out: the broker writes there
what it began, so that it notices when an older log is put back. It then runs nothing and names the last
ten calls that log lacks. Put the newest log back, all its files: `log.json` is the newest, `log.json.1` the
oldest. If only `log.json` is lost, let the file with the highest number take its place.

If the newest log is lost for good, `sudo uncode accept-log` goes on with the older one. It lists the calls
that ran and are not in it: look outside at what came of each. They never run again under the same key.

## Check the log without trusting the broker

`sudo uncode copy FOLDER` prints the command. Two programs, in Python and Go, read the copy and must agree, so
Go has to be there. Keep the printed head somewhere else: it shows later that nobody rewrote the log.

## What it does not do

- **It guards what it holds.** If the agent has the password from somewhere else, or is root, nothing is guarded. Revoke the old password.
- **It does not know what a tool can do.** A tool that runs any command hands everything over.
- **An agent can be a nuisance:** 50 waiting requests, 120 messages a minute. It cannot act that way.
- **It does not notice when the log and `/var/lib/uncode-started` are put back together,** as from a whole disk. A call that ran later could then run again. Compare the head with the last one you kept.
- **An older log is taken as it is when no tool began after it.** It may lack a yes or a no, and you are asked again.
- **How a cut-short call ended is your word, not signed.** With `repeatable: True` a tool runs again by itself: never for one that pays.
- **Secrets are taken out of results as they are written.** One that comes back encoded or in pieces is only caught by the tools of `ready.py`, and in the usual spellings.
- **It does not see access lists (ACLs) on files,** which a Mac can have beside the usual rights.
- **Not there:** Windows, a second machine, rules that ask for a check. Without systemd or launchd you run `sudo uncode serve` yourself.
