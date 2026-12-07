import Uncode.Level9

/-!
Runs the philosopher's Lean definitions (`Uncode.L9.phCascade`, `phDepth`, `phImpact`,
`phMergeAffected`, `phMergeDeps`, `phMergeEliminated`, `phViolations`, `phMoveImpact`,
`phCandidates`, `phRank`, `phWorst`, `phRecommend`) on cases read from standard input, so that the
philosopher in each language can be compared with the very definitions its theorems are about. Not
a proof.

Run: `lake env lean --run diff/PhilosopherDiff.lean < cases.txt` (interpreted, no binary to build).

A line: `<depth> <budget> ; P <primitive>/<primitive>... ; R <rule>/<rule>... ; <op> ; ...`. A
primitive is `name:level:deps:essential` (deps `.` separated, `-` for none; essential 0 or 1), a
rule `name:applies`. Names are numbers. An op is
  `r <t>`        remove t: `affected|depth|direct|impact`
  `m <a> <b>`    merge: `affected|depends on|eliminated|impact`
  `x <t> <l>`    move t to level l: `violations|rules|impact`
  `q`            the questions asked, each `kind:target:other:weight`
  `p <change>...` a proposal of changes `r.t`, `m.a.b`, `x.t.l`: `impact:recommendation`
  `n`            how many simulations and proposals are kept: `s/p`
An op on a name that is no primitive, a merge of a primitive with itself, or a proposal with such a
change answers `refused` and keeps nothing. Out: the answer of each op, `;` between them.
-/

open Uncode.L9

def words (s : String) (sep : String := " ") : List String := (s.splitOn sep).filter (· ≠ "")
def nums (s : String) : List Nat := if s = "-" then [] else (words s ".").filterMap String.toNat?
def dots (xs : List Nat) : String := if xs.isEmpty then "-" else ".".intercalate (xs.map toString)
def commas (xs : List String) : String := if xs.isEmpty then "-" else ",".intercalate xs

def prim (s : String) : Option PhPrim :=
  match s.splitOn ":" with
  | [n, l, d, e] => some ⟨n.toNat!, l.toNat!, nums d, e == "1"⟩
  | _ => none

def rule (s : String) : Option PhRule :=
  match s.splitOn ":" with
  | [n, a] => some ⟨n.toNat!, nums a⟩
  | _ => none

def showKind : PhKind → String
  | .foundation => "f" | .necessity => "n" | .redundancy => "d" | .missing => "m" | .coherence => "c"

def showRec : PhRec → String
  | .proceed => "proceed" | .defer => "defer" | .reject => "reject"

structure Sys where
  depth : Nat
  budget : Nat
  prims : List PhPrim
  rules : List PhRule

def known (s : Sys) (n : Nat) : Bool := phKnown s.prims n

/-- One change: its answer and its impact, or nothing when the philosopher refuses it. -/
def change (s : Sys) (c : List Nat) (letter : String) : Option (String × Nat) :=
  let n := s.prims.length
  match letter, c with
  | "r", [t] =>
    if known s t then
      let a := phCascade s.prims s.depth t
      let direct := (((phLayers s.prims s.depth [t] [t]).head?).map (·.length)).getD 0
      some (s!"{dots a}|{phDepth s.prims s.depth t}|{direct}|{phImpact a.length n}", phImpact a.length n)
    else none
  | "m", [a, b] =>
    if known s a && known s b && a != b then
      let af := phMergeAffected s.prims a b
      some (s!"{dots af}|{dots (phMergeDeps s.prims a b)}|{phMergeEliminated s.prims a b}|{phImpact af.length n}",
        phImpact af.length n)
    else none
  | "x", [t, l] =>
    if known s t then
      let rs := (s.rules.filter (·.applies.contains t)).map (·.name)
      some (s!"{dots (phViolations s.prims t l)}|{dots rs}|{phMoveImpact s.prims t l}", phMoveImpact s.prims t l)
    else none
  | _, _ => none

def step (s : Sys) (acc : Nat × Nat) (op : String) : (Nat × Nat) × String :=
  match words op with
  | ["q"] =>
    (acc, commas ((phRank s.budget (phCandidates s.prims s.rules s.depth)).map fun q =>
      s!"{showKind q.kind}:{q.target}:{q.other}:{q.weight}"))
  | ["n"] => (acc, s!"{acc.1}/{acc.2}")
  | "p" :: cs =>
    let done := cs.map fun c => match words c "." with
      | l :: rest => change s (rest.filterMap String.toNat?) l
      | [] => none
    if cs.isEmpty || done.any (·.isNone) then (acc, "refused")
    else
      let w := phWorst (done.filterMap (·.map (·.2)))
      ((acc.1 + cs.length, acc.2 + 1), s!"{w}:{showRec (phRecommend w)}")
  | l :: rest =>
    match change s (rest.filterMap String.toNat?) l with
    | some (out, _) => ((acc.1 + 1, acc.2), out)
    | none => (acc, "refused")
  | [] => (acc, "?")

def runCase (line : String) : String :=
  match words line ";" with
  | head :: rest =>
    match (words head).filterMap String.toNat? with
    | [d, b] =>
      let prims := rest.flatMap fun part => match words part with
        | ["P", ps] => (words ps "/").filterMap prim
        | _ => []
      let rules := rest.flatMap fun part => match words part with
        | ["R", rs] => (words rs "/").filterMap rule
        | _ => []
      let ops := rest.filter fun part =>
        let w := part.trimAscii.toString
        !(w.startsWith "P" || w.startsWith "R")
      let (_, out) := ops.foldl (fun (acc : (Nat × Nat) × List String) op =>
        let (a, r) := step ⟨d, b, prims, rules⟩ acc.1 op; (a, acc.2 ++ [r])) ((0, 0), [])
      " ; ".intercalate out
    | _ => "bad case"
  | _ => "bad case"

partial def loop (h : IO.FS.Stream) (o : IO.FS.Stream) : IO Unit := do
  let line ← h.getLine
  if line.isEmpty then return
  o.putStrLn (runCase (String.ofList (line.toList.filter (· ≠ '\n'))))
  loop h o

def main : IO Unit := do
  loop (← IO.getStdin) (← IO.getStdout)
