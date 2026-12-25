# Agent harness: the second program written with the bricks from outside

A supervised agent. The "agent" is a scripted policy that proposes tool calls; no model is called. Every tool call goes through the gate before it runs, a state machine says which steps the agent may take, and one log records what was asked, who decided, and what was done.

```bash
python3 scripts/build_python_package.py --verify     # builds the package and runs this example against the installed copy
```

or, with the package installed: `python -B examples/agent-harness/test_harness.py`.

What the test shows:
- **Nothing runs unasked.** A call that is not approved, or was denied, is refused; the agent cannot approve its own call; an approval without the approver's key is refused.
- **The workflow holds.** No tool call after "done" or "failed"; three failed calls in a row end the run as failed.
- **Two at a time,** and a flaky tool succeeds through the keeper's several tries with one "start".
- **A payment is tried once.** Reading and writing a file get three tries; `send_money` gets one, because a payment that failed may still have gone out.
- **A restart repeats nothing.** Killed in the middle of sending money, the harness restarts, does not send again, and reports the call as needing a person; after a person resolves it the run finishes.
- **Two agents on one log** at the same time lose nothing, and the log audits clean. An edited log is found.

Bricks used: toolbox and kept-machine (level 5), and through them the keeper, the gate and the state-machine.

## Where this came from

On 25 Nov 2026 the installed package was handed to a developer who had never seen the library (an AI agent with no knowledge of how it was built), with the repository for documentation only. What came back worked end to end, in about 400 lines, a third more than asked for, most of the extra being glue between bricks. The harness here is that program rewritten on the toolbox and kept-machine bricks, which were written because of it; the test is the outside user's, changed in nine lines (where it keeps its work folder, and places that reached into the old glue or counted log entries, now that the workflow's steps are in the log too).

## What the two bricks took away, measured

| | before | on the toolbox | on both |
|---|---|---|---|
| harness.py, lines of code | 187 | 153 | 142 |
| the part that talks to the bricks | 121 | 88 | 77 |

The toolbox removed finding its own requests again after a restart, reading the raw log for who denied a call and what came back, and the worker-and-thread loop that runs what is allowed two at a time: 27% of the glue, a little short of the third that was hoped for. The kept-machine then removed the harness's own state file and the care about which of two files is the truth: 36% in all. The workflow's steps are now in the same log as the tool calls, in order, under the same audit.

What is still the harness's own: the workflow table itself, the tie between a call's outcome and a workflow event (point 4 below), and the loop that asks the policy for the next step.

## What it found

**One fault, fixed.** Each brick had its own `Ok` and `Err` classes, so `uncode.result.is_err(machine.send(...))` raised "expected a result, got Err". There is now one pair of classes however the bricks are loaded (the same for the option brick).

**One trap, removed.** An `Err` was truthy, like any object, so `if machine.send(event):` treated a refusal as success. An `Err` is now a no and an `Ok` a yes, whatever it holds.

**One cost, left as it is, on purpose.** Each write reads, checks and rewrites the whole log, so a call gets slower as the log grows: 0.002 s on an empty log, 0.13 s at 400 calls. The keeper's spec says why this was kept and what to do about it: start a new log when one grows long.

**What an agent harness has to write itself today**, in the order it cost the most:
1. **Keeping the machine across a restart.** `to_json()` and `saved=` exist, but when to save, and which of the two files (log, machine) is the truth, is left to the caller. Here the log is the truth: the machine is saved at the end of each step, and what happened inside a step is read again from the log.
2. **Finding its own requests again.** Nothing links a request to the caller's own key, so the harness puts `{step, i}` in each request's data and looks them up. A request that could be asked twice with one key and be one request would remove this.
3. **The whole story of a request.** `requests` says the status and who approved. Who denied, the result, the reason of a failure and who resolved a stuck call are only in the log file, which the harness reads itself.
4. **Tying a workflow event to a gate status** (done to OK, failed to FAIL, denied to REFUSED): a table in the harness.
5. **"Run everything allowed, two at a time"**: the worker, a thread and `act`, as in the errand runner.
6. **One arrow per event.** A state cannot have two guarded arrows for one event, so "fail, unless it is the third time" became two events and a check outside the machine.

Nothing here stops harness code from calling a tool function directly: "every call goes through the gate" is a convention of this file, not something a brick enforces.
