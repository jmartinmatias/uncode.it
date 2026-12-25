import Uncode.Level2

/-!
Runs fetcher's Lean definitions (`fetchAttempts`, `fetchRun`, `fetchWithFallback`, `chainTime`,
`fetchWholeLimit`, `perAttempt`) on cases read from standard input, so that fetcher in each language can
be compared with the very definitions its theorems are about. Not a proof.

Run: `lake env lean --run diff/FetcherDiff.lean < cases.txt` (interpreted, no binary to build).

A line: `max all stop per whole tell fallback ; pauses ; outs / durs ; outs / durs ...`, one `outs / durs`
for each fetch. `all` 1: every error is worth another attempt, 0: all but the 400s. `stop` n: none from
attempt n on (0: no such rule). `per`, `whole`: the limits, or `-`. An out is `v` and a value or `e` and an
error. The fallback is an out, `V` or `E` (a value or an error made from the error it is given), or `-`.
Out, for each fetch: `answer@instant | the instant of each attempt | attempt:error@instant for each error
after which another attempt was due (when tell is 1) | whether the fallback decided`.
The errors 0 and 1 are the limits: `slow` for an attempt, `late` for the chain.
-/

open Uncode.L1 (Outcome)
open Uncode.L2

def num (s : String) : Nat := s.toNat?.getD 0
def nums (s : String) : List Nat := (s.splitOn " ").filterMap String.toNat?

/-- Entry `i` of a list, counted from 1. -/
def nth {α : Type} (xs : List α) (other : α) (i : Nat) : α := (xs[i - 1]?).getD other

def out (w : String) : Except Nat Nat :=
  match w.toList with
  | 'v' :: r => .ok (num (String.ofList r))
  | 'e' :: r => .error (num (String.ofList r))
  | _ => .error 999

def fallbackOf : String → Option (Nat → Except Nat Nat)
  | "-" => none
  | "V" => some fun e => .ok (e + 1000)
  | "E" => some fun e => .error (e + 1000)
  | w => some fun _ => out w

def showErr : Nat → String
  | 0 => "slow"
  | 1 => "late"
  | e => "e" ++ toString e

def showRes : Res Nat Nat → String
  | .ok a => "v" ++ toString a
  | .err e => showErr e

/-- The outcome of a limited chain, as what one attempt gives. -/
def asAttempt : Outcome Nat Nat → Except Nat Nat
  | .value a => .ok a
  | .failed e => .error e
  | .timedOut => .error 1

def words (xs : List String) : String := if xs.isEmpty then "-" else " ".intercalate xs

def fetch (head : List String) (pauses : List Nat) (net : String) : String :=
  let word := nth head "-"
  let (max, stop) := (num (word 1), num (word 3))
  let (per, whole) := ((word 4).toNat?, (word 5).toNat?)
  let (outWords, durs) := match net.splitOn "/" with
    | [o, d] => ((o.splitOn " ").filter (· ≠ ""), nums d)
    | _ => ([], [])
  let should : Nat → Nat → Bool := fun e k => (word 2 == "1" || !(400 ≤ e && e < 500)) && (stop == 0 || k < stop)
  let dur := nth durs 0
  let pause := nth pauses 0
  let given := fun i => out (nth outWords "" i)
  let outs := match per with | none => given | some l => perAttempt l 0 dur given
  let spent := fun i => match per with | none => dur i | some l => min (dur i) l
  let answer (fb : Option (Nat → Except Nat Nat)) : Res Nat Nat :=
    match whole, fb with
    | none, none => fetchRun max should outs
    | none, some f => fetchWithFallback max should outs f
    | some w, none => toRes (asAttempt (fetchWholeLimit w max should outs spent pause))
    | some w, some f => fetchWithFallback 1 (fun _ _ => false) (fun _ => asAttempt (fetchWholeLimit w max should outs spent pause)) f
  let made := fetchAttempts max should outs
  let attempts := (List.range made).map (· + 1)
  let inTime := fun t => match whole with | none => true | some w => decide (t < w)
  let done := chainTime spent pause made
  let at_ := match whole with | none => done | some w => min done w
  let starts := (attempts.map fun i => chainTime spent pause i - spent i).filter inTime
  let told := if word 6 != "1" then [] else
    ((attempts.filter (· < made)).filter fun i => inTime (chainTime spent pause i)).map fun i =>
      toString i ++ ":" ++ (match outs i with | .ok a => "v" ++ toString a | .error e => showErr e) ++ "@" ++ toString (chainTime spent pause i)
  let fb := fallbackOf (word 7)
  let decided := fb.isSome && showRes (answer (some fun _ => .error 9999)) == "e9999"
  s!"{showRes (answer fb)}@{at_} | {words (starts.map toString)} | {words told} | {if decided then "fallback" else "-"}"

def runCase (line : String) : String :=
  match line.splitOn ";" with
  | head :: pauses :: nets => " ; ".intercalate (nets.map (fetch ((head.splitOn " ").filter (· ≠ "")) (nums pauses)))
  | _ => "bad case"

partial def loop (h : IO.FS.Stream) (o : IO.FS.Stream) : IO Unit := do
  let line ← h.getLine
  if line.isEmpty then return
  o.putStrLn (runCase (String.ofList (line.toList.filter (· ≠ '\n'))))
  loop h o

def main : IO Unit := do
  loop (← IO.getStdin) (← IO.getStdout)
