import DriverLines
import Uncode.Level4

/-!
Runs the keeper's Lean definition of the clock (`Uncode.L4.kStamps`) on cases read from standard
input, so that the time each language's keeper gives a record can be compared with the very
definition its theorems are about. Not a proof.

Run: `lake env lean --run diff/ClockDiff.lean < cases.txt` (interpreted, no binary to build).

A line: what the clock said at each record, as seconds (numbers, which may go back). Out: the
times the records are given, in seconds, starting from no record before them.
-/

open Uncode.L4

def runCase (line : String) : String :=
  " ".intercalate ((kStamps 0 ((line.splitOn " ").filterMap String.toNat?)).map toString)

def main : IO Unit := eachLine runCase
