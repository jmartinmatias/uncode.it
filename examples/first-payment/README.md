# First payment: the whole job once, in Python, TypeScript and Go

An agent wants to pay a bill. A person approves it with a key. The bill is paid once, also when the
agent is started again. Someone else checks the log. Start here if you have not used the library:
each agent is 30 to 50 lines, and nothing has to be installed.

```bash
bash examples/first-payment/run.sh
```

It prints every command before it runs it, stops at the first answer that is not the expected one,
and takes under a minute. `run.sh go` runs one language. It needs Python 3, for the person's
command. The check at the end wants two checkers that agree, so it also needs Go, or Node with
`npm ci` done in the checkout; without either it is left out, and the last line says so. A language
that is not on the machine is skipped.

| File | What it is |
|---|---|
| `agent.py`, `agent.ts`, `go/main.go` | the agent: opens the log, asks for `send_money` under the key `bill-71`, prints how the call stands |
| `go/go.mod` | the `replace` line of every brick the toolbox is built on; copy it, with your own path to the checkout |
| `run.sh` | the person, the restart and the check, as commands |

## What happens

1. **Ana makes a key.** The public half goes into `rules.json`, the other half stays with her. The agent never needs it.
2. **The agent runs.** The rule wants an approval, so the answer is `waiting` and nothing is paid.
3. **Ana sees what waits and approves it.** Without the key her name alone is refused.
4. **The agent runs again,** the same program with the same key for the bill. Now it pays, and the answer is `done`.
5. **It runs once more,** as after a restart. The answer is `done` and the bank still holds one payment.
6. **Someone else checks** the log and the rules with `verify/verify.sh` and the last stamp. An amount changed afterwards is refused.

The person's command and the check are the same for the three agents, because the three write the
same log.

## Where it stops

- **The log shows what was asked, allowed and noted,** not what happened at the bank.
- **The agent could call `send_money` itself.** The function is in its own program, so nothing here can stop that. The [broker](../../broker/README.md) can, on Linux and macOS: it holds the tool, and the agent can only ask.
- **A death in the middle of the payment is not in this example.** The call is then left started and is not run again: `box.stuck()` lists it, and a person writes down how it ended with the keeper's `resolve`. `examples/agent-harness/` and `examples/release-bot/` show it.
- **In real use the person and the agent are on different accounts,** so that the agent cannot read the key file. Here everything is in one folder.
