import Uncode.Level1

/-!
Runs retry's Lean definitions (`retryRun` over `retryFrom`, `waits` over `waitAfter`) on cases read from
standard input, so that retry in each language can be compared with the very definitions its theorems
are about. Not a proof.

Run: `lake env lean --run diff/RetryDiff.lean < cases.txt` (interpreted, no binary to build).

A line: `limit base backoff refused from marks ; use ; use ...`. Limit and base may be below 0: the
model's numbers start at 0, so they count as 0. `refused` is the errors not worth another attempt, with
commas, or `-`; `from` the attempt from which none is, or 0. A use is what each attempt would give, `v` a
result or `e` an error, and its number. `marks` holds `a` when the questions are shown, `n` the notes.
Out, for each use, with ` ; ` between: every attempt's number, `?k:e` a question whether to go on after
error `e` on attempt `k`, `!k:e` a note before a retry, `+w` a wait, and at the end `= ` what came out.
-/

open Uncode.L1

def nat (s : String) : Nat := (s.toInt?.getD 0).toNat

def outcome (w : String) : Option (Except Nat Nat) :=
  match w.toList with
  | 'v' :: n => some (.ok (nat (String.ofList n)))
  | 'e' :: n => some (.error (nat (String.ofList n)))
  | _ => none

def runUse (limit base : Nat) (b : Backoff) (should : Nat → Nat → Bool) (asks notes : Bool) (line : String) : String :=
  let given := (line.splitOn " ").filterMap outcome
  let outs := fun k => (given[k - 1]?).getD (.error 0)
  let (out, attempts) := retryRun limit should outs
  let mark := fun (shown : Bool) (sign : String) (k : Nat) =>
    match outs k with
    | .error e => if shown then [s!"{sign}{k}:{e}"] else []
    | .ok _ => [s!"{sign}{k}:none"]
  let before := (List.range (attempts - 1)).zip (waits b base attempts) |>.flatMap fun (i, w) =>
    [toString (i + 1)] ++ mark asks "?" (i + 1) ++ mark notes "!" (i + 1) ++ [s!"+{w}"]
  let last := match out with
    | .ok a => [s!"= v{a}"]
    | .error e => (if attempts < limit then mark asks "?" attempts else []) ++ [s!"= e{e}"] -- told to stop
  " ".intercalate (before ++ [toString attempts] ++ last)

def runCase (line : String) : String :=
  match line.splitOn ";" with
  | head :: uses => match (head.splitOn " ").filter (· ≠ "") with
    | [limit, base, backoff, refused, first, marks] =>
      let b : Backoff := if backoff == "fixed" then .fixed else if backoff == "linear" then .linear else .exponential
      let no := (refused.splitOn ",").filterMap String.toNat?
      let should := fun e k => !no.contains e && (nat first == 0 || k < nat first)
      " ; ".intercalate (uses.map (runUse (nat limit) (nat base) b should (marks.contains 'a') (marks.contains 'n')))
    | _ => "bad case"
  | _ => "bad case"

partial def loop (h : IO.FS.Stream) (o : IO.FS.Stream) : IO Unit := do
  let line ← h.getLine
  if line.isEmpty then return
  o.putStrLn (runCase (String.ofList (line.toList.filter (· ≠ '\n'))))
  loop h o

def main : IO Unit := do
  loop (← IO.getStdin) (← IO.getStdout)
