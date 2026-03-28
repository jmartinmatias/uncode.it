# How to Open a First Session

> Solved with `pipe(trust, presence, listen, contract, ask, silence, goal)`

A coach meets a new coachee for the first time — the coachee arrives with a rehearsed answer about what they want, and a different, unspoken one underneath.

---

## Step 1: trust — Create the container before anything else

The session cannot begin until the coachee believes this is a safe space. Trust is not assumed — it is built deliberately in the first minutes. Slow down. Make eye contact. Name the fact that this is unusual, voluntary, and confidential. The coach's job here is not to be helpful but to be safe.

```
trust(
  coach → coachee,
  signals: [confidentiality_stated, no_agenda_imposed, unhurried_pace]
)
→ container: open
```

---

## Step 2: presence — Arrive fully, without an agenda

The coach must put down their own hypotheses, models, and desire to look capable. Presence means the coachee is the only thing in the room. This is not technique — it is a precondition. A coach who is half-present will miss the signal that matters most.

```
presence(coach)
→ state: fully_arrived, own_noise: suppressed
```

---

## Step 3: listen — Hear what is said and what is not

The coachee will usually open with a presenting problem — the socially acceptable version of why they are here. Listen to the words. Listen harder to the edges: what do they avoid? What do they rush past? Where does their voice change? The real agenda announces itself in the gaps.

```
listen(
  coachee.opening_statement,
  layers: [content, tone, omission, energy]
)
→ presenting_want: "I want to be a better communicator"
→ signal_beneath: [deflects when asked about team, voice drops on "my manager"]
```

---

## Step 4: contract — Agree on what this is and is not

Before any real work begins, name the structure: how this works, what the coach does, what the coachee is responsible for, what success looks like. A coaching engagement without a contract drifts. The coachee will unconsciously treat the coach as mentor, therapist, or advisor — all of which reduce their agency. The contract prevents this.

```
contract(
  coach, coachee,
  terms: [coachee_owns_agenda, coach_holds_process, confidentiality_scope, session_cadence],
  explicit: true
)
→ engagement: bounded, roles: clear
```

---

## Step 5: ask — Ask what they actually want

After the contract, ask the question the coachee did not expect: not "what do you want to work on" but "what would make this worth the investment of your time, six months from now?" The difference is temporal distance — it bypasses the prepared answer and touches what they actually care about.

```
ask(
  coachee,
  question: "Six months from now, what would need to be true for this to have been worth it?"
)
→ response: [pause, then something unscripted]
```

---

## Step 6: silence — Hold the space after the real answer arrives

When the coachee says the thing they did not plan to say, there will be a moment where they look at the coach, slightly surprised at themselves. Do not fill this. The silence is not empty — it is the coachee catching up to what they just said. The coach who talks here robs the coachee of the discovery.

```
silence(
  duration: until_coachee_moves,
  function: let_the_answer_land
)
→ integration: beginning
```

---

## Step 7: goal — Distill a real goal from what emerged

End the session by naming what you both heard — the real goal, not the presenting one. Make it the coachee's language, not the coach's paraphrase. Ask them to confirm it. This goal becomes the north star for the engagement. Everything else will be navigation.

```
goal(
  source: coachee.unscripted_answer,
  form: specific + owned + motivating,
  confirmed_by: coachee
)
→ engagement_goal: "I want to stop managing by fear and trust my team to lead"
```

---

The first session is not about progress — it is about foundation. The coach who tries to do real work before trust is established will get surface-level material. The coach who holds the container long enough for the real goal to surface has done the most important work of the entire engagement in the first hour.
