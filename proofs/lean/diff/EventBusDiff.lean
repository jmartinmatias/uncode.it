import Uncode.Level4

/-!
Runs the event bus's Lean definition (`Uncode.L4.bRun`) on cases read from standard input, so that
the bus in each language can be compared with the very definition its theorems are about. Not a
proof.

Run: `lake env lean --run diff/EventBusDiff.lean < cases.txt` (interpreted, no binary to build).

A line: `maxRetries c ; pattern pattern ... ; topic topic ...`. A pattern ending in `!` is for one
event. Subscription j fails `(7j + 3i + c) mod 4` times on event i before it succeeds. Out, per
subscription in order, `j=` and its deliveries `i:d<tries>` (delivered) or `i:x<tries>` (dead
letter), joined by `;`.
-/

open Uncode.L4

def parts (s : String) : List String := s.splitOn "."

def patOf (s : String) : List PSeg :=
  (parts s).map fun p => if p = "*" then .one else if p = "**" then .many else .lit p

def subOf (w : String) : BSub :=
  if w.endsWith "!" then ⟨patOf (w.dropEnd 1).toString, true⟩ else ⟨patOf w, false⟩

def words (s : String) : List String := (s.splitOn " ").filter (· ≠ "")

def runCase (line : String) : String :=
  match line.splitOn ";" with
  | [head, subs, topics] =>
    match (words head).filterMap String.toNat? with
    | [r, c] =>
      let ss := (words subs).map subOf
      let ts := (words topics).map parts
      let fails := fun j i => (7 * j + 3 * i + c) % 4
      let recs := bRun r fails ss 0 ts (fun _ => true)
      ";".intercalate ((List.range ss.length).map fun j =>
        toString j ++ "=" ++ ",".intercalate ((recs.filter (·.1 = j)).map fun (_, i, ok, n) =>
          toString i ++ ":" ++ (if ok then "d" else "x") ++ toString n))
    | _ => "bad case"
  | _ => "bad case"

partial def loop (h : IO.FS.Stream) (o : IO.FS.Stream) : IO Unit := do
  let line ← h.getLine
  if line.isEmpty then return
  o.putStrLn (runCase (String.ofList (line.toList.filter (· ≠ '\n'))))
  loop h o

def main : IO Unit := do
  loop (← IO.getStdin) (← IO.getStdout)
