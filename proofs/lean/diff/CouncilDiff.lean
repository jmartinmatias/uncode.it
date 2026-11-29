import Uncode.Level6

/-!
Runs the council's Lean definition (`Uncode.L6.coOverall`, `coNum`, `coDen`, `coFailing`) on cases
read from standard input, so that the council in each language can be compared with the very
definition its theorems are about. Not a proof.

Run: `lake env lean --run diff/CouncilDiff.lean < cases.txt` (interpreted, no binary to build).

A line: `<aggregate threshold> <unanimous 0|1> ; <members>`, all in hundredths. A member is
`<raw>:<weight>:<threshold>`, the raw score a whole number (possibly below 0 or above 100), `n` (the
evaluator gives NaN, which scores 0) or `e` (the evaluator fails). Out: `<pass> <weighted sum> <weights> | <failing members>`.
-/

open Uncode.L6

def words (s : String) : List String := (s.splitOn " ").filter (· ≠ "")

def memberOf (s : String) : CoMember :=
  match s.splitOn ":" with
  | [r, w, t] => ⟨if r = "e" then .fail else if r = "n" then .val 0 else .val (r.toInt?.getD 0), w.toNat!, t.toNat!⟩
  | _ => ⟨.fail, 0, 0⟩

def runCase (line : String) : String :=
  match line.splitOn ";" with
  | [head, ms] =>
    match words head with
    | [thr, u] =>
      let members := (words ms).map memberOf
      let c : CoCfg := ⟨members, thr.toNat!, u = "1"⟩
      s!"{coOverall c} {coNum members} {coDen members} | {",".intercalate ((coFailing members).map toString)}"
    | _ => "bad case"
  | _ => "bad case"

partial def loop (h : IO.FS.Stream) (o : IO.FS.Stream) : IO Unit := do
  let line ← h.getLine
  if line.isEmpty then return
  o.putStrLn (runCase (String.ofList (line.toList.filter (· ≠ '\n'))))
  loop h o

def main : IO Unit := do
  loop (← IO.getStdin) (← IO.getStdout)
