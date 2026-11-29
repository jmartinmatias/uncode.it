import Uncode.Level7

/-!
Runs the genesis's Lean definition (`Uncode.L7.gnAnalyze`, `gnInitial`, `gnSpawn`) on cases read
from standard input, so that the genesis in each language can be compared with the very
definition its theorems are about. Not a proof.

Run: `lake env lean --run diff/GenesisDiff.lean < cases.txt` (interpreted, no binary to build).

A line: `<max spawned> ; <known primitives> ; <op> ; <op> ...`. Words are numbers; 0 to 3 are the
common words. A spec is its sections, `|` between them, each its words `.` separated, and `-` for
the empty spec. An op is `a <spec>` (analyze), `p <spec>` (spawn) or `s` (status). Out, for an
analysis: the primitives each subsystem names (`-` for a gap), then covered/total, the number of
gaps and the first primitives a factory would get (`dc` for "domain-core"); for a spawn the same,
or `bad`; for status the spawned, subsystems and gaps. `;` between the answers.
-/

open Uncode.L7

def words (s : String) (sep : String := " ") : List String := (s.splitOn sep).filter (· ≠ "")
def nums (s : String) : List Nat := if s = "-" then [] else (words s ".").filterMap String.toNat?
def spec (s : String) : List (List Nat) := if s = "-" then [] else (s.splitOn "|").map nums
def common : List Nat := [0, 1, 2, 3]
def dflt : Nat := 999

def showNums (xs : List Nat) : String :=
  if xs.isEmpty then "-" else ".".intercalate (xs.map fun x => if x = dflt then "dc" else toString x)

def showAnalysis (a : List GnSub) : String :=
  s!"{",".intercalate (a.map (showNums ·.mapped))} {gnCovered a}/{a.length} {(gnGaps a).length} {showNums (gnInitial common dflt a)}"

def step (known : List Nat) (max : Nat) (sp : List (List GnSub)) (op : String) : List (List GnSub) × String :=
  match words op with
  | ["a", s] => let a := gnAnalyze known (spec s); (sp, if a.isEmpty then "bad" else showAnalysis a)
  | ["p", s] => match gnSpawn known max sp (spec s) with
    | some sp' => (sp', showAnalysis (gnAnalyze known (spec s)))
    | none => (sp, "bad")
  | ["s"] => (sp, s!"{sp.length} {gnTotalSubs sp} {gnTotalGaps sp}")
  | _ => (sp, "?")

def runCase (line : String) : String :=
  match words line ";" with
  | m :: k :: ops =>
    let known := nums (k.replace " " "")
    let max := (m.replace " " "").toNat!
    let (_, out) := ops.foldl (fun (acc : List (List GnSub) × List String) op =>
      let (p, r) := step known max acc.1 op; (p, acc.2 ++ [r])) ([], [])
    " ; ".intercalate out
  | _ => "bad case"

partial def loop (h : IO.FS.Stream) (o : IO.FS.Stream) : IO Unit := do
  let line ← h.getLine
  if line.isEmpty then return
  o.putStrLn (runCase (String.ofList (line.toList.filter (· ≠ '\n'))))
  loop h o

def main : IO Unit := do
  loop (← IO.getStdin) (← IO.getStdout)
