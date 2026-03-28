# Notification-System — Scenarios

Behavioral scenarios that any implementation of notification-system must satisfy.

---

## S1: Notification delivered to all configured recipients
Input/Given: A notification with recipients [alice@example.com, bob@example.com]; send called.
Expected: Both recipients receive the notification.
Must NOT: Deliver to only one recipient; skip recipients without logging.

---

## S2: Failed delivery to one recipient does not block others
Input/Given: alice@example.com delivery fails; bob@example.com is also a recipient.
Expected: bob@example.com still receives the notification; alice's failure is reported separately.
Must NOT: Abort all deliveries when one fails; silently skip the failed recipient without reporting.

---

## S3: Delivery is idempotent — same notification not delivered twice to same recipient
Input/Given: send(notification) called twice with the same notification ID and recipient.
Expected: The recipient receives the notification exactly once.
Must NOT: Deliver the same notification twice; require the caller to deduplicate.

---

## S4: Notification includes all required fields (subject, body, recipient)
Input/Given: A notification missing the subject field.
Expected: Err("missing_required_field: subject") before any delivery attempt.
Must NOT: Deliver a notification with missing required fields; silently use empty strings for missing fields.

---

## S5: Undeliverable notification (bad address) → Err logged, not silently dropped
Input/Given: A recipient with a malformed or non-existent address.
Expected: The delivery failure is logged as an error with the recipient address and reason; the caller is informed.
Must NOT: Silently discard the delivery attempt; treat undeliverable as success.
