import Uncode.Level8

/-!
Runs the governor's cascade definition (`Uncode.L8.gvCascade`) on cases read from standard input,
so that the governor in each language can be compared with the very definition its theorems are
about. Not a proof.

Run: `lake env lean --run diff/GovernorDiff.lean < cases.txt` (interpreted, no binary to build).

A line: `<cascade depth> ; <primitive> ; ... ; c <root> ; ...`. A primitive is `p <name> <deps>`
(the deps `.` separated, `-` for none); names are numbers. `c <root>` asks what a change to `root`
reaches: `name:distance` for each, by distance then name (as text, as the code orders names), `-` for nothing, `bad` when no primitive
has that name.
-/

open Uncode.L8

def words (s : String) (sep : String := " ") : List String := (s.splitOn sep).filter (· ≠ "")
def nums (s : String) : List Nat := if s = "-" then [] else (words s ".").filterMap String.toNat?

def lexLe (a b : Nat × Nat) : Bool := a.2 < b.2 || (a.2 == b.2 && compare (toString a.1) (toString b.1) != .gt)

def runCase (line : String) : String :=
  match words line ";" with
  | head :: rest =>
    let depth := (head.replace " " "").toNat!
    let g : List GvPrim := rest.filterMap fun part => match words part with
      | ["p", n, d] => some ⟨n.toNat!, nums d⟩
      | _ => none
    let qs := rest.filterMap fun part => match words part with
      | ["c", r] => some r.toNat!
      | _ => none
    " ; ".intercalate (qs.map fun r =>
      if !(g.any (·.name == r)) then "bad" else
      let c := (gvCascade g r depth).mergeSort lexLe
      if c.isEmpty then "-" else ",".intercalate (c.map fun (m, d) => s!"{m}:{d}"))
  | _ => "bad case"

partial def loop (h : IO.FS.Stream) (o : IO.FS.Stream) : IO Unit := do
  let line ← h.getLine
  if line.isEmpty then return
  o.putStrLn (runCase (String.ofList (line.toList.filter (· ≠ '\n'))))
  loop h o

def main : IO Unit := do
  loop (← IO.getStdin) (← IO.getStdout)
