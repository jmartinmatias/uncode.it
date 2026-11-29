import Uncode.Level3

/-!
Runs the middleware's Lean definition (`Uncode.L3.mwRun`) on cases read from standard input, so
that the middleware in each language can be compared with the very definition its theorems are
about. Not a proof.

Run: `lake env lean --run diff/MiddlewareDiff.lean < cases.txt` (interpreted, no binary to build).

A line: `input ; layer layer ...`, outermost first, a layer `p<a>,<b>` (pass on: input + a on the
way in, output + b on the way out), `s<v>` (stop and answer v), `f` (fail before calling the next),
`F<a>` (call the next with input + a, then fail). Out: the answer (`v<n>` or `err`), then `/` and
the marks, `e<k>` when layer k was entered and `l<k>` when it was left normally.
-/

open Uncode.L3

def mwPlan (w : String) : Option MPlan :=
  match w.toList with
  | ['f'] => some .failBefore
  | 'F' :: a => (String.ofList a).toNat?.map MPlan.failAfter
  | 's' :: v => (String.ofList v).toNat?.map MPlan.stop
  | 'p' :: ab => match ((String.ofList ab).splitOn ",").filterMap String.toNat? with
    | [a, b] => some (.pass a b)
    | _ => none
  | _ => none

def mark : MMark → String
  | .enter k => "e" ++ toString k
  | .leave k => "l" ++ toString k

def runCase (line : String) : String :=
  match line.splitOn ";" with
  | [head, layers] =>
    let x := ((head.splitOn " ").filterMap String.toNat?).headD 0
    let ps := ((layers.splitOn " ").filter (· ≠ "")).filterMap mwPlan
    let (r, marks) := mwRun ps 0 x
    (match r with | some v => "v" ++ toString v | none => "err") ++ "/" ++ ",".intercalate (marks.map mark)
  | _ => "bad case"

partial def loop (h : IO.FS.Stream) (o : IO.FS.Stream) : IO Unit := do
  let line ← h.getLine
  if line.isEmpty then return
  o.putStrLn (runCase (String.ofList (line.toList.filter (· ≠ '\n'))))
  loop h o

def main : IO Unit := do
  loop (← IO.getStdin) (← IO.getStdout)
