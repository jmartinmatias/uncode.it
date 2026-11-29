import Uncode.Level3

/-!
Runs the queue's Lean definition as a machine (`Uncode.L3.qmStep`) on cases read from standard
input, so that the queue in each language can be compared with the very definition its theorems are
about. Not a proof.

Run: `lake env lean --run diff/QueueDiff.lean < cases.txt` (interpreted, no binary to build).

A line: `cap retries ; event event ...`, an event `p<m>` (push), `b<m>,<m>,...` (push a batch),
`ok`, `fail`, `clear`. The code takes the next message as soon as it is free, so after every event a
`take` is made when nothing is out: one of the event orders the theorems cover. Out, for each event:
`<line>/<out>/<consumed>/<dead>`, each a list of messages joined by commas (`-` for none).
-/

open Uncode.L3

def showL (xs : List Nat) : String := if xs.isEmpty then "-" else ",".intercalate (xs.map toString)

def qEvent (w : String) : Option (QEv Nat) :=
  match w.toList with
  | ['o', 'k'] => some .ok
  | ['f', 'a', 'i', 'l'] => some .fail
  | ['c', 'l', 'e', 'a', 'r'] => some .clear
  | 'p' :: n => (String.ofList n).toNat?.map QEv.push
  | 'b' :: ns => some (.batch (((String.ofList ns).splitOn ",").filterMap String.toNat?))
  | _ => none

def runCase (line : String) : String :=
  match line.splitOn ";" with
  | [head, evs] =>
    match ((head.splitOn " ").filter (· ≠ "")).filterMap String.toNat? with
    | [cap, retries] =>
      let words := (evs.splitOn " ").filter (· ≠ "")
      let (_, out) := words.foldl (fun (acc : QM Nat × List String) w =>
        let (s, out) := acc
        match qEvent w with
        | none => (s, out ++ ["bad"])
        | some e =>
          let s' := qmStep cap retries (qmStep cap retries s e) .take
          (s', out ++ [showL (s'.line.map (·.1)) ++ "/" ++ (match s'.out with | some (m, _) => toString m | none => "-")
                       ++ "/" ++ showL s'.consumed ++ "/" ++ showL s'.dead])) (qmNew, [])
      " ".intercalate out
    | _ => "bad case"
  | _ => "bad case"

partial def loop (h : IO.FS.Stream) (o : IO.FS.Stream) : IO Unit := do
  let line ← h.getLine
  if line.isEmpty then return
  o.putStrLn (runCase (String.ofList (line.toList.filter (· ≠ '\n'))))
  loop h o

def main : IO Unit := do
  loop (← IO.getStdin) (← IO.getStdout)
