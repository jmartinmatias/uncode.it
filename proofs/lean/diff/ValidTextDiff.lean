import Uncode.Level0

/-!
Runs the Lean definitions of valid-text (`Uncode.L0.vtValid`, `vtRepaired`, `vtEncoded`) on texts
read from standard input, so that the brick in each language can be compared with the very
definitions its theorems are about. Not a proof.

Run: `lake env lean --run diff/ValidTextDiff.lean < cases.txt` (interpreted, no binary to build).

A line: the code points of one text as decimal numbers with spaces between them (an empty line is
the empty text). Out: `<1 when valid, else 0> | <the code points of the repaired text> | <its bytes>`.
-/

open Uncode.L0

def runCase (line : String) : String :=
  let t := ((line.splitOn " ").filter (· ≠ "")).filterMap String.toNat?
  let nums (xs : List Nat) := " ".intercalate (xs.map toString)
  s!"{if vtValid t then 1 else 0} | {nums (vtRepaired t)} | {nums (vtEncoded t)}"

partial def loop (h : IO.FS.Stream) (o : IO.FS.Stream) : IO Unit := do
  let line ← h.getLine
  if line.isEmpty then return
  o.putStrLn (runCase (String.ofList (line.toList.filter (· ≠ '\n'))))
  loop h o

def main : IO Unit := do
  loop (← IO.getStdin) (← IO.getStdout)
