import Uncode.Level8

/-!
Runs the discoverer's Lean definitions (`Uncode.L8.dsGaps`, `dsLevel`, `dsPropose`, `dsSubmit`) on
cases read from standard input, so that the discoverer in each language can be compared with the
very definitions its theorems are about. Not a proof.

Run: `lake env lean --run diff/DiscovererDiff.lean < cases.txt` (interpreted, no binary to build).

A line: `<threshold> ; <registry> ; ... ; <op> ; ...`. A registry is
`e <id> <primitive>/<primitive>...`, a primitive `name:level:deps` (deps `.` separated, `-` for
none). Names are numbers; the joined name of the pair (a, b) is `100 a + b`. An op is `o <id>` (add
the registry), `u <id>` (remove it), `g` (scan: the gaps, each `a-b:frequency:level`), `p` (propose:
every proposal, each `a-b:status`) or `s <k> <0|1>` (submit the k-th proposal with a council saying
no or yes: its new status, or `refused`). Out: the answer of each op, `;` between them.
-/

open Uncode.L8

def words (s : String) (sep : String := " ") : List String := (s.splitOn sep).filter (· ≠ "")
def nums (s : String) : List Nat := if s = "-" then [] else (words s ".").filterMap String.toNat?

def prim (s : String) : Option DsPrim :=
  match s.splitOn ":" with
  | [n, l, d] => some ⟨n.toNat!, l.toNat!, nums d⟩
  | _ => none

def join (a b : Nat) : Nat := 100 * a + b

def showStatus : DsStatus → String
  | .draft => "draft" | .accepted => "accepted" | .rejected => "rejected"

structure St where
  regs : List (Nat × List DsPrim)
  seen : List Nat
  props : List DsProp

def pool (st : St) : List DsPrim := st.seen.flatMap fun i => ((st.regs.find? (·.1 == i)).map (·.2)).getD []

def commas (xs : List String) : String := if xs.isEmpty then "-" else ",".intercalate xs

def step (th : Nat) (st : St) (op : String) : St × String :=
  match words op with
  | ["o", i] => let k := i.toNat!; ({ st with seen := if st.seen.contains k then st.seen else st.seen ++ [k] }, "ok")
  | ["u", i] => let k := i.toNat!; ({ st with seen := st.seen.filter (· != k) }, toString (st.seen.contains k))
  | ["g"] =>
    let ps := pool st
    (st, commas ((dsGaps th join ps).map fun (a, b) => s!"{a}-{b}:{dsFreq ps a b}:{dsLevel ps a b}"))
  | ["p"] =>
    let props := dsPropose (dsGaps th join (pool st)) st.props
    ({ st with props := props }, commas (props.map fun q => s!"{q.pair.1}-{q.pair.2}:{showStatus q.status}"))
  | ["s", k, ok] =>
    let i := k.toNat! - 1
    match st.props[i]? with
    | some q =>
      if q.status = .draft then
        let props := dsSubmit i (ok == "1") st.props
        ({ st with props := props }, ((props[i]?).map (showStatus ·.status)).getD "?")
      else (st, "refused")
    | none => (st, "refused")
  | _ => (st, "?")

def runCase (line : String) : String :=
  match words line ";" with
  | head :: rest =>
    let th := head.trimAscii.toString.toNat!
    let regs := rest.filterMap fun part => match words part with
      | ["e", i, ps] => some (i.toNat!, (words ps "/").filterMap prim)
      | ["e", i] => some (i.toNat!, [])
      | _ => none
    let ops := rest.filter fun part => !(part.trimAscii.toString.startsWith "e ")
    let (_, out) := ops.foldl (fun (acc : St × List String) op =>
      let (s, r) := step th acc.1 op; (s, acc.2 ++ [r])) (⟨regs, [], []⟩, [])
    " ; ".intercalate out
  | _ => "bad case"

partial def loop (h : IO.FS.Stream) (o : IO.FS.Stream) : IO Unit := do
  let line ← h.getLine
  if line.isEmpty then return
  o.putStrLn (runCase (String.ofList (line.toList.filter (· ≠ '\n'))))
  loop h o

def main : IO Unit := do
  loop (← IO.getStdin) (← IO.getStdout)
