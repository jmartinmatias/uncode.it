import Uncode.Level3

/-!
Runs the store's Lean definition of history, undo and redo (`Uncode.L3.sSet`, `sUndo`, `sRedo`) on
cases read from standard input, so that the store in each language can be compared with the very
definition its theorems are about. Not a proof.

Run: `lake env lean --run diff/StoreDiff.lean < cases.txt` (interpreted, no binary to build).

A line: `limit init ; op op ...`, an op `s<v>` (set), `u` (undo) or `r` (redo). Out, for each op:
the state, then `/` and how many times subscribers have been told so far (a set always tells; an
undo or redo tells when it moves).
-/

open Uncode.L3

def runCase (line : String) : String :=
  match line.splitOn ";" with
  | [head, ops] =>
    match (head.splitOn " ").filterMap String.toNat? with
    | [cap, init] =>
      let words := (ops.splitOn " ").filter (· ≠ "")
      let (_, _, out) := words.foldl (fun (acc : SHist × Nat × List String) w =>
        let (h, told, out) := acc
        let (h', told') : SHist × Nat :=
          match w.toList with
          | 's' :: v => (sSet cap h ((String.ofList v).toNat?.getD 0), told + 1)
          | ['u'] => let h' := sUndo h; (h', if h'.idx = h.idx then told else told + 1)
          | ['r'] => let h' := sRedo h; (h', if h'.idx = h.idx then told else told + 1)
          | _ => (h, told)
        (h', told', out ++ [toString (sState h') ++ "/" ++ toString told'])) (sNew init, 0, [])
      " ".intercalate out
    | _ => "bad case"
  | _ => "bad case"

partial def loop (h : IO.FS.Stream) (o : IO.FS.Stream) : IO Unit := do
  let line ← h.getLine
  if line.isEmpty then return
  o.putStrLn (runCase (String.ofList (line.toList.filter (· ≠ '\n'))))
  loop h o

def main : IO Unit := do
  loop (← IO.getStdin) (← IO.getStdout)
