import Uncode.Level4

/-!
Runs the keeper's Lean definition of taking slips in (`Uncode.L4.kIngest`) on cases read from
standard input, so that `ingest` in each language can be compared with the very definition its
theorems are about. Not a proof.

Run: `lake env lean --run diff/SlipsDiff.lean < cases.txt` (interpreted, no binary to build).

A line: inboxes separated by `|`, each the slips found in the inbox at one ingest, in the order the
code reads them (by file name), a slip being a number. Out, for each ingest, the slips the log
holds afterwards, in order, joined with commas (`-` for none).
-/

open Uncode.L4

def runCase (line : String) : String :=
  let batches := (line.splitOn "|").map fun b => ((b.splitOn " ").filter (· ≠ "")).filterMap String.toNat?
  let (_, out) := batches.foldl (fun (acc : List Nat × List String) inbox =>
    let log' := kIngest acc.1 inbox
    (log', acc.2 ++ [if log'.isEmpty then "-" else ",".intercalate (log'.map toString)])) ([], [])
  " ".intercalate out

partial def loop (h : IO.FS.Stream) (o : IO.FS.Stream) : IO Unit := do
  let line ← h.getLine
  if line.isEmpty then return
  o.putStrLn (runCase (String.ofList (line.toList.filter (· ≠ '\n'))))
  loop h o

def main : IO Unit := do
  loop (← IO.getStdin) (← IO.getStdout)
