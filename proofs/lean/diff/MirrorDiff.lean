import Uncode.Level10

/-!
Runs the mirror's Lean definitions (`Uncode.L10.miTrace`, `miBiases`, `miShared`, `miSpots`,
`miLastSeen`, `miFresh`, `miWrite`) on cases read from standard input, so that the mirror in each
language can be compared with the very definitions its theorems are about. Not a proof.

Run: `lake env lean --run diff/MirrorDiff.lean < cases.txt` (interpreted, no binary to build).

A line: `<threshold> <capacity> ; <op> ; ...`. Outcomes, alternatives, step descriptions and
evidence are numbers; the key of the outcome `n` is `n / 10`. An op is
- `t <outcome> <alternatives> <steps>`: trace a decision. Alternatives are `.` separated (`-` for
  none), steps `/` separated, a step `description:confidence:evidence` with the confidence in
  hundredths and the evidence `.` separated (`-` for none). Answer: the number of the decision.
- `b`: detect the biases. Answer: each bias `c:<key>:<decisions>`, `r:<shared evidence>:<decisions>`
  or `a:<first step>:<decisions>`, then `+<how many were told of>`.
- `s`: find the blind spots. Answer: each spot `A:<text>`, `U:<text>` or `N:<text>@<the number of
  the last decision that had it>`, then `+<how many were told of>`.
- `j`: write a journal entry. Answer: the journal, each entry `<number>=<biases>/<blind spots>`.
- `x`: destroy and attach again. Answer: `ok`.
Out: the answer of each op, `;` between them.
-/

open Uncode.L10

def words (s : String) (sep : String := " ") : List String := (s.splitOn sep).filter (· ≠ "")
def nums (s : String) : List Nat := if s = "-" then [] else (words s ".").filterMap String.toNat?
def dots (xs : List Nat) : String := if xs.isEmpty then "-" else ".".intercalate (xs.map toString)
def commas (xs : List String) : String := if xs.isEmpty then "-" else ",".intercalate xs

def stepOf (s : String) : Option MiStep :=
  match s.splitOn ":" with
  | [d, c, e] => some ⟨d.toNat!, nums e, c.toNat!⟩
  | _ => none

def key (n : Nat) : Nat := n / 10

structure St where
  ds : List MiDec := []
  seenB : List (MiKind × Nat) := []
  seenS : List MiSpot := []
  lastB : List MiBias := []
  lastS : List MiSpot := []
  journal : List (Nat × Nat × Nat) := []
  written : Nat := 0

def showBias (ds : List MiDec) (b : MiBias) : String :=
  match b.kind with
  | .confirmation => s!"c:{b.key}:{dots b.ids}"
  | .anchoring => s!"a:{b.key}:{dots b.ids}"
  | .recency =>
    match ds.drop (ds.length - 3) with
    | [x, y, z] => s!"r:{dots (miShared x y z)}:{dots b.ids}"
    | _ => "r:?"

def showSpot (ds : List MiDec) (s : MiSpot) : String :=
  match s.kind with
  | .assumed => s!"A:{s.text}"
  | .unexplored => s!"U:{s.text}"
  | .neglected => s!"N:{s.text}@{(miLastSeen ds s.text).getD 0}"

def step (th cap : Nat) (st : St) (op : String) : St × String :=
  match words op with
  | ["t", o, alts, steps] =>
    let ds := miTrace st.ds o.toNat! (nums alts) ((words steps "/").filterMap stepOf)
    ({ st with ds := ds }, toString ds.length)
  | ["b"] =>
    let found := miBiases th key st.ds
    let fresh := miFresh miBiasId st.seenB found
    ({ st with lastB := found, seenB := st.seenB ++ fresh.map miBiasId },
      s!"{commas (found.map (showBias st.ds))} +{fresh.length}")
  | ["s"] =>
    let found := miSpots st.ds
    let fresh := miFresh id st.seenS found
    ({ st with lastS := found, seenS := st.seenS ++ fresh },
      s!"{commas (found.map (showSpot st.ds))} +{fresh.length}")
  | ["j"] =>
    let n := st.written + 1
    let j := miWrite cap st.journal (n, st.lastB.length, st.lastS.length)
    ({ st with journal := j, written := n }, commas (j.map fun e => s!"{e.1}={e.2.1}/{e.2.2}"))
  | ["x"] => ({}, "ok")
  | _ => (st, "?")

def runCase (line : String) : String :=
  match words line ";" with
  | head :: ops =>
    match words head with
    | [th, cap] =>
      let (_, out) := ops.foldl (fun (acc : St × List String) op =>
        let (s, r) := step th.toNat! cap.toNat! acc.1 op; (s, acc.2 ++ [r])) (({} : St), [])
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
