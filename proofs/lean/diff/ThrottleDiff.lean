import Uncode.Level1

/-!
Runs throttle's Lean definitions (`throttleRun`, `tCalls`, `tOrdered`, and `tStep` with its two parts
`tSettle` and `tApply`) on cases read from standard input, so that throttle in each language can be
compared with the very definitions its theorems are about. Not a proof.

Run: `lake env lean --run diff/ThrottleDiff.lean < cases.txt` (interpreted, no binary to build).

A line: `leading trailing first interval ; event event ...`, the first three 0 or 1. An event is
`x<instant>` (cancel) or `c<instant>:<argument>:<mark>` (call). The mark says what the function does
when it runs with that argument: `c` calls again with 100 more, `x` cancels, `b` cancels and then
calls, anything else nothing the model can see. What the function does becomes an event of the
history, at the instant of the firing. `first` is 1 when an event at the very end of an interval came
before the timer: then the call that found the waiting call came before what that one does as it runs.

Out, between ` ; `: every firing as `argument@instant` or `-`, with ` of ` and the number of calls, and
`+` after the argument when the call fired at once (`tApply`), not when an interval ended; when the
open interval ends after each event, or `-`; the history that was run.
-/

open Uncode.L1

def num (s : String) : Nat := s.toNat?.getD 0

def event (w : String) : Option (TEv Nat × List (Nat × Char)) :=
  match w.toList with
  | 'x' :: t => some (.cancel (num (String.ofList t)), [])
  | 'c' :: rest => match (String.ofList rest).splitOn ":" with
    | [t, a, m] => some (.call (num t) (num a), m.toList.map ((num a, ·)))
    | _ => none
  | _ => none

/-- What the function does when it runs at `t` with argument `a`. -/
def inner (mark : Char) (t a : Nat) : List (TEv Nat) :=
  match mark with
  | 'c' => [.call t (a + 100)]
  | 'x' => [.cancel t]
  | 'b' => [.cancel t, .call t (a + 100)]
  | _ => []

/-- The history with what the function itself did put in, one firing at a time: after the call that
brought the argument and after everything before the firing. -/
def grow (run : List (TEv Nat) → List (Nat × Nat)) (first : Bool) :
    Nat → List (Nat × Char) → List (TEv Nat) → List (TEv Nat)
  | 0, _, evs => evs
  | n + 1, marks, evs =>
    match (run evs).filterMap fun (t, a) => (marks.lookup a).map ((t, a, ·)) with
    | [] => evs
    | (t, a, m) :: _ =>
      let own := evs.findIdx fun | .call _ b => a == b | .cancel _ => false
      let due := evs.findIdx (t ≤ ·.time)
      let due := if first && (evs[due]?.map (·.time)) == some t then due + 1 else due
      let i := max (own + 1) due
      grow run first n (marks.filter (·.1 ≠ a)) (evs.take i ++ inner m t a ++ evs.drop i)

/-- After each event: when the open interval ends, and what the event fired itself (not by `tSettle`). -/
def steps (leading trailing : Bool) (d : Nat) : DState Nat → List (TEv Nat) → List (String × List (Nat × Nat))
  | _, [] => []
  | s, ev :: rest =>
    let next := (tStep leading trailing d s ev).1
    ((next.timer.map toString).getD "-", (tApply leading trailing d (tSettle d ev.time s).1 ev).2)
      :: steps leading trailing d next rest

instance ordered (now : Nat) : (evs : List (TEv Nat)) → Decidable (tOrdered now evs)
  | [] => .isTrue trivial
  | ev :: rest => have := ordered ev.time rest; inferInstanceAs (Decidable (now ≤ ev.time ∧ tOrdered ev.time rest))

def runCase (line : String) : String :=
  match line.splitOn ";" with
  | [head, evs] =>
    match (head.splitOn " ").filterMap String.toNat? with
    | [l, tr, first, d] =>
      let read := (evs.splitOn " ").filterMap event
      let marks := read.flatMap (·.2)
      let run := throttleRun (l == 1) (tr == 1) d
      let evs := grow run (first == 1) marks.length marks (read.map (·.1))
      let fired := run evs
      let steps := steps (l == 1) (tr == 1) d ⟨none, none⟩ evs
      let atOnce := steps.flatMap (·.2)
      if ¬ tOrdered 0 evs then "not in time order" else
      (if fired.isEmpty then "-" else " ".intercalate (fired.map fun (t, a) => toString a ++ (if atOnce.contains (t, a) then "+@" else "@") ++ toString t))
        ++ " of " ++ toString (tCalls evs) ++ " ; " ++ " ".intercalate (steps.map (·.1)) ++ " ; "
        ++ " ".intercalate (evs.map fun | .call t a => "c" ++ toString t ++ ":" ++ toString a | .cancel t => "x" ++ toString t)
    | _ => "bad case"
  | _ => "bad case"

partial def loop (h : IO.FS.Stream) (o : IO.FS.Stream) : IO Unit := do
  let line ← h.getLine
  if line.isEmpty then return
  o.putStrLn (runCase (String.ofList (line.toList.filter (· ≠ '\n'))))
  loop h o

def main : IO Unit := do
  loop (← IO.getStdin) (← IO.getStdout)
