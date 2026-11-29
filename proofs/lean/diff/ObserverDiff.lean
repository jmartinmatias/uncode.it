import Uncode.Level8

/-!
Runs the observer's Lean definition (`Uncode.L8.obPatterns`, `obMerge`, `obDeprecation`,
`obOutlier`) on cases read from standard input, so that the observer in each language can be
compared with the very definition its theorems are about. Not a proof.

Run: `lake env lean --run diff/ObserverDiff.lean < cases.txt` (interpreted, no binary to build).

A line: `<pattern threshold> <deprecation threshold> ; <ecosystem> ; ... ; <op> ; ...`. An ecosystem
is `e <id> <primitive>/<primitive>...`, a primitive `name:deps:tags:score:deprecated` (lists `.`
separated, `-` for none, the score in hundredths or `-`, deprecated 0 or 1). Names, tags and ids are
numbers. An op is `o <id>` (observe), `u <id>` (unobserve), `p` (patterns), `m` (merge candidates),
`d` (deprecation candidates) or `a` (the primitives whose score is an outlier). Out: the answer of
each op, `;` between them.
-/

open Uncode.L8

def words (s : String) (sep : String := " ") : List String := (s.splitOn sep).filter (· ≠ "")
def nums (s : String) : List Nat := if s = "-" then [] else (words s ".").filterMap String.toNat?

def prim (eco : Nat) (s : String) : Option ObPrim :=
  match s.splitOn ":" with
  | [n, d, t, sc, dp] => some ⟨eco, n.toNat!, nums d, nums t, if sc = "-" then none else some (sc.toNat! : Int), dp = "1"⟩
  | _ => none

def showPairs (pool : List ObPrim) (ps : List (Nat × Nat)) : String :=
  if ps.isEmpty then "-" else ",".intercalate (ps.map fun (a, b) =>
    let ecos := ((pool.filter fun p => p.deps.contains a && p.deps.contains b).map (·.eco)).eraseDups.mergeSort (· ≤ ·)
    s!"{a}-{b}:{obFreq pool a b}:{".".intercalate (ecos.map toString)}")

def showNums (xs : List Nat) : String := if xs.isEmpty then "-" else ",".intercalate (xs.map toString)

structure St where
  ecos : List (Nat × List ObPrim)
  seen : List Nat

def pool (st : St) : List ObPrim := st.seen.flatMap fun i => ((st.ecos.find? (·.1 == i)).map (·.2)).getD []

def step (th dth : Nat) (st : St) (op : String) : St × String :=
  match words op with
  | ["o", i] => let k := i.toNat!; ({ st with seen := if st.seen.contains k then st.seen else st.seen ++ [k] }, "ok")
  | ["u", i] => let k := i.toNat!; ({ st with seen := st.seen.filter (· != k) }, toString (st.seen.contains k))
  | ["p"] => (st, showPairs (pool st) (obPatterns th (pool st)))
  | ["m"] => (st, showPairs (pool st) (obMerge th (pool st)))
  | ["d"] => (st, showNums (obDeprecation dth (pool st)))
  | ["a"] =>
    let ps := pool st
    let xs := ps.filterMap (·.score)
    (st, showNums ((ps.filter fun p => match p.score with | some x => obOutlier xs x | none => false).map (·.name)))
  | _ => (st, "?")

def runCase (line : String) : String :=
  match words line ";" with
  | head :: rest =>
    match words head with
    | [a, b] =>
      let th := a.toNat!
      let dth := b.toNat!
      let ecos := rest.filterMap fun part => match words part with
        | ["e", i, ps] => some (i.toNat!, (words ps "/").filterMap (prim i.toNat!))
        | ["e", i] => some (i.toNat!, [])
        | _ => none
      let ops := rest.filter fun part => !(part.trimAscii.toString.startsWith "e ")
      let (_, out) := ops.foldl (fun (acc : St × List String) op =>
        let (s, r) := step th dth acc.1 op; (s, acc.2 ++ [r])) (⟨ecos, []⟩, [])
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
