import Uncode.Level4

/-!
Runs the keeper's Lean definition of acting with tries (`Uncode.L4.kStepTry`) on cases read from
standard input, one per line, and prints what it does with each event, so that the keeper in
each language can be compared with the very definition its theorems are about. Not a proof.

Run: `lake env lean --run diff/KeeperDiff.lean < cases.txt` (interpreted, no binary to build).

A line: `start ; event event ...` where start is `allowed` or `waiting`, and an event is
- `t<limit>:<outs>`: act, with up to `limit` attempts; attempt i succeeds when the i-th character of
  outs is `+` and fails when it is `-` or missing;
- `x<limit>:<outs>`: the same act, but the process dies while the effect runs;
- `r+` / `r-`: a person resolves a request left started, as done or as failed.
Out, one line per case: for each event `<status>/<attempts made by it>`.
-/

open Uncode.L4

def kName : KState → String
  | .waiting => "waiting" | .allowed => "allowed" | .started => "started" | .done => "done" | .failed => "failed"

def outsOf (s : String) : Nat → Except Unit Unit :=
  fun i => if (s.toList[i - 1]?) == some '+' then .ok () else .error ()

def kEvent (w : String) : Option KTry :=
  match w.toList with
  | 'r' :: ['+'] => some (.resolve true)
  | 'r' :: ['-'] => some (.resolve false)
  | c :: rest =>
    match (String.ofList rest).splitOn ":" with
    | [lim, outs] => lim.toNat?.bind fun l =>
        if c == 't' then some (.act l (outsOf outs) false)
        else if c == 'x' then some (.act l (outsOf outs) true) else none
    | _ => none
  | _ => none

def runCase (line : String) : String :=
  match line.splitOn ";" with
  | [start, evs] =>
    let s0 : KState × Nat := (if (start.splitOn " ").contains "waiting" then .waiting else .allowed, 0)
    let words := (evs.splitOn " ").filter (· ≠ "")
    let (_, out) := words.foldl (fun (acc : (KState × Nat) × List String) w =>
      let (s, out) := acc
      match kEvent w with
      | none => (s, out ++ ["bad"])
      | some e => let s' := kStepTry s e; (s', out ++ [kName s'.1 ++ "/" ++ toString (s'.2 - s.2)])) (s0, [])
    " ".intercalate out
  | _ => "bad case"

partial def loop (h : IO.FS.Stream) (o : IO.FS.Stream) : IO Unit := do
  let line ← h.getLine
  if line.isEmpty then return
  o.putStrLn (runCase (String.ofList (line.toList.filter (· ≠ '\n'))))
  loop h o

def main : IO Unit := do
  loop (← IO.getStdin) (← IO.getStdout)
