# Release bot: the third program written with the bricks from outside

A bot that ships one version of a product: run the checks, set the version, publish (which needs a signed approval), announce. No model is called; the "agent" is plain code that decides the next step. Its test then kills it at random moments and starts two bots on one log.

```bash
python3 scripts/build_python_package.py --verify     # builds the package and runs this example against the installed copy
```

or, with the package installed: `python -B examples/release-bot/test_releasebot.py 40` (the number is how many releases get random kills; about two and a half minutes for 40).

What the test shows:
- **Publish never runs unapproved**, and not after a denial. The bot cannot approve itself; an approval without the approver's key is refused.
- **No stage is skipped.** An approved publish called from the wrong stage is refused, and its approval is still good afterwards.
- **A kill at any point repeats nothing.** Twelve deaths at chosen places and a real kill at a random moment, up to three per release: never two lines in the registry, two announcements or two version changes for one release.
- **Harmless steps recover by themselves.** The checks, the version and the announcement are marked safe to repeat, so a kill inside them is picked up by the next run. A kill inside publish is not: the bot says a person has to look, and waits.
- **A lock left by a killed bot is cleared by the next run**; a live writer's lock is not touched.
- **Two bots on one log** at the same time, also with kills, lose nothing and the log audits clean.

Bricks used: toolbox and kept-machine (level 5), and through them the keeper, the gate and the state-machine.

## Where this came from

On 25 Nov 2026 the installed package was handed to a third developer who had never seen the library (an AI agent with no knowledge of how it was built), with the repository for documentation only. The bot worked, in 187 lines, and nothing was ever published twice. But the report listed what it cost: two bots starting together crashed; one kill in five left a lock that needed a person; a kill inside the harmless announcement ended the release; a publish called in the wrong stage used up its approval for nothing; and tying a tool's result to a workflow step was safe only by a convention nothing enforced.

The bot here is that program rewritten on what the report led to. The test is the outside user's, changed where it asserted the old behaviour (a person needed after a kill in a harmless step; a left lock reported and removed by hand; an approved publish in the wrong stage recorded as failed).

## What changed, measured on this bot

| | as first written | now |
|---|---|---|
| releasebot.py, lines | 187 | 169 |
| code that ties tools to workflow steps | 44 | 30 |
| code that creates the log safely | 8 | 1 |
| releases ended failed, of 40 with random kills | 15 | 2 |
| calls that needed a person | 24 | 5, all publish |
| runs stopped by a left lock | 11 of 55 kills | 0 of 56 |

What each number rests on:
- **`repeatable`** on a tool: a call left started by a kill is closed and asked again by the next call with its key. Only for tools that are safe to run twice: the version tool had to be made so first (it checks whether the version is already set).
- **`only_if: machine.only_in("publishing")`**: a tool runs only in its stage; refused elsewhere, with its approval kept.
- **`machine.send_outcome(story, {"done": "PUBLISHED", ...})`**: how a tool call ended moves the workflow, once, also after a death between the two.
- **`keeper.open_log`** and **`keeper.clear_dead_lock`**: a safe start, and a dead writer's lock removed by the program that decides to.

## What it still writes itself

- The stage loop: which tool belongs to which stage (`step`, 12 lines).
- "A person has to look" for a publish left started: the bricks report it (`stuck()`); saying so and stopping is the bot's.
- The final report: tool calls and workflow steps are read separately; there is no single timeline yet.
- One small leftover: a bot killed in the instant it creates the log leaves a `log.json.new.<number>` file beside it (2 of 56 kills). It is never read and can be deleted.
