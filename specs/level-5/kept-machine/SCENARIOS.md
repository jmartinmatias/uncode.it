# SCENARIOS: kept-machine

Table: planning --PROPOSE--> acting; acting --FAIL--> acting (guard: fewer than 2 fails; action: one more fail);
acting --NEXT--> planning (action: step + 1). Context starts {step: 0, fails: 0}. Rule `free` needs no approval.

## S1: it starts at the start
- m.state() → "planning"; m.context() → {step: 0, fails: 0}; the log is empty

## S2: an accepted event is recorded
- m.send("PROPOSE") → Ok("acting"); the log holds one request, started and done, with result {state: "acting", context: {...}}

## S3: a new process finds it where it was
- after PROPOSE, FAIL, NEXT: a machine made again on the same log → state "planning", context {step: 1, fails: 1}

## S4: a refused event writes nothing
- in "planning": m.send("NEXT") → Err; the log is unchanged
- in "acting" after two FAILs: m.send("FAIL") → Err (the guard); the log is unchanged

## S5: one event per key
- m.send("FAIL", key "call-7") twice, with a restart in between → Ok both times; one record; fails is 1
- m.send("OK", key "call-7") → refused, "different event"

## S6: stopping anywhere gives the same log
- the same events at the same times, with restarts after any of them → the same log, to the last stamp

## S7: two machines in one log
- machines "run-a" and "run-b", or the same name under two owners, do not see each other's events

## S8: writers at once
- four writers sending 5 events each to one machine → 20 records, none lost
