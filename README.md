# uncode.it

**Your agent asks, you sign, and it happens once.** The agent never holds the password.

The broker is a small program that holds the tools and passwords of an AI agent. The agent can only ask.
What needs your yes waits until you sign it with your own key. Then it runs, and not a second time when the
agent asks again or something crashes. Every step goes into a log that someone else can check.

## See it

With Python 3.11 or newer, and nothing to install:

```bash
git clone --depth 1 https://github.com/jmartinmatias/uncode.it.git
python3 uncode.it/command/uncode.py demo
```

```
The agent asks to pay acme 80 euros.                    waiting, payments: 0
Ana reads it and signs a yes with her key.              allowed, payments: 0
The agent asks again with the same key, invoice-1042.   done, payments: 1
And once more, as after a crash.                        done, payments: 1
The checker reads the log.                              ok, payments: 1
Someone writes 8 euros over the 80, and it reads again. refused: broken link, payments: 1
```

## Use it

- [Run the broker](OPERATE.md) on Linux or a Mac.
- [Write your own rules and tools](broker/README.md#rules-and-tools): who has to say yes, and to what.
- [Connect your agent](broker/README.md#the-agents-side): any that speaks MCP, or a few lines of Python.
- [Four cases with an example](catalog/use-cases.md): production, payments, mail, and a log for an auditor.
- [Check a log](verify/README.md) that somebody gives you.

## What it does not do

It guards only what it holds: an agent that has the password some other way goes around it. It cannot tell you
whether a request is wise. [All its limits](broker/README.md#what-it-does-not-do).

It is new: not on PyPI yet, and hardly anybody has used it.

## What is under it

A library of 98 small parts, in five languages. The rules of all but one are proved in Lean on small models, with
1600 theorems. The code is tested against those rules, not proved. [LIBRARY.md](LIBRARY.md) has the parts and how
to use them in a program of your own, and [BUGS.md](BUGS.md) every one of the 884 faults found so far.

Apache License 2.0, in [LICENSE](LICENSE). Copyright 2026 José Luis Martin Matias, stated in [NOTICE](NOTICE).
