import Uncode.Level3

/-!
Runs the pipeline's Lean definition (`Uncode.L3.pRun`) on cases read from standard input, so that
the pipeline in each language can be compared with the very definition its theorems are about. Not
a proof.

Run: `lake env lean --run diff/PipelineDiff.lean < cases.txt` (interpreted, no binary to build).

A line: `input ; stage stage ...`, a stage `<fails>,<add>,<retry>,<v|x>,<r|n>`: its function fails
`fails` times before it adds `add` to its input, it may be retried `retry` times, its validation
passes (`v`) or not (`x`), it has a rollback (`r`) or not (`n`). Out: `ok<v>` or
`err<stage>@<input>`, then `/` and the marks: `s<i>` stage i started, `t<i>` its function was
tried, `d<i>` it completed, `u<i>` its rollback ran.
-/

open Uncode.L3

def pStage (w : String) : Option PStage :=
  match w.splitOn "," with
  | [f, a, r, v, b] =>
    match f.toNat?, a.toNat?, r.toNat? with
    | some f, some a, some r => some ⟨f, a, r, v == "v", b == "r"⟩
    | _, _, _ => none
  | _ => none

def mark : PMark → String
  | .start i => "s" ++ toString i
  | .try_ i => "t" ++ toString i
  | .done i => "d" ++ toString i
  | .undo i => "u" ++ toString i

def runCase (line : String) : String :=
  match line.splitOn ";" with
  | [head, stages] =>
    let x := ((head.splitOn " ").filterMap String.toNat?).headD 0
    let ps := ((stages.splitOn " ").filter (· ≠ "")).filterMap pStage
    let (r, marks) := pRun ps 0 x []
    (match r with
     | .ok v => "ok" ++ toString v
     | .err i y => "err" ++ toString i ++ "@" ++ toString y) ++ "/" ++ ",".intercalate (marks.map mark)
  | _ => "bad case"

partial def loop (h : IO.FS.Stream) (o : IO.FS.Stream) : IO Unit := do
  let line ← h.getLine
  if line.isEmpty then return
  o.putStrLn (runCase (String.ofList (line.toList.filter (· ≠ '\n'))))
  loop h o

def main : IO Unit := do
  loop (← IO.getStdin) (← IO.getStdout)
