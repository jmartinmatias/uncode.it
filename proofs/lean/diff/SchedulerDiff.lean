import Uncode.Level2

/-!
Runs scheduler's Lean definitions (`scheduleRun`, `repeatTimes`, `repeatTimesImmediate`) on cases read
from standard input, so that scheduler in each language can be compared with the very definitions its
theorems are about. Not a proof.

Run: `lake env lean --run diff/SchedulerDiff.lean < cases.txt` (interpreted, no binary to build).

A line: `form ; cancels ; what the definitions do not know`. The form is `once delay work` (the work is
`v` and its value or `e` and its error), `every interval` or `atonce interval`. The cancels are instants
in time order; a repeating schedule has one. The third part is not read: it is for whoever reads a
difference. Out, for `once`: the outcome, `told` and the instant it settled, `ran` and the instant of each
run (a run takes no time, so a run settles at the instant it began). For the others: `ran` and the instants.
-/

open Uncode.L2

def num (s : String) : Nat := s.toNat?.getD 0

def ran (times : List Nat) : String :=
  "ran " ++ if times.isEmpty then "-" else " ".intercalate (times.map toString)

def work (w : String) : Except Nat Nat :=
  let n := num (String.ofList (w.toList.drop 1))
  if w.startsWith "e" then .error n else .ok n

def showOutcome : Uncode.L1.DeferOutcome Nat Nat → String
  | .value a => "value " ++ toString a
  | .failed e => "failed " ++ toString e
  | .cancelled => "cancelled"

def runCase (line : String) : String :=
  match line.splitOn ";" with
  | form :: cancels :: _ =>
    let cancels := (cancels.splitOn " ").filterMap String.toNat?
    match (form.splitOn " ").filter (· ≠ ""), cancels with
    | ["once", d, w], _ =>
      let r := scheduleRun (num d) (work w) cancels
      showOutcome r.outcome ++ " told " ++ toString r.settledAt ++ " " ++ ran (List.replicate r.runs r.settledAt)
    | ["every", i], [stop] => ran (repeatTimes (num i) stop)
    | ["atonce", i], [stop] => ran (repeatTimesImmediate (num i) stop)
    | _, _ => "bad case"
  | _ => "bad case"

partial def loop (h : IO.FS.Stream) (o : IO.FS.Stream) : IO Unit := do
  let line ← h.getLine
  if line.isEmpty then return
  o.putStrLn (runCase (String.ofList (line.toList.filter (· ≠ '\n'))))
  loop h o

def main : IO Unit := do
  loop (← IO.getStdin) (← IO.getStdout)
