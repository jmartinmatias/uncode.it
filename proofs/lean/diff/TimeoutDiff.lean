import Uncode.Level1

/-!
Runs timeout's Lean definitions (`timeoutStarts`, `timeoutTold`, `timeoutAt`, `settle` through `settleAll`) on cases
read from standard input, so that timeout in each language can be compared with the very definitions its
theorems are about. Not a proof.

Run: `lake env lean --run diff/TimeoutDiff.lean < cases.txt` (interpreted, no binary to build).

A line is one of two forms. A work is `n` (never ends), `v3,5` (ends at 3 with the value 5) or `e3,5`
(ends at 3 with the error 5).
- `calls limit:work:cleanup ...`: calls that do not touch each other. Out, for each call and joined by
  ` ; `: `answer@instant s c t`, the answer `v5`, `e5` or `T`; s, 1 when the work is started; c, how often
  the clean-up runs; t, 1 when the work is told to stop. The answer is `timeoutAt`'s and must also be `settleAll`'s of what arrives.
- `race limit work work ...`: several works under one limit. Out: `answer@instant s` by `settleAll`.
What arrives is the limit and the end of each work, in the order of their instants; in a tie the limit
first, then the works in the order given. The instant is that of the first arrival after which
`settleAll` has an outcome. The model has no clean-up: c is SPEC.md's rule (once when the limit passed,
else never) read off the model's outcome.
-/

open Uncode.L1

abbrev Out := Outcome Nat Nat

def num (s : String) : Nat := s.toNat?.getD 0

def work (w : String) : Run Nat Nat :=
  match w.toList with
  | 'n' :: _ => none
  | k :: rest => match (String.ofList rest).splitOn "," with
    | [t, x] => some (num t, if k == 'v' then .ok (num x) else .error (num x))
    | _ => none
  | [] => none

def show' : Out → String
  | .value a => "v" ++ toString a
  | .failed e => "e" ++ toString e
  | .timedOut => "T"

/-- The limit and the end of each work, in the order they come. A work that is not started never ends. -/
def arrivals (ms : Int) (works : List (Run Nat Nat)) : List (Nat × Out) :=
  let ends := works.filterMap fun w => w.map fun (t, r) => (t, match r with | .ok a => .value a | .error e => .failed e)
  ((ms.toNat, .timedOut) :: if timeoutStarts ms then ends else []).mergeSort fun a b => a.1 ≤ b.1

def answered (as : List (Nat × Out)) : String :=
  let outcome := match settleAll (as.map (·.2)) with | some o => show' o | none => "no outcome"
  let first := (List.range as.length).find? fun k => settleAll ((as.take (k + 1)).map (·.2)) != none
  outcome ++ "@" ++ toString ((first.bind (as[·]?)).map (·.1) |>.getD 0)

def flag (b : Bool) : String := if b then " 1" else " 0"

def call (w : String) : String :=
  match w.splitOn ":" with
  | [l, r, cleanup] =>
    let ms := l.toInt?.getD 0
    let out := timeoutAt ms (work r)
    let got := answered (arrivals ms [work r])
    if (got.splitOn "@").headD "" != show' out then "the two models differ: " ++ show' out ++ ", " ++ got
    else got ++ flag (timeoutStarts ms) ++ flag (cleanup != "0" && out == .timedOut) ++ flag (timeoutTold ms (work r))
  | _ => "bad call"

def runCase (line : String) : String :=
  match (line.splitOn " ").filter (· ≠ "") with
  | "calls" :: calls => " ; ".intercalate (calls.map call)
  | "race" :: l :: works =>
    let ms := l.toInt?.getD 0
    answered (arrivals ms (works.map work)) ++ flag (timeoutStarts ms)
  | _ => "bad case"

partial def loop (h : IO.FS.Stream) (o : IO.FS.Stream) : IO Unit := do
  let line ← h.getLine
  if line.isEmpty then return
  o.putStrLn (runCase (String.ofList (line.toList.filter (· ≠ '\n'))))
  loop h o

def main : IO Unit := do
  loop (← IO.getStdin) (← IO.getStdout)
