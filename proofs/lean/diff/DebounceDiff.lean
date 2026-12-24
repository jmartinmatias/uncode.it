import Uncode.Level1

/-!
Runs debounce's Lean definition (`debounceRun`) on cases read from standard input, so that debounce in
each language can be compared with the very definition its theorems are about. Not a proof.

Run: `lake env lean --run diff/DebounceDiff.lean < cases.txt` (interpreted, no binary to build).

A line: `leading delay ; event event ...`, leading 0 or 1, an event a kind (`c` call, `x` cancel, `f`
flush), its instant, `:` and its argument. Out: every firing as `argument@instant`, or `-`.
-/

open Uncode.L1

def num (s : String) : Nat := s.toNat?.getD 0

def event (w : String) : Option (DEv Nat) :=
  match w.toList with
  | k :: rest => match (String.ofList rest).splitOn ":" with
    | [t, a] => some (match k with | 'c' => .call (num t) (num a) | 'x' => .cancel (num t) | _ => .flush (num t))
    | _ => none
  | [] => none

def runCase (line : String) : String :=
  match line.splitOn ";" with
  | [head, evs] =>
    let nums := (head.splitOn " ").filterMap String.toNat?
    let fired := debounceRun (nums.headD 0 == 1) ((nums.drop 1).headD 0) ((evs.splitOn " ").filterMap event)
    if fired.isEmpty then "-" else " ".intercalate (fired.map fun (t, a) => toString a ++ "@" ++ toString t)
  | _ => "bad case"

partial def loop (h : IO.FS.Stream) (o : IO.FS.Stream) : IO Unit := do
  let line ← h.getLine
  if line.isEmpty then return
  o.putStrLn (runCase (String.ofList (line.toList.filter (· ≠ '\n'))))
  loop h o

def main : IO Unit := do
  loop (← IO.getStdin) (← IO.getStdout)
