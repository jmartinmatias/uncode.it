# SCENARIOS: notification-system
# ⚠️ HOLDOUT

## S1: Send simple notification
- const ns = notificationSystem({ channels: { email: emailConfig } }); const r = await ns.send({ to: "user@test.com", template: "welcome", data: { name: "JL" } }); r.isOk() → true

## S2: Template interpolation
- template "welcome" = "Hello {{name}}, welcome!"; send with { name: "JL" } → "Hello JL, welcome!"

## S3: Channel routing by preference
- ns.setPreferences("user1", { preferred: "sms" }); ns.send({ to: "user1", template: "alert", data: {} }); // delivered via SMS

## S4: Explicit channel override
- ns.send({ to: "user1", template: "alert", data: {}, channel: "email" }); // delivered via email regardless of preference

## S5: Batch/digest
- ns.send({ to: "user1", template: "update", data: { item: "A" } }); ns.send({ to: "user1", template: "update", data: { item: "B" } }); // batched into single delivery if within batch window

## S6: Urgent skips batching
- ns.send({ to: "user1", template: "critical", data: {}, priority: "urgent" }); // delivered immediately

## S7: Quiet hours
- ns.setPreferences("user1", { quietHours: { start: "22:00", end: "08:00" } }); ns.send at 23:00 with priority normal → delayed until 08:00

## S8: Schedule future notification
- const id = ns.schedule({ to: "user1", template: "reminder", data: {} }, futureDate); typeof id → "string"

## S9: Cancel scheduled
- ns.cancel(id); // notification not sent

## S10: History
- ns.history("user1", 10).length ≥ 1; // includes previous sends

## S11: Failed delivery retry
- // channel returns error; notification retried; eventually goes to failed state

## S12: Multi-recipient
- ns.send({ to: ["user1", "user2", "user3"], template: "broadcast", data: {} }); // all three receive
