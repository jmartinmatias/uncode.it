---
reviewed: 2026-03-27
---

# Notification System — Reasoning Pattern

## Pattern
Deliver the right insight to the right audience through the right channel at the right time, adapting the message to the recipient's context and preferences.

## Structure
```
Given: [an important finding, conclusion, or alert that others need to know]
Apply: [format it for the audience, choose the delivery channel, respect timing and urgency]
Yield: [the recipient receives and can act on the insight appropriately]
```

## When to Use
- When a conclusion from your reasoning needs to reach different stakeholders in different forms
- When the same insight requires different levels of detail for different audiences
- When timing matters — some insights need immediate attention, others can be batched
- When you need to translate technical reasoning into accessible communication

## How It Works
1. Identify what needs to be communicated and its urgency level
2. Determine the audience and their preferred channels (detailed report, summary, alert)
3. Format the message using the appropriate template for the audience
4. Respect batching rules — group non-urgent notifications, deliver urgent ones immediately
5. Confirm delivery and track whether the notification was acted upon

## Example
A data analysis reveals that customer churn increased 15% last quarter. The notification system delivers this differently to each audience: the CEO gets a one-line alert with the number and trend arrow. The VP of Customer Success gets a summary with the top three contributing factors. The data team gets the full analysis with methodology notes. The board gets it batched into the quarterly report. Same insight, four different deliveries, each appropriate to its recipient.

## Failure Modes
- Notification fatigue — sending too many messages until recipients stop reading them
- Wrong channel — delivering urgent insights through slow channels or trivial updates through urgent ones
- Lost in translation — oversimplifying to the point of distortion when adapting for different audiences
- Assuming delivery equals understanding — the message was sent but not received

## Composes With
- **event-bus**: Subscribe to events and convert significant ones into notifications
- **auth-system**: Verify recipients are authorized to receive the information
- **data-pipeline**: Process raw alerts into formatted notifications

## Antidote
**select** — When notification overload paralyzes decision-making, stop broadcasting and instead let the recipient actively choose what to pay attention to.

## Rules Proved (29 Nov 2026)
Proved in `proofs/lean/Uncode/Level4.lean` (`notify_*`) on a model; implementations are tested against them.
- **The way someone asked to be reached comes after the way the message names,** and before the house default.
- **What is urgent goes now.**
- **Nothing else wakes anyone in their quiet hours,** and nothing waits more than a day.
- **Holding a message is a promise:** when its time comes, it goes.
- **What was called off never goes.**
