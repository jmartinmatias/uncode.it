import Uncode.Level1

/-!
Runs defer's Lean definition (`deferRun`, and through it `deferOutcomeOf`) on cases read from standard
input, so that defer in each language can be compared with the very definition its theorems are about.
Not a proof.

Run: `lake env lean --run diff/DeferDiff.lean < cases.txt` (interpreted, no binary to build).

A line: pieces of work between `;`, each `start delay given takes leaves heard work cancel cancel ...`.
The work is `v` and its value or `e` and its error. The delay is in ticks; the cancels are in half ticks
after the start, `o` before one that the work makes itself. The definition is run on half ticks, once
for each piece of work. It does not know the start, how the delay was given, the time the work takes, or
the waiter that leaves. Out: for each piece of work the outcome (`v` value, `e` error, `x` cancelled; `?`
when nobody ever asks: heard is `no`), `@`, the tick the promise settled (`?` unless heard is `now`), and
the ticks the work ran at, or `-`.
-/

open Uncode.L1

def num (s : String) : Nat := s.toNat?.getD 0

def rest (s : String) : String := String.ofList (s.toList.drop 1)

def cancelAt (w : String) : Nat := if w.startsWith "o" then num (rest w) else num w

def showOutcome : DeferOutcome Nat Nat → String
  | .value a => "v" ++ toString a
  | .failed e => "e" ++ toString e
  | .cancelled => "x"

def runWork (text : String) : String :=
  match (text.splitOn " ").filter (· ≠ "") with
  | _start :: delay :: _given :: _takes :: _leaves :: heard :: work :: cancels =>
    let end' : Except Nat Nat := if work.startsWith "e" then .error (num (rest work)) else .ok (num (rest work))
    let r := deferRun (2 * num delay) end' (cancels.map cancelAt)
    let tick := toString (r.settledAt / 2)
    let ran := if r.runs = 0 then "-" else ",".intercalate (List.replicate r.runs tick)
    (if heard == "no" then "?" else showOutcome r.outcome) ++ "@" ++ (if heard == "now" then tick else "?") ++ " ran " ++ ran
  | _ => "bad case"

partial def loop (h : IO.FS.Stream) (o : IO.FS.Stream) : IO Unit := do
  let line ← h.getLine
  if line.isEmpty then return
  o.putStrLn (" ; ".intercalate (((String.ofList (line.toList.filter (· ≠ '\n'))).splitOn ";").map runWork))
  loop h o

def main : IO Unit := do
  loop (← IO.getStdin) (← IO.getStdout)
