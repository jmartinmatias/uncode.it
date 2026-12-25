import Uncode.Level1

/-!
Runs race's Lean definitions (`raceOutcome`, `raceSettled` and what they are made of: `finished`,
`successes`, `failures`, `earliest`, `latest`) on cases read from standard input, so that race in each
language can be compared with the very definitions its theorems are about. Not a proof.

Run: `lake env lean --run diff/RaceDiff.lean < cases.txt` (interpreted, no binary to build).

A line: `form makes ; start work work ... ; start work ...`. The form is `plain` or `settled`. Each part
after the first is one use of the race: when it starts, then what each function does: `ok3` succeeds
3 ticks after the start, `er3` fails then, `-` never finishes. A function gives its own number, from 0.
How the functions are made and when a use starts mean nothing here: the definitions know neither.

Out, per use: `outcome@instant` or `-` when the race never ends, then `|` and all the work that finishes.
On a tie the definitions choose by the place in the list and the spec lets any of the tied win. So the
definition is also asked about the list turned round, starting at each function in turn: every one of
the tied comes first once and last once. Other answers it gives then follow the first, after `/`.
-/

open Uncode.L1

def work (place : Nat) (w : String) : Run Nat Nat :=
  let at_ := (String.ofList (w.toList.drop 2)).toNat?.getD 0
  if w.startsWith "ok" then some (at_, .ok place) else if w.startsWith "er" then some (at_, .error place) else none

def shown (t : Nat) : Except Nat Nat → String
  | .ok a => s!"ok{a}@{t}"
  | .error e => s!"er{e}@{t}"

/-- The outcome, and the instant of the very entry the definition took it from. -/
def answer (settled : Bool) (runs : List (Run Nat Nat)) : String :=
  let out := if settled then raceSettled runs else raceOutcome runs
  let instant : Option Nat := match settled, out with
    | false, _ => (earliest (finished runs)).map Prod.fst
    | true, some (.ok _) => (earliest (successes runs)).map Prod.fst
    | true, _ => (latest (failures runs)).map Prod.fst
  match out with
  | some o => shown (instant.getD 0) o
  | none => "-"

def oneUse (settled : Bool) (part : String) : String :=
  let words := ((part.splitOn " ").filter (· ≠ "")).drop 1
  let runs := words.zipIdx.map fun (w, i) => work i w
  let turned := (List.range runs.length).map fun k => runs.drop k ++ runs.take k
  let answers := ((runs :: turned).map (answer settled)).eraseDups
  "/".intercalate answers ++ " | " ++ " ".intercalate ((finished runs).map fun (t, o) => shown t o)

def runCase (line : String) : String :=
  match line.splitOn ";" with
  | head :: uses => " ; ".intercalate (uses.map (oneUse (head.startsWith "settled")))
  | [] => "bad case"

partial def loop (h : IO.FS.Stream) (o : IO.FS.Stream) : IO Unit := do
  let line ← h.getLine
  if line.isEmpty then return
  o.putStrLn (runCase (String.ofList (line.toList.filter (· ≠ '\n'))))
  loop h o

def main : IO Unit := do
  loop (← IO.getStdin) (← IO.getStdout)
