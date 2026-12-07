import Uncode.Level4

/-!
Runs the bug-detector's Lean definition (`Uncode.L4.bStep`) on cases read from standard input, so
that the bug detector in each language can be compared with the very definition its theorems are
about. Not a proof.

Run: `lake env lean --run diff/BugDetectorDiff.lean < cases.txt` (interpreted, no binary to build).

A line: `<cooldown> <threshold> <reset> <recover> ; <rules> ; <probes>`. A rule is a severity (`i`,
`w`, `c`) and a mode: `p` (plain), `cN` (N in a row) or `wS.T` (T among the last S). A probe is
`<time>:e` (the probe fails) or `<time>:<bits>` (rule i sees an anomaly when bit i is 1): one whole
check (`bStep`). Out, per probe: `-` when nothing was probed, else `<alerts>/<recoveries>/<health>`,
rules by index.

Checks that overlap (7 Dec 2026): `<time>:?` is a check that asks to probe (`bAsk`) and whose probe
stays out; out `+` when it may probe, `-` when it is refused. `!<k>:e` or `!<k>:<bits>` lands the
result of one of the probes still out: the k-th modulo how many are out, counted from 0 in the
order they asked (`bLand`); out as for a whole check, or `.` when no probe is out. The line ends with ` #<a>,<b>`: how many checks were refused because the trial was
out though the reset had passed, and how many results landed on an open circuit without being the
trial's.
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

def readingOf (r : String) : Option (List Bool) := if r = "e" then none else some (r.toList.map (· == '1'))

def said (st : BSt) (o : BOut) : String :=
  if o.probed then s!"{csv o.alerts}/{csv o.recovered}/{healthName st.health}" else "-"

/-- `out`: the probes still out, each with the time it asked at and whether it is the trial. -/
def runOps (c : BCfg) : BSt → List (Nat × Bool) → Nat → Nat → List String → List String
  | _, _, a, b, [] => [s!"#{a},{b}"]
  | st, out, a, b, w :: ws =>
    match w.splitOn ":" with
    | [t, r] =>
      if t.startsWith "!" then
        let k := (t.drop 1).toNat! % out.length
        match out[k]? with
        | some (t0, trial) =>
          let (st', o) := bLand c st trial t0 (readingOf r)
          said st' o :: runOps c st' (out.eraseIdx k) a (if st.isOpen && !trial then b + 1 else b) ws
        | none => "." :: runOps c st out a b ws
      else if r = "?" then
        let (st', go) := bAsk st t.toNat!
        if go then "+" :: runOps c st' (out ++ [(t.toNat!, st.isOpen)]) a b ws
        else "-" :: runOps c st' out (if st.trying && decide (st.reopenAt ≤ t.toNat!) then a + 1 else a) b ws
      else
        let (st', o) := bStep c st t.toNat! (readingOf r)
        said st' o :: runOps c st' out (if st.trying && decide (st.reopenAt ≤ t.toNat!) then a + 1 else a) b ws
    | _ => "?" :: runOps c st out a b ws

def runCase (line : String) : String :=
  match line.splitOn ";" with
  | [head, rs, ps] =>
    match (words head).filterMap String.toNat? with
    | [cd, th, re, rc] =>
      let c : BCfg := ⟨(words rs).filterMap ruleOf, cd, th, re, rc⟩
      " ".intercalate (runOps c (bStart c) [] 0 0 (words ps))
    | _ => "bad case"
  | _ => "bad case"

partial def loop (h : IO.FS.Stream) (o : IO.FS.Stream) : IO Unit := do
  let line ← h.getLine
  if line.isEmpty then return
  o.putStrLn (runCase (String.ofList (line.toList.filter (· ≠ '\n'))))
  loop h o

def main : IO Unit := do
  loop (← IO.getStdin) (← IO.getStdout)
