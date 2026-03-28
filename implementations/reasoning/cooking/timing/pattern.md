---
reviewed: 2026-03-28
---

# Timing — Reasoning Pattern

## Pattern
Plating a full meal is `join` — coordinate multiple independent cooking processes so they complete at the same time. Each dish is a concurrent branch; join waits for all branches to be ready before service.

## Structure
```
Given: multiple dishes + shared target service time
Apply: join(dish1_timeline, dish2_timeline, ..., target=service_time); work backwards from service time
Yield: synchronized meal where everything is hot and ready together
      OR the dish that caused the delay
```

## When to Use
- When cooking multiple dishes for a dinner party or holiday meal
- When a main needs to be coordinated with sides
- When some dishes can hold and others cannot (soufflé vs soup)
- When building a prep and cook schedule for a complex meal

## How It Works
1. List all dishes and their total cook + rest time
2. Work backwards from target service time to determine start time for each dish
3. Account for resting time — meat rests after cooking and plates later than it finishes cooking
4. Classify each dish as holdable (soup, braise) or non-holdable (soufflé, pasta, fried)
5. Defer holdable dishes if timing slips; protect non-holdable dishes' windows
6. Execute; when all branches are ready, plate and serve

## Example
Thanksgiving dinner at 6pm: turkey (3hr cook + 30min rest → start at 2:30), gravy (30min, made from turkey drippings after rest → ready ~5:45), mashed potatoes (holdable, 45min → start at 5pm), green beans (10min → start at 5:50). The turkey anchors the schedule; everything else is worked backwards from when the turkey will be carved.

## Failure Modes
- Not accounting for resting time — meat "finishes" cooking 10 minutes before it plates
- Ignoring hold vs no-hold — soufflé cannot wait 10 minutes; soup can wait 30
- Forgetting prep time in the timeline — 45 min cook time + 20 min prep = 65 min total
- Not having a fallback for schedule slippage on non-holdable dishes

## Composes With
- **join** — timing is the cooking-domain instantiation of join across concurrent cooking processes
- **defer** — holdable dishes are deferred to make room for non-holdable dishes
- **timeout** — service time is a hard deadline; everything must be ready by then

## Antidote
**recipe** — if coordinating multiple dishes fails, simplify to a single carefully executed dish rather than a poorly synchronized multi-course meal.
