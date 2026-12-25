import Uncode.Level2

/-!
Runs the emitter's Lean definitions (`eOn`, `eOff`, `eCalled`, `eAfter`, `eCalledAll`, `wCalled`) on
cases read from standard input, so that the emitter in each language can be compared with the very
definitions its theorems are about. Not a proof.

Run: `lake env lean --run diff/EmitterDiff.lean < cases.txt` (interpreted, no binary to build).

A line: `wild ; budgets ; script|script|... ; op op ...`. `wild` is 1 when some listen to every event.
Listener function number f does its script the first `budget` times it is called. An op, or a step of
a script: `+fe` function f listens to event e, `1fe` once only, `-i` take out subscription i (they are
numbered as they are made), `xfe` take out function f from event e, `Xe` take out everyone of e, `C`
take out everyone, `?e` how many listen to e, `>e` emit e with its number, `~e` with no data, `0e` with
null, `!` throw. The event `*` in a subscription is every event.
Out: `f=d` function f was told d, `f*e=d` a listener of every event was told e and d, `?e=n` a count,
`!f` the error of f was told, and after `/` the functions called when, at the end, every event is
emitted twice.

What a listener does while it is called is outside the definitions. Here, too, who is told is
`eCalled` (or `wCalled`) of the list as it stood when the emit started, and each thing a listener does
is one of the definitions on the list as it stands. The driver adds one rule, which is not the model's:
when a listener has something to do, a once-only one is taken out (`eOff`) at its own turn, and is passed
over when an emit from inside has already told it. SPEC.md says "Listen once, then auto-unsubscribe"; that
it is at its own turn is how the code does it. When nobody has anything to do, who is left is `eAfter`.
-/

open Uncode.L2

/-- An event, or `none` for every event. -/
abbrev Ev := Option Nat

inductive Act
  | on (f : Nat) (e : Ev) (once : Bool)
  | off (i : Nat)
  | offFn (f : Nat) (e : Ev)
  | offAll (e : Ev)
  | clear
  | count (e : Ev)
  | emit (e : Nat) (data : Char)
  | fail

structure Case where
  wild : Bool
  scripts : Array (List Act)

structure St where
  s : List (Listener Ev) := []
  made : Array (Nat × Listener Ev) := #[]  -- every subscription made, with its function
  budget : Array Nat
  told : List Nat := []
  emits : Nat := 0
  out : Array String := #[]

def digit (c : Char) : Nat := c.toNat - '0'.toNat
def evOf (c : Char) : Ev := if c = '*' then none else some (digit c)
def showEv : Ev → String | none => "*" | some e => toString e

def actOf (w : String) : Act :=
  match w.toList with
  | ['+', f, e] => .on (digit f) (evOf e) false
  | ['1', f, e] => .on (digit f) (evOf e) true
  | ['x', f, e] => .offFn (digit f) (evOf e)
  | ['X', e] => .offAll (evOf e)
  | ['?', e] => .count (evOf e)
  | ['!'] => .fail
  | ['C'] => .clear
  | '-' :: i => .off ((String.ofList i).toNat?.getD 0)
  | [k, e] => .emit (digit e) k
  | _ => .clear

def who (c : Case) (s : List (Listener Ev)) (e : Nat) : List Nat :=
  if c.wild then wCalled (s.map fun l => ⟨l.id, l.event⟩) e else eCalled s (some e)

def after (c : Case) (s : List (Listener Ev)) (e : Nat) : List (Listener Ev) :=
  if c.wild then eAfter (eAfter s (some e)) none else eAfter s (some e)

def fnOf (st : St) (id : Nat) : Nat := (st.made[id]?.map (·.1)).getD 0
def isOnce (st : St) (id : Nat) : Bool := (st.made[id]?.map (·.2.once)).getD false
def isWild (st : St) (id : Nat) : Bool := (st.made[id]?.map (·.2.event.isNone)).getD false

/-- Nothing in what this listener does next touches the emitter. -/
def idle (c : Case) (st : St) (id : Nat) : Bool :=
  let f := fnOf st id
  st.budget[f]! = 0 || c.scripts[f]!.all fun a => match a with | .fail => true | _ => false

mutual

/-- Listener `id` is called for event `e` with `d`: it writes that down and does its script. -/
partial def call (c : Case) (e : Nat) (d : String) (st : St) (id : Nat) : St :=
  let f := fnOf st id
  let st := { st with
    told := id :: st.told
    out := st.out.push (if isWild st id then s!"{f}*{e}={if d = "z" then "n" else d}" else s!"{f}={d}") }
  if st.budget[f]! = 0 then st
  else script c f c.scripts[f]! { st with budget := st.budget.set! f (st.budget[f]! - 1) }

partial def script (c : Case) (f : Nat) : List Act → St → St
  | [], st => st
  | .fail :: _, st => { st with out := st.out.push s!"!{f}" }
  | a :: as, st => script c f as (act c st a)

partial def emit (c : Case) (e : Nat) (d : String) (st : St) : St :=
  let ids := who c st.s e
  if ids.all (idle c st) then { ids.foldl (call c e d) st with s := after c st.s e }
  else ids.foldl (init := st) fun st id =>
    if isOnce st id && st.told.contains id then st
    else call c e d (if isOnce st id then { st with s := eOff st.s id } else st) id

partial def act (c : Case) (st : St) : Act → St
  | .on f e once =>
    let l : Listener Ev := ⟨st.made.size, e, once⟩
    { st with s := eOn st.s l, made := st.made.push (f, l) }
  | .off i => { st with s := eOff st.s i }
  | .offFn f e => { st with s := ((eCalled st.s e).filter (fnOf st · = f)).foldl eOff st.s }
  | .offAll e => { st with s := (eCalled st.s e).foldl eOff st.s }
  | .clear => { st with s := [] }
  | .count e => { st with out := st.out.push s!"?{showEv e}={(eCalled st.s e).length}" }
  | .emit e k =>
    let d := match k with | '>' => toString st.emits | '~' => "n" | _ => "z"
    emit c e d { st with emits := st.emits + 1 }
  | .fail => st

end

def everyEventTwice : List Nat := [0, 1, 2, 3, 4, 0, 1, 2, 3, 4]

/-- At the end: who is called when every event is emitted twice and nobody does anything. -/
def rollCall (c : Case) (s : List (Listener Ev)) : List Nat :=
  if c.wild then (everyEventTwice.foldl (fun (out, s) e => (out ++ who c s e, after c s e)) ([], s)).1
  else eCalledAll s (everyEventTwice.map some)

def words (s : String) : List String := (s.splitOn " ").filter (· ≠ "")

def runCase (line : String) : String :=
  match line.splitOn ";" with
  | [wild, budgets, scripts, ops] =>
    let c : Case := ⟨words wild == ["1"], ((scripts.splitOn "|").map fun s => (words s).map actOf).toArray⟩
    let st := ((words ops).map actOf).foldl (act c) { budget := ((words budgets).filterMap String.toNat?).toArray }
    " ".intercalate st.out.toList ++ " / " ++ " ".intercalate ((rollCall c st.s).map fun i => toString (fnOf st i))
  | _ => "bad case"

partial def loop (h : IO.FS.Stream) (o : IO.FS.Stream) : IO Unit := do
  let line ← h.getLine
  if line.isEmpty then return
  o.putStrLn (runCase (String.ofList (line.toList.filter (· ≠ '\n'))))
  loop h o

def main : IO Unit := do
  loop (← IO.getStdin) (← IO.getStdout)
