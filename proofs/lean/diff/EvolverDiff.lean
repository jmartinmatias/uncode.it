import Uncode.Level6

/-!
Runs the evolver's Lean definition (`Uncode.L6.evWinner`, `evRegressions`, `evApply`) on cases read
from standard input, so that the evolver in each language can be compared with the very definition
its theorems are about. Not a proof.

Run: `lake env lean --run diff/EvolverDiff.lean < cases.txt` (interpreted, no binary to build).

A line: `<threshold> ; <experiment> ; <experiment> ...`, scores in hundredths. An experiment is
`<hypothesis>/<control>/<variant>`, each side a `,` list of `<brick>:<ok 0|1>:<score or ->` (or `-`
for none). Out: per experiment `<winner> <gap> <scale> [<regressions>]` (the improvement is
gap / scale / 100), then `| <hypotheses by average improvement, best first> | <applied ones>`.
-/

open Uncode.L6

def words (s : String) (sep : String := " ") : List String := (s.splitOn sep).filter (· ≠ "")

def resOf (s : String) : Option EvRes :=
  match s.splitOn ":" with
  | [b, o, sc] => some ⟨b.toNat!, o = "1", if sc = "-" then none else some sc.toNat!⟩
  | _ => none

def side (s : String) : List EvRes := (words (s.replace " " "") ",").filterMap resOf

def winnerName : EvWinner → String | .control => "control" | .variant => "variant" | .tie => "tie"

/-- A fraction as (numerator, denominator > 0). -/
def fracAdd (a b : Int × Int) : Int × Int := (a.1 * b.2 + b.1 * a.2, a.2 * b.2)

def runCase (line : String) : String :=
  match words line ";" with
  | head :: exps =>
    let thr := (head.replace " " "").toNat!
    let parsed := exps.filterMap fun e => match words (e.replace " " "") "/" with
      | [n, c, v] => some (n.toNat!, side c, side v)
      | _ => none
    let rows := parsed.map fun (_, c, v) =>
      s!"{winnerName (evWinner thr c v)} {evGap c v} {evScale c v} [{",".intercalate ((evRegressions thr c v).map toString)}]"
    let hist : List EvExp := parsed.map fun (n, c, v) => ⟨n, evWinner thr c v⟩
    let names := parsed.foldl (fun acc (n, _, _) => if acc.contains n then acc else acc ++ [n]) []
    -- the average improvement of a hypothesis, as a fraction (in hundredths of a point)
    let avg (n : Nat) : Int × Int :=
      let mine := parsed.filter (·.1 == n)
      let s := mine.foldl (fun acc (_, c, v) => fracAdd acc (evGap c v, evScale c v)) (0, 1)
      (s.1, s.2 * mine.length)
    let better (a b : Nat) : Bool := (avg a).1 * (avg b).2 > (avg b).1 * (avg a).2
    let sorted := names.foldl (fun acc n =>
      let (before, after) := acc.span (fun m => !better n m)
      before ++ [n] ++ after) []
    s!"{" ".intercalate rows} | {" ".intercalate (sorted.map toString)} | {" ".intercalate ((names.filter (evApply hist)).map toString)}"
  | _ => "bad case"

partial def loop (h : IO.FS.Stream) (o : IO.FS.Stream) : IO Unit := do
  let line ← h.getLine
  if line.isEmpty then return
  o.putStrLn (runCase (String.ofList (line.toList.filter (· ≠ '\n'))))
  loop h o

def main : IO Unit := do
  loop (← IO.getStdin) (← IO.getStdout)
