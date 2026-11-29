import Uncode.Level4

/-!
Runs the notification-system's Lean definition (`Uncode.L4.nSend`, `nTick`, `nCancel`) on cases
read from standard input, so that the notification system in each language can be compared with
the very definition its theorems are about. Not a proof.

Run: `lake env lean --run diff/NotificationDiff.lean < cases.txt` (interpreted, no binary to build).

A line: `<quiet of users 0 1 2> | <preferred channel of users 0 1 2> ; op op ...`. Quiet hours are
`-` or `s-e` (hours); a preferred channel is `-` or a number; the default channel is 0. Time is in
minutes. An op is `S,t,id,user,urgent,channel` (send now), `D,t,id,user,urgent,channel,at,key`
(schedule for `at` under `key`), `C,t,key` (cancel) or `T,t` (run what is due at `t`); urgent is
0 or 1, channel `-` or a number. Out: for every send held by quiet hours, `h<id>@<time it will go>`
(`nAt`), then every delivery, in order, as `id/channel/time`; `none` when there is neither.
-/

open Uncode.L4

def optNat (s : String) : Option Nat := if s = "-" then none else s.toNat?

def quietOf (s : String) : Option (Nat × Nat) :=
  match s.splitOn "-" with
  | [a, b] => match a.toNat?, b.toNat? with
    | some a, some b => some (a, b)
    | _, _ => none
  | _ => none

def at3 {α} (xs : List α) (d : α) (i : Nat) : α := xs.getD i d

def msgOf (id u urg ch : String) : NMsg := ⟨id.toNat!, u.toNat!, urg = "1", optNat ch⟩

def heldOf (c : NCfg) (w : String) : List String :=
  match w.splitOn "," with
  | ["S", t, id, u, urg, ch] =>
    let m := msgOf id u urg ch
    if nHeld c m t.toNat! then [s!"h{m.id}@{nAt c m t.toNat!}"] else []
  | _ => []

def runOps (c : NCfg) : NSt → List String → NSt
  | st, [] => st
  | st, w :: ws =>
    match w.splitOn "," with
    | ["S", t, id, u, urg, ch] => runOps c (nSend c st (msgOf id u urg ch) t.toNat!) ws
    | ["D", _, id, u, urg, ch, a, k] =>
      runOps c { st with waiting := st.waiting ++ [⟨msgOf id u urg ch, a.toNat!, some k.toNat!⟩] } ws
    | ["C", _, k] => runOps c (nCancel st k.toNat!) ws
    | ["T", t] => runOps c (nTick c st t.toNat!) ws
    | _ => runOps c st ws

def runCase (line : String) : String :=
  match line.splitOn ";" with
  | [head, ops] =>
    match head.splitOn "|" with
    | [qs, ps] =>
      let q := (qs.splitOn " ").filter (· ≠ "")
      let p := (ps.splitOn " ").filter (· ≠ "")
      let c : NCfg := ⟨fun u => quietOf (at3 q "-" u), fun u => optNat (at3 p "-" u), 0⟩
      let ws := (ops.splitOn " ").filter (· ≠ "")
      let st := runOps c ⟨[], []⟩ ws
      let out := ws.flatMap (heldOf c) ++ st.sent.map fun (i, ch, t) => s!"{i}/{ch}/{t}"
      if out.isEmpty then "none" else " ".intercalate out
    | _ => "bad case"
  | _ => "bad case"

partial def loop (h : IO.FS.Stream) (o : IO.FS.Stream) : IO Unit := do
  let line ← h.getLine
  if line.isEmpty then return
  o.putStrLn (runCase (String.ofList (line.toList.filter (· ≠ '\n'))))
  loop h o

def main : IO Unit := do
  loop (← IO.getStdin) (← IO.getStdout)
