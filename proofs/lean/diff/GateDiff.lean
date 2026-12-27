import DriverLines
import Uncode.Level3

/-!
Runs the gate's Lean definition (`Uncode.L3.stepHeld`) on cases read from standard input, one per line,
and prints what it does with each event, so that the code in each language can be compared with
the very definition the theorems are about. Not a proof: a check that model and code agree.

Run: `lake env lean --run diff/GateDiff.lean < cases.txt` (interpreted, no binary to build).

A line: `needs need needsCheck may mayCheck ; event event ...`
- needs, needsCheck: 0 or 1; need: a number; may, mayCheck: actors (numbers) joined by commas, or `*` for anyone.
- The requester is actor 0. Event number i happens at time i. An event: `a3` approve, `a3@7` approve
  with an end, time 7 (27 Dec 2026), `d3` deny, `c3+` / `c3-` check passed or not,
  `s0` start, `o0` done, `f0` fail, each with its actor.
- With keys (13 Dec 2026): a sixth word before the `;`, the key each actor holds, joined by commas
  (actor 0 first). A decision made with the asker's key is refused. Without that word every actor
  holds a key of its own.
Out, one line per case: for each event `y:<status>` when accepted or `n` when refused (a refused
event changes nothing, as in the code, and the next one is tried on the same request); then
`=<status>:<approvals>`, how the request stands one unit of time after the last event, each approval
that still counts with `@` and its end when it has one, the oldest first.
-/

open Uncode.L3

def statusName : Status → String
  | .waiting => "waiting" | .allowed => "allowed" | .denied => "denied"
  | .started => "started" | .done => "done" | .failed => "failed"

def actors (s : String) : Nat → Bool :=
  if s == "*" then fun _ => true
  else let xs := (s.splitOn ",").filterMap String.toNat?; fun a => xs.contains a

def event (time : Nat) (w : String) : Option (Dated Nat) :=
  let plain := fun (e : Nat → Ev Nat) (n : List Char) => (String.ofList n).toNat?.map fun a => ⟨time, e a, none⟩
  match w.toList with
  | 'a' :: n => match (String.ofList n).splitOn "@" with
    | [a, ends] => a.toNat?.map fun a => ⟨time, .approve a, ends.toNat?⟩
    | _ => plain .approve n
  | 'd' :: n => plain .deny n
  | 's' :: n => plain .start n
  | 'o' :: n => plain .done n
  | 'f' :: n => plain .fail n
  | 'c' :: rest =>
    match rest.reverse with
    | '+' :: n => plain (Ev.check · true) n.reverse
    | '-' :: n => plain (Ev.check · false) n.reverse
    | _ => none
  | _ => none

/-- One event after the other, a refused one changing nothing; then how the request stands after the last. -/
def runEvents (keyOf : Nat → String) : Held Nat → Nat → List String → List String
  | h, time, [] =>
    let r := h.at time
    let given := r.approvedBy.reverse.map fun a => toString a ++ match (h.ends.lookup a).join with | some e => "@" ++ toString e | none => ""
    ["=" ++ statusName r.status ++ ":" ++ ",".intercalate given]
  | h, time, w :: ws => match event time w with
    | none => "bad" :: runEvents keyOf h (time + 1) ws
    | some x => match stepHeld keyOf h x with
      | none => "n" :: runEvents keyOf h (time + 1) ws
      | some h' => ("y:" ++ statusName h'.req.status) :: runEvents keyOf h' (time + 1) ws

def runCase (line : String) : String :=
  match line.splitOn ";" with
  | [head, evs] =>
    match (head.splitOn " ").filter (· ≠ "") with
    | needs :: need :: nc :: may :: mayCheck :: keys =>
      let needs := needs == "1"
      let need := need.toNat?.getD 1
      let ks := (keys.head?.map (·.splitOn ",")).getD []
      -- an actor the case names no key for holds a key of its own
      let keyOf : Nat → String := fun a => ks.getD a ("none " ++ toString a)
      let r0 : Req Nat :=
        if nc == "1" then openChecked 0 needs need (actors may) (actors mayCheck)
        else openReq 0 needs need (actors may)
      " ".intercalate (runEvents keyOf ⟨r0, []⟩ 1 ((evs.splitOn " ").filter (· ≠ "")))
    | _ => "bad case"
  | _ => "bad case"

def main : IO Unit := eachLine runCase
