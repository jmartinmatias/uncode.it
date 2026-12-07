import Uncode.Level9

/-!
Runs the synthesizer's Lean definitions (`Uncode.L9.syAdd`, `syRemove`, `syValid`, `syIso`,
`syGapsA`, `syGapsB`, `syConfidence`, `syPreserved`, `syExact`, `syCands`, `syKeep`, `syRetain`) on
cases read from standard input, so that the synthesizer in each language can be compared with the
very definitions its theorems are about. Not a proof.

Run: `lake env lean --run diff/SynthesizerDiff.lean < cases.txt` (interpreted, no binary to build).

A line: `<similarity> <novelty> <cap> <snapshots> ; <domain> ; ... ; <op> ; ...`, the two thresholds
in thousandths. A domain is `d <key> <id> <primitives> <relationships>`: a primitive is
`name:props` (props `.` separated, `-` for none), a relationship `from.to.type`, each list `/`
separated, `-` for none. Names are numbers. A property or a relationship given twice is kept once,
as the code keeps it. An op is `a <key>` (add that domain: `ok`, or `refused` when two primitives
have one name or a relationship has an end that is no primitive), `r <id>` (remove), `i` (the
isomorphisms, each `A>B[a=b:score,...]c<confidence>p<preserved>e<exact>`), `g` (the gaps, each
`source>target:name`), `x` (the abstractions kept, each `kind:from>to:concepts:novelty:utility:
feasibility`) or `s` (synthesize: the three, then how many snapshots are kept). Out: the answer of
each op, `;` between them.
-/

open Uncode.L9

def words (s : String) (sep : String := " ") : List String := (s.splitOn sep).filter (· ≠ "")
def nums (s : String) : List Nat := if s = "-" then [] else (words s ".").filterMap String.toNat?

def prim (s : String) : Option SyPrim :=
  match s.splitOn ":" with
  | [n, ps] => some ⟨n.toNat!, (nums ps).eraseDups⟩
  | _ => none

def rel (s : String) : Option SyRel :=
  match nums s with
  | [a, b, k] => some ⟨a, b, k⟩
  | _ => none

def items (s : String) : List String := if s = "-" then [] else words s "/"

def dom (part : String) : Option (Nat × SyDom) :=
  match words part with
  | ["d", key, id, ps, rs] => some (key.toNat!, ⟨id.toNat!, (items ps).filterMap prim, ((items rs).filterMap rel).eraseDups⟩)
  | _ => none

def commas (xs : List String) (sep : String := ",") : String := if xs.isEmpty then "-" else sep.intercalate xs

def showIsos (th : Nat) (doms : List SyDom) : String :=
  commas (sep := "+") ((syPairsOf doms).filterMap fun x =>
    let m := syIso th x.1 x.2
    if m.isEmpty then none
    else some s!"{x.1.id}>{x.2.id}[{",".intercalate (m.map fun p => s!"{p.a}={p.b}:{p.sim}")}]c{syConfidence m}p{syPreserved m x.1 x.2}e{if syExact m x.1 x.2 then 1 else 0}")

def showGaps (th : Nat) (doms : List SyDom) : String :=
  commas ((syPairsOf doms).flatMap fun x =>
    let m := syIso th x.1 x.2
    (syGapsA m x.1.prims).map (fun n => s!"{x.1.id}>{x.2.id}:{n}") ++
    (syGapsB m x.2.prims).map (fun n => s!"{x.2.id}>{x.1.id}:{n}"))

def showAbs (q : SyAbs) : String :=
  let k := match q.kind with | .fusion => "f" | .bridge => "b" | .transpose => "t"
  let c := match q.b with | some b => s!"{q.a}={b}" | none => s!"{q.a}"
  s!"{k}:{q.src}>{q.tgt}:{c}:{q.novelty}:{q.utility}:{q.feasibility}"

def showKept (th nv cap : Nat) (doms : List SyDom) : String :=
  commas ((syKeep nv cap (syCands th doms)).map showAbs)

structure St where
  doms : List SyDom
  snaps : List Unit

def step (th nv cap snapCap : Nat) (given : List (Nat × SyDom)) (st : St) (op : String) : St × String :=
  match words op with
  | ["a", key] =>
    match given.find? (·.1 == key.toNat!) with
    | some (_, d) => if syValid d then ({ st with doms := syAdd st.doms d }, "ok") else (st, "refused")
    | none => (st, "?")
  | ["r", id] =>
    let k := id.toNat!
    ({ st with doms := syRemove st.doms k }, toString (st.doms.any (·.id == k)))
  | ["i"] => (st, showIsos th st.doms)
  | ["g"] => (st, showGaps th st.doms)
  | ["x"] => (st, showKept th nv cap st.doms)
  | ["s"] =>
    let snaps := syRetain snapCap st.snaps ()
    ({ st with snaps := snaps },
      s!"{showIsos th st.doms} | {showGaps th st.doms} | {showKept th nv cap st.doms} | {snaps.length}")
  | _ => (st, "?")

def runCase (line : String) : String :=
  match words line ";" with
  | head :: rest =>
    match (words head).filterMap String.toNat? with
    | [th, nv, cap, snapCap] =>
      let given := rest.filterMap dom
      let ops := rest.filter fun part => !(part.trimAscii.toString.startsWith "d ")
      let (_, out) := ops.foldl (fun (acc : St × List String) op =>
        let (s, r) := step th nv cap snapCap given acc.1 op; (s, acc.2 ++ [r])) (⟨[], []⟩, [])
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
