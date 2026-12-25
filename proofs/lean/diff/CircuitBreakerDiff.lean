import Uncode.Level2

/-!
Runs the circuit breaker's Lean definitions (`bStart`, `bTick`, `bRecord`, `bCall`, `bReset`, `bSound`,
`bFailures`) on cases read from standard input, so that the breaker in each language can be compared
with the very definitions its theorems are about. Not a proof.

Run: `lake env lean --run diff/CircuitBreakerDiff.lean < cases.txt` (interpreted, no binary to build).

A line is one of two forms.
`r failMax succMax wait listener ; event event ...` is a run. The listener is 0 (there is none), 1 (it is
told of each change), 2 (it is told, and looks at the breaker) or 3 (it is told, and calls: a call that
works when told of half-open, one that fails when told of closed, both with the number 0). An event is a kind, its instant, `:`
and a number that names the call:
  `o` a call that works, `x` a call that fails, both over at once (`bCall`);
  `b` a call begins and stays out (`bTick`), `g` it ends well, `f` it ends badly (`bRecord`, at the end);
  `l` somebody looks (`bTick`); `r` reset (`bReset`);
  `p` somebody forces it open, unless it is open already (`bReset`, then `bRecord` with a limit of 1).
`n failMax succMax wait before ; t t ...` is failures in a row: `before` of them at 0, then one at each
instant (`bFailures`).

Out, for a run, what happened in order: `closed>open@5` the listener is told, `(open)` what it sees when
it looks, `run7` the work of call 7 runs, `ok7` or `err7` what the caller gets back, `no7` it is refused,
`[closed:2]` or `[half-open+1]` what `l` sees. `:2` is the count of failures, `+1` that
of good trials. A count of 0 is left out, except the failures while closed and the good trials while
half-open. `!` follows when `bSound` does not hold. After ` | `: how many calls were refused because a trial was out, how many results landed on
an open breaker, and how many others came too late to count. For failures in a row, only the state at
the end.

The definitions have one call at a time. For calls out side by side this driver adds the two rules
SPEC.md has for them and the model has not: in half-open one trial at a time, and a call that began
before the state changed is passed on and not counted. `counts` below is that. It is emptied by every
reset, also of a closed breaker, of which SPEC.md does not speak. A result that lands on an open breaker
needs no added rule: `bRecord` itself says that nothing changes.
-/

open Uncode.L2

def num (s : String) : Nat := s.toNat?.getD 0

instance (failMax : Nat) (s : BState) : Decidable (bSound failMax s) := by unfold bSound; infer_instance

structure Setup where
  failMax : Nat
  succMax : Nat
  wait : Nat
  listener : Nat

structure Run where
  s : BState := bStart
  /-- Calls that are out. -/
  out : List Nat := []
  /-- Those of them that began in the present state: only these are recorded when they end. -/
  counts : List Nat := []
  log : List String := []
  refusedForTrial : Nat := 0
  onOpen : Nat := 0
  tooLate : Nat := 0

instance : Inhabited Run := ⟨{}⟩

def Run.say (r : Run) (w : String) : Run := { r with log := w :: r.log }

def modeName : BMode → String
  | .closed => "closed"
  | .opened => "open"
  | .halfOpen => "half-open"

def seen (failMax : Nat) (s : BState) : String :=
  modeName s.mode ++ (if s.mode = .closed ∨ s.failures ≠ 0 then ":" ++ toString s.failures else "")
    ++ (if s.mode = .halfOpen ∨ s.successes ≠ 0 then "+" ++ toString s.successes else "")
    ++ (if bSound failMax s then "" else "!")

/-- A trial is out: calls that count are out, and the state is half-open. -/
def Run.trialOut (r : Run) : Bool := r.s.mode = .halfOpen && !r.counts.isEmpty

def Run.refuse (r : Run) (n : Nat) (forTrial : Bool) : Run :=
  let r := r.say ("no" ++ toString n)
  if forTrial then { r with refusedForTrial := r.refusedForTrial + 1 } else r

def outcome (ok : Bool) (n : Nat) : String := (if ok then "ok" else "err") ++ toString n

mutual

/-- The breaker goes to state `s'` at `t`. A change is told. A listener that looks at the breaker sees it
as anybody would: with `bTick`, which may be a change again. A listener that calls makes call 0. -/
partial def Run.go (r : Run) (c : Setup) (t : Nat) (s' : BState) : Run :=
  if s'.mode = r.s.mode then { r with s := s' }
  else
    let told := modeName r.s.mode ++ ">" ++ modeName s'.mode ++ "@" ++ toString t
    let r := { r with s := s', counts := [] }
    let r := if c.listener = 0 then r else r.say told
    match c.listener, s'.mode with
    | 2, _ =>
      let r := r.go c t (bTick c.wait t r.s)
      r.say ("(" ++ seen c.failMax r.s ++ ")")
    | 3, .halfOpen => r.call c t 0 true
    | 3, .closed => r.call c t 0 false
    | _, _ => r

/-- A call over at once. -/
partial def Run.call (r : Run) (c : Setup) (t n : Nat) (ok : Bool) : Run :=
  let r := r.go c t (bTick c.wait t r.s)
  let (after, ran) := bCall c.failMax c.succMax c.wait t r.s ok
  if r.trialOut then r.refuse n true
  else if ran then ((r.say ("run" ++ toString n)).go c t after).say (outcome ok n)
  else r.refuse n false

end

/-- A call begins and stays out. It is let in when `bCall` would run it. -/
def Run.begin (r : Run) (c : Setup) (t n : Nat) : Run :=
  let r := r.go c t (bTick c.wait t r.s)
  let ran := (bCall c.failMax c.succMax c.wait t r.s true).2
  if r.trialOut then r.refuse n true
  else if ran then { r.say ("run" ++ toString n) with out := n :: r.out, counts := n :: r.counts }
  else r.refuse n false

/-- A call that is out ends. One that was refused is not out: then nothing happens. -/
def Run.finish (r : Run) (c : Setup) (t n : Nat) (ok : Bool) : Run :=
  if !r.out.contains n then r
  else
    let began := r.counts.contains n
    let r := { r with out := r.out.erase n, counts := r.counts.erase n }
    let r := if r.s.mode = .opened then { r with onOpen := r.onOpen + 1 } else if began then r else { r with tooLate := r.tooLate + 1 }
    let r := if began || r.s.mode = .opened then r.go c t (bRecord c.failMax c.succMax t r.s ok) else r
    r.say (outcome ok n)

def Run.event (c : Setup) (r : Run) (w : String) : Run :=
  match w.toList with
  | k :: rest => match (String.ofList rest).splitOn ":" with
    | [t, n] =>
      let (t, n) := (num t, num n)
      match k with
      | 'o' => r.call c t n true
      | 'x' => r.call c t n false
      | 'b' => r.begin c t n
      | 'g' => r.finish c t n true
      | 'f' => r.finish c t n false
      | 'r' => { r.go c t (bReset r.s) with counts := [] }
      | 'p' =>
        let r := r.go c t (bTick c.wait t r.s)
        if r.s.mode = .opened then r else r.go c t (bRecord 1 c.succMax t (bReset r.s) false)
      | _ =>
        let r := r.go c t (bTick c.wait t r.s)
        r.say ("[" ++ seen c.failMax r.s ++ "]")
    | _ => r.say "bad event"
  | [] => r

def runCase (line : String) : String :=
  match line.splitOn ";" with
  | [head, rest] =>
    let words := rest.splitOn " " |>.filter (· ≠ "")
    match head.splitOn " " |>.filter (· ≠ "") with
    | ["r", f, s, w, l] =>
      let c : Setup := ⟨num f, num s, num w, num l⟩
      let r := words.foldl (Run.event c) {}
      " ".intercalate r.log.reverse ++ " | " ++ " ".intercalate ([r.refusedForTrial, r.onOpen, r.tooLate].map toString)
    | ["n", f, s, w, before] =>
      let (f, s, w) := (num f, num s, num w)
      -- `bFailures` asks for the instant of a call by how many calls come after it
      let later := (words.map num).reverse
      let had := bFailures f s w (fun _ => 0) (num before) bStart
      "[" ++ seen f (bFailures f s w (fun i => later.getD i 0) later.length had) ++ "] | 0 0 0"
    | _ => "bad case | 0 0 0"
  | _ => "bad case | 0 0 0"

partial def loop (h : IO.FS.Stream) (o : IO.FS.Stream) : IO Unit := do
  let line ← h.getLine
  if line.isEmpty then return
  o.putStrLn (runCase (String.ofList (line.toList.filter (· ≠ '\n'))))
  loop h o

def main : IO Unit := do
  loop (← IO.getStdin) (← IO.getStdout)
