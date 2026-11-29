import Uncode.Level4

/-!
Runs the task engine's Lean definition (`Uncode.L4.tRunAll`, `Uncode.L4.tAccepted`) on cases read
from standard input, so that the engine in each language can be compared with the very definition
its theorems are about. Not a proof.

Run: `lake env lean --run diff/TaskEngineDiff.lean < cases.txt` (interpreted, no binary to build).

A line: `retries ; step step ...`, a step `<deps>/<fails>` with its dependencies by number joined
by `.` (or `-` for none). Out: `refused`, or the tries in order (`t<i>`), then `|` and each
step's end (`d` completed, `f` failed, `-` never run), then `|` and `ok` or `failed`.
-/

open Uncode.L4

def stepOf (w : String) : Option TEStep :=
  match w.splitOn "/" with
  | [ds, f] =>
    let deps := if ds = "-" then [] else (ds.splitOn ".").filterMap String.toNat?
    f.toNat?.map fun f => ⟨deps, f⟩
  | _ => none

def runCase (line : String) : String :=
  match line.splitOn ";" with
  | [r, steps] =>
    let r := ((r.splitOn " ").filterMap String.toNat?).headD 0
    let ss := ((steps.splitOn " ").filter (· ≠ "")).filterMap stepOf
    if !tAccepted ss then "refused" else
    let (ms, res, st) := tRunAll r ss
    let tries := ms.filterMap fun | .try_ i => some ("t" ++ toString i) | _ => none
    let ends := (List.range ss.length).map fun i =>
      match st i with | .done => "d" | .failed => "f" | .pending => "-"
    ",".intercalate tries ++ "|" ++ String.join ends ++ "|" ++
      (match res with | .ok => "ok" | .failed => "failed" | .blocked => "blocked")
  | _ => "bad case"

partial def loop (h : IO.FS.Stream) (o : IO.FS.Stream) : IO Unit := do
  let line ← h.getLine
  if line.isEmpty then return
  o.putStrLn (runCase (String.ofList (line.toList.filter (· ≠ '\n'))))
  loop h o

def main : IO Unit := do
  loop (← IO.getStdin) (← IO.getStdout)
