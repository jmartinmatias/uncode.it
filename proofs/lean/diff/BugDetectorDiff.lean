import Uncode.Level4

/-!
Runs the bug-detector's Lean definition (`Uncode.L4.bStep`) on cases read from standard input, so
that the bug detector in each language can be compared with the very definition its theorems are
about. Not a proof.

Run: `lake env lean --run diff/BugDetectorDiff.lean < cases.txt` (interpreted, no binary to build).

A line: `<cooldown> <threshold> <reset> <recover> ; <rules> ; <probes>`. A rule is a severity (`i`,
`w`, `c`) and a mode: `p` (plain), `cN` (N in a row) or `wS.T` (T among the last S). A probe is
`<time>:e` (the probe fails) or `<time>:<bits>` (rule i sees an anomaly when bit i is 1). Out, per
probe: `-` when nothing was probed, else `<alerts>/<recoveries>/<health>`, rules by index.
-/

open Uncode.L4

def sevOf : Char → BSev
  | 'c' => .critical
  | 'w' => .warn
  | _ => .info

def ruleOf (s : String) : Option BRule :=
  match s.toList with
  | sv :: 'p' :: _ => some ⟨sevOf sv, .plain⟩
  | sv :: 'c' :: n => (String.ofList n).toNat?.map fun n => ⟨sevOf sv, .consec n⟩
  | sv :: 'w' :: n => match (String.ofList n).splitOn "." with
    | [a, b] => match a.toNat?, b.toNat? with
      | some a, some b => some ⟨sevOf sv, .window a b⟩
      | _, _ => none
    | _ => none
  | _ => none

def words (s : String) : List String := (s.splitOn " ").filter (· ≠ "")

def healthName : BHealth → String
  | .healthy => "healthy" | .degraded => "degraded" | .critical => "critical" | .dead => "dead"

def csv (xs : List Nat) : String := ",".intercalate (xs.map toString)

def runOps (c : BCfg) : BSt → List String → List String
  | _, [] => []
  | st, w :: ws =>
    match w.splitOn ":" with
    | [t, r] =>
      let rd := if r = "e" then none else some (r.toList.map (· == '1'))
      let (st', o) := bStep c st t.toNat! rd
      (if o.probed then s!"{csv o.alerts}/{csv o.recovered}/{healthName st'.health}" else "-") :: runOps c st' ws
    | _ => "?" :: runOps c st ws

def runCase (line : String) : String :=
  match line.splitOn ";" with
  | [head, rs, ps] =>
    match (words head).filterMap String.toNat? with
    | [cd, th, re, rc] =>
      let c : BCfg := ⟨(words rs).filterMap ruleOf, cd, th, re, rc⟩
      " ".intercalate (runOps c (bStart c) (words ps))
    | _ => "bad case"
  | _ => "bad case"

partial def loop (h : IO.FS.Stream) (o : IO.FS.Stream) : IO Unit := do
  let line ← h.getLine
  if line.isEmpty then return
  o.putStrLn (runCase (String.ofList (line.toList.filter (· ≠ '\n'))))
  loop h o

def main : IO Unit := do
  loop (← IO.getStdin) (← IO.getStdout)
