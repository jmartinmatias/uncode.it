# State-Machine — Scenarios

Behavioral scenarios that any implementation of state-machine must satisfy.

---

## S1: Valid transition from current state → new state adopted
Input/Given: Machine in state A; transition "submit" defined from A to B; transition("submit") called.
Expected: Machine transitions to state B; current state is now B.
Must NOT: Stay in state A; transition to an undefined state.

---

## S2: Invalid transition (not defined for current state) → error or rejection
Input/Given: Machine in state A; transition "approve" not defined for state A; transition("approve") called.
Expected: Err or rejection returned; machine remains in state A.
Must NOT: Silently succeed; transition to an undefined or arbitrary state.

---

## S3: on-enter/on-exit hooks fire on transition
Input/Given: State B has an on-enter hook; state A has an on-exit hook; machine transitions from A to B.
Expected: A's on-exit hook fires first, then B's on-enter hook fires.
Must NOT: Skip either hook; fire them in reverse order; fire hooks for states not involved in the transition.

---

## S4: State is always one of the defined states — no undefined intermediate states
Input/Given: A machine defined with states {draft, submitted, approved}; any sequence of valid transitions.
Expected: Current state is always one of {draft, submitted, approved} — never null, undefined, or an unlisted value.
Must NOT: Enter an intermediate state during transition; allow current state to be set to an arbitrary string.

---

## S5: Initial state is defined at construction — machine starts there
Input/Given: Machine constructed with initial state "draft".
Expected: Immediately after construction, current state is "draft".
Must NOT: Start in null or undefined state; require an explicit start() call to set the initial state.
