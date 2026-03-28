# List — Scenarios

Behavioral scenarios that any implementation of list must satisfy.

---

## S1: list supports append, prepend, and element access
The list structure provides operations to add elements at the end, add at the beginning, and read by position.

## S2: Empty list has length 0
A newly created list with no elements reports a length of zero.

## S3: append(x, list) produces new list with x at end — original unchanged
append is non-destructive; it returns a new list with x as the final element, leaving the original unmodified.

## S4: list[i] returns element at index i; out-of-bounds returns None/error
Index access for a valid index returns the element; an out-of-bounds index returns None or a documented error rather than undefined behavior.

## S5: list is ordered — elements maintain insertion order
Elements are retrieved in the same order they were inserted; the list does not reorder its contents.
