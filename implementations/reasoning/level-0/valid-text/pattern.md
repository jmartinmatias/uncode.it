---
reviewed: 2026-12-07
---

# Valid Text — Reasoning Pattern

## Pattern
Before you rely on a piece of input, ask whether it is well formed at all, and decide in one place what is done with input that is not: refuse it, or repair it in one fixed way.

## Structure
```
Given: [something received: a form, a name, a message]
Apply: [one test of "is this well formed?", and one fixed repair for what is not]
Yield: [a yes or no, and a repaired form that always passes the test]
```

## When to Use
- When the same input passes through several hands and each would otherwise mend it in its own way
- When two things that look the same after mending must not be taken for one another
- When a record must mean the same to everyone who reads it later

## How It Works
1. Say exactly what well formed means, so that anyone can check it
2. Fix one repair, and make sure that what it gives is well formed and that it leaves well-formed input alone
3. Know that repair loses information: two different broken inputs can mend to the same thing
4. Where that loss matters (a signed record, a key), refuse instead of repairing

## Example
A registry receives names typed on old terminals. Some arrive with a character the system cannot show, and each clerk used to replace it with whatever seemed right. The registry fixes one rule: every such character becomes the same mark. "Garc?a" and "Garc#a" now both read "Garc�a", which is consistent, and for the same reason the registry refuses to open a new file under a name that needed mending: two people could end up with one file.

## Failure Modes
- Each place mending in its own way: the same input ends up as three different things
- Mending in pieces: half of a pair mended here and the other half there gives a different result from mending the whole
- Forgetting that mending merges: treating two inputs as different when, once mended, they are the same
- Checking only the surface: the broken part sits inside a list inside a list
- Looking only so far down and taking the rest on trust: what is too deep to check is refused, not passed

## Composes With
- **hash**: the fingerprint is taken of the repaired form, so a text and its repair have one fingerprint
- **equals**: among well-formed inputs, the same written form means the same input
- **not**: "not well formed" is the question a record asks before it lets anything in
