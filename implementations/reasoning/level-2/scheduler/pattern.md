---
reviewed: 2026-11-24
---

# Scheduler — Reasoning Pattern

## Pattern
Deferring and timing mental operations — deciding not just what to think about but when to think about it.

## Structure
```
Given: Tasks or considerations that need attention at specific times or intervals
Apply: Schedule when to engage each task — now, later, or repeatedly at intervals
Yield: Properly timed reasoning that respects urgency, dependencies, and cognitive load
```

## When to Use
- When not everything needs to be thought about right now
- When some reasoning is better deferred until more information arrives
- When periodic re-evaluation is needed (checking assumptions, monitoring progress)
- When you need to balance immediate demands with longer-term considerations

## How It Works
1. Identify the task and its timing requirement: immediate, delayed, or recurring?
2. For delayed tasks: set the trigger condition (time-based or event-based)
3. For recurring tasks: set the interval and decide what each check involves
4. When the scheduled time arrives, execute the reasoning task
5. Allow cancellation: some scheduled tasks become irrelevant before they fire

## Example
You're managing a product launch with multiple workstreams.

- **schedule(check vendor delivery, 2 weeks):** Don't worry about it now. In two weeks, verify the vendor shipped components.
- **scheduleRepeating(review sprint progress, every Friday):** Every Friday, assess whether the team is on track. Each review is independent.
- **schedule(make final go/no-go decision, March 15):** You can't decide now — you need data that won't exist until March. Schedule the decision for when the information will be available.
- **Cancel:** The vendor delivers early. Cancel the 2-week check — it's no longer needed.

Without scheduler-thinking, you'd either obsess about the vendor delivery every day (wasted energy) or forget about it entirely (missed deadline).

## Failure Modes
- Over-scheduling: deferring everything and never actually engaging in the moment
- Under-scheduling: trying to hold all recurring tasks in your head instead of systematizing them
- Wrong timing: scheduling reasoning too early (insufficient data) or too late (missed the window)
- Ignoring cancellation: executing scheduled tasks that are no longer relevant because conditions changed

## Composes With
- **Timeout** — Scheduled tasks with a maximum duration
- **Circuit breaker** — Schedule the half-open test after the cooldown period
- **Pool** — Schedule access to pooled resources
- **Emitter** — Emit events when scheduled tasks fire
- **Batch** — Schedule batch processing at regular intervals

## Rules Proved (24 Nov 2026)
Proved in `proofs/lean/Uncode/Level2.lean` (`schedule_*`, `repeating_*`) about a model; implementations are tested against them. The one-time rules are the defer rules.
- **"Later" means once, and not before its time.**
- **Called off in time means it does not happen**, and whoever waits is told at once. Called off too late changes nothing.
- **"Every so often" means measured from the start, not from when the last turn ended.** Otherwise slow turns stretch the rhythm without anyone deciding so.
- **After "stop", nothing more happens.** Not even the turn that was just due.
- **"Starting now" adds one turn at the beginning and moves none of the others.**
- **One bad turn does not end the series.**

## Antidote
Scheduling can become avoidance disguised as organization. "I'll think about that next Tuesday" is sometimes genuine time management and sometimes procrastination. If you keep rescheduling the same task, the problem isn't timing — it's reluctance. Face the task directly.
