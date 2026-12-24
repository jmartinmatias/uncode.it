import Uncode.Level3

/-!
Runs the gate's Lean definition (`Uncode.L3.step`) on cases read from standard input, one per line,
and prints what it does with each event, so that the code in each language can be compared with
the very definition the theorems are about. Not a proof: a check that model and code agree.

Run: `lake env lean --run diff/GateDiff.lean < cases.txt` (interpreted, no binary to build).

A line: `needs need needsCheck may mayCheck ; event event ...`
- needs, needsCheck: 0 or 1; need: a number; may, mayCheck: actors (numbers) joined by commas, or `*` for anyone.
- The requester is actor 0. An event: `a3` approve, `d3` deny, `c3+` / `c3-` check passed or not,
  `s0` start, `o0` done, `f0` fail, each with its actor.
- With keys (13 Dec 2026): a sixth word before the `;`, the key each actor holds, joined by commas
  (actor 0 first). The case is then run by `stepKeyed`: a decision made with the asker's key is refused.
Out, one line per case: for each event `y:<status>` when accepted or `n` when refused (a refused
event changes nothing, as in the code, and the next one is tried on the same request).
-/

open Uncode.L3

def statusName : Status → String
  | .waiting => "waiting" | .allowed => "allowed" | .denied => "denied"
  | .started => "started" | .done => "done" | .failed => "failed"

def actors (s : String) : Nat → Bool :=
  if s == "*" then fun _ => true
  else let xs := (s.splitOn ",").filterMap String.toNat?; fun a => xs.contains a

def event (w : String) : Option (Ev Nat) :=
  match w.toList with
  | 'a' :: n => (String.ofList n).toNat?.map Ev.approve
  | 'd' :: n => (String.ofList n).toNat?.map Ev.deny
  | 's' :: n => (String.ofList n).toNat?.map Ev.start
  | 'o' :: n => (String.ofList n).toNat?.map Ev.done
  | 'f' :: n => (String.ofList n).toNat?.map Ev.fail
  | 'c' :: rest =>
    match rest.reverse with
    | '+' :: n => (String.ofList n.reverse).toNat?.map (Ev.check · true)
    | '-' :: n => (String.ofList n.reverse).toNat?.map (Ev.check · false)
    | _ => none
  | _ => none

def runCase (line : String) : String :=
  match line.splitOn ";" with
  | [head, evs] =>
    match (head.splitOn " ").filter (· ≠ "") with
    | [needs, need, nc, may, mayCheck, keys] =>
      let needs := needs == "1"
      let need := need.toNat?.getD 1
      let ks := keys.splitOn ","
      -- an actor the case names no key for holds a key of its own
      let keyOf : Nat → String := fun a => ks.getD a ("none " ++ toString a)
      let r0 : Req Nat :=
        if nc == "1" then openChecked 0 needs need (actors may) (actors mayCheck)
        else openReq 0 needs need (actors may)
      let words := (evs.splitOn " ").filter (· ≠ "")
      let (_, out) := words.foldl (fun (acc : Req Nat × List String) w =>
        let (r, out) := acc
        match event w with
        | none => (r, out ++ ["bad"])
        | some e => match stepKeyed keyOf r e with
          | none => (r, out ++ ["n"])
          | some r' => (r', out ++ ["y:" ++ statusName r'.status])) (r0, [])
      " ".intercalate out
    | [needs, need, nc, may, mayCheck] =>
      let needs := needs == "1"
      let need := need.toNat?.getD 1
      let r0 : Req Nat :=
        if nc == "1" then openChecked 0 needs need (actors may) (actors mayCheck)
        else openReq 0 needs need (actors may)
      let words := (evs.splitOn " ").filter (· ≠ "")
      let (_, out) := words.foldl (fun (acc : Req Nat × List String) w =>
        let (r, out) := acc
        match event w with
        | none => (r, out ++ ["bad"])
        | some e => match step r e with
          | none => (r, out ++ ["n"])
          | some r' => (r', out ++ ["y:" ++ statusName r'.status])) (r0, [])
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
