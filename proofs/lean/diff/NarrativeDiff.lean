import Uncode.Level10

/-!
Runs the narrative's Lean definitions (`Uncode.L10.naRun`, `naChapters`, `naDrifts`, `naDev`,
`naCauses`, `naPeriod`, `naCoherence`, `naUnaligned`, `naValue`, `naWithin`) on cases read from
standard input, so that the narrative in each language can be compared with the very definitions
its theorems are about. Not a proof.

Run: `lake env lean --run diff/NarrativeDiff.lean < cases.txt` (interpreted, no binary to build).

A line: `<min> <tn> <td> <lo> <hi> ; <calls>`, the calls `/` separated, `-` for none. `min` is the
least number of events of a closed chapter, the threshold is `tn / td`, and the report is of the
period from `lo` to `hi`. A call is `c:id:time:shift` (chronicle; shift is 1 or 0),
`t:origin:destination` (track an arc), `a:arc:event:heading` (advance), `x:arc` (complete) or
`b:arc` (abandon); origin, destination and heading are `.` separated words, `-` for none.

Out: `E` the events in the order chronicled ; `C` the chapters (`|` between chapters) ; `A` the
arcs, each `id:status:events:coherence` ; `D` the drifts, each
`arc:deviation:severity:direction:causes` ; `R` the report,
`events:coherence:value:unaligned:chapters:arcs:drifts`. A deviation and a coherence are in
millionths.
-/

open Uncode.L10

def words (s : String) (sep : String := " ") : List String := (s.splitOn sep).filter (· ≠ "")
def nums (s : String) : List Nat := if s = "-" then [] else (words s ".").filterMap String.toNat?
def parts (s : String) : List String := if s = "-" then [] else words s "/"
def dots (xs : List Nat) : String := if xs.isEmpty then "-" else ".".intercalate (xs.map toString)
def joined (sep : String) (xs : List String) : String := if xs.isEmpty then "-" else sep.intercalate xs

def millionths (x : Nat × Nat) : Nat := (2 * x.1 * 1000000 + x.2) / (2 * x.2)

def parseOp (x : String) : Option NaOp :=
  match x.splitOn ":" with
  | ["c", i, t, s] => some (.chronicle ⟨i.toNat!, t.toNat!, s == "1"⟩)
  | ["t", o, d] => some (.track (nums o) (nums d))
  | ["a", a, e, w] => some (.advance a.toNat! e.toNat! (nums w))
  | ["x", a] => some (.complete a.toNat!)
  | ["b", a] => some (.abandon a.toNat!)
  | _ => none

def statusLetter : NaStatus → String
  | .active => "a"
  | .completed => "c"
  | .abandoned => "b"

def runCase (line : String) : String :=
  match (line.splitOn ";").map (·.trimAscii.toString) with
  | [head, o] =>
    match (words head).map String.toNat! with
    | [min, tn, td, lo, hi] =>
      let s := naRun ((parts o).filterMap parseOp)
      let chapters := naChapters min s.events
      let period := naPeriod lo hi s.events
      let coherence := naCoherence s.arcs period
      let arcRow := fun (a : NaArc) =>
        let d := naDev (naMission a) (naHeading a)
        let c := if d.2 = 0 then 1000000 else millionths (d.2 - d.1, d.2)
        s!"{a.id}:{statusLetter a.status}:{dots (a.steps.map (·.event))}:{c}"
      let driftRow := fun (a : NaArc) =>
        let d := naDev (naMission a) (naHeading a)
        s!"{a.id}:{millionths d}:{naSeverity d}:{dots (naStray (naMission a) (naHeading a))}:{dots (naCauses tn td a)}"
      let report := ":".intercalate [
        toString period.length,
        toString (if coherence.2 = 0 then 0 else millionths coherence),
        toString (naValue coherence),
        dots ((naUnaligned s.arcs period).map (·.id)),
        toString (naWithin lo hi chapters).length,
        toString (s.arcs.filter (·.status != .abandoned)).length,
        toString (naDrifts tn td s.arcs).length]
      " ; ".intercalate [
        "E " ++ dots (s.events.map (·.id)),
        "C " ++ joined "|" (chapters.map fun c => dots (c.map (·.id))),
        "A " ++ joined "," (s.arcs.map arcRow),
        "D " ++ joined "," ((naDrifts tn td s.arcs).map driftRow),
        "R " ++ report]
    | _ => "bad case"
  | _ => "bad case"

partial def loop (h : IO.FS.Stream) (o : IO.FS.Stream) : IO Unit := do
  let line ← h.getLine
  if line.isEmpty then return
  o.putStrLn (runCase (String.ofList (line.toList.filter (· ≠ '\n'))))
  loop h o

def main : IO Unit := do
  loop (← IO.getStdin) (← IO.getStdout)
